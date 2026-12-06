import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from koruma import backup,restore,discover,version_info

class BackupTests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name);self.tr=self.root/'tr';self.tr.mkdir();self.backups=self.root/'backups';(self.tr/'common.json').write_text('{"hello":"merhaba"}',encoding='utf8')
 def tearDown(self):self.t.cleanup()
 def test_backup_restore_creates_rollback_and_leaves_other_files(self):
  snapshot=backup(self.tr,self.backups);(self.tr/'common.json').write_text('{"hello":"yeni"}',encoding='utf8');(self.tr/'other.json').write_text('{}',encoding='utf8')
  before,count=restore(snapshot,self.tr,self.backups)
  self.assertEqual(count,1);self.assertTrue(before.is_file());self.assertEqual(json.loads((self.tr/'common.json').read_text())['hello'],'merhaba');self.assertTrue((self.tr/'other.json').exists())
  restore(before,self.tr,self.backups);self.assertEqual(json.loads((self.tr/'common.json').read_text())['hello'],'yeni')
 def test_rejects_unsafe_archive_without_modifying_target(self):
  bad=self.root/'bad.zip'
  with zipfile.ZipFile(bad,'w') as z:
   z.writestr('manifest.json',json.dumps({'format':1,'files':{'../outside.json':'x'}}));z.writestr('tr/../outside.json','{}')
  with self.assertRaises(ValueError):restore(bad,self.tr,self.backups)
  self.assertEqual(json.loads((self.tr/'common.json').read_text())['hello'],'merhaba');self.assertFalse((self.root/'outside.json').exists())
 def test_corrupt_digest_does_not_modify_target(self):
  bad=self.root/'bad.zip'
  with zipfile.ZipFile(bad,'w') as z:
   z.writestr('manifest.json',json.dumps({'format':1,'files':{'common.json':'wrong'}}));z.writestr('tr/common.json','{}')
  with self.assertRaises(ValueError):restore(bad,self.tr,self.backups)
  self.assertEqual(json.loads((self.tr/'common.json').read_text())['hello'],'merhaba')
 def test_open_vortex_blocks_restore_in_its_user_directory(self):
  vortex=self.root/'Vortex'/'locales'/'tr';vortex.mkdir(parents=True);(vortex/'common.json').write_text('{}',encoding='utf8');snapshot=backup(vortex,self.backups)
  with patch.dict(os.environ,{'APPDATA':str(self.root)}), patch('koruma.vortex_running',return_value=True):
   with self.assertRaises(ValueError):restore(snapshot,vortex,self.backups)
 def test_windows_system_version(self):
  found=discover()
  if not found.get('vortex_exe'):self.skipTest('Kurulu Vortex bulunamadı')
  self.assertTrue(Path(found['en']).is_dir())
  self.assertRegex(version_info(found['vortex_exe']),r'^\d+\.\d+\.\d+\.\d+$')
if __name__=='__main__':unittest.main()
