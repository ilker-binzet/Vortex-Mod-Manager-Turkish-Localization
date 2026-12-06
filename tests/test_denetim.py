import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from denetim_motoru import scan, export_csv, search_source, github_source_url

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.base = Path(self.tmp.name)
        self.tr = self.base/'tr'; self.en=self.base/'en'; self.src=self.base/'src'
        for p in (self.tr,self.en,self.src): p.mkdir()
    def tearDown(self): self.tmp.cleanup()
    def put(self, folder, name, obj): (folder/name).write_text(json.dumps(obj), encoding='utf8')
    def test_missing_nested_key_and_variables(self):
        self.put(self.en,'common.json',{'panel':{'title':'Hello {{name}}','other':'Other'}})
        self.put(self.tr,'common.json',{'panel':{'title':'Merhaba'}})
        r=scan(self.tr,self.en); kinds=[x['durum'] for x in r['bulgular']]
        self.assertIn('Eksik anahtar',kinds); self.assertIn('Değişken / etiket',kinds)
        self.assertEqual(r['referans_sayisi'],2)
    def test_duplicate_and_invalid_json(self):
        self.put(self.en,'common.json',{'x':'X'})
        (self.tr/'common.json').write_text('{"x":"a", "x":"b"}', encoding='utf8')
        (self.tr/'broken.json').write_text('{',encoding='utf8')
        r=scan(self.tr,self.en)
        self.assertEqual(sum(x['durum']=='JSON sorunu' for x in r['bulgular']),2)
    def test_source_candidate_and_csv(self):
        self.put(self.en,'common.json',{});self.put(self.tr,'common.json',{'Translated':'Çevrildi'})
        (self.src/'view.tsx').write_text('t("Translated"); t("New text"); t("New text");',encoding='utf8')
        r=scan(self.tr,self.en,self.src); c=[x for x in r['bulgular'] if x['durum']=='Kaynak adayı']
        self.assertEqual([x['kaynak'] for x in c],['New text'])
        out=self.base/'report.csv';export_csv(r,out)
        with out.open(encoding='utf-8-sig',newline='') as f:self.assertEqual(next(csv.DictReader(f))['kaynak'],'New text')
    def test_source_search_finds_line_and_requires_query(self):
        (self.src/'view.tsx').write_text('const x = 1;\nt("Search me");',encoding='utf8')
        r=search_source(self.src,'Search me')
        self.assertEqual(len(r['bulgular']),1);self.assertTrue(r['bulgular'][0]['konum'].endswith(':2'))
        with self.assertRaises(ValueError):search_source(self.src,'x')
    def test_source_map_finds_packaged_extension_literal(self):
        en=self.base/'resources'/'locales'/'en';en.mkdir(parents=True)
        self.put(en,'common.json',{});self.put(self.tr,'common.json',{})
        maps=self.base/'resources'/'app.asar.unpacked'/'bundledPlugins'/'example';maps.mkdir(parents=True)
        self.put(maps,'index.cjs.map',{'sources':['../src/Example.tsx'],'sourcesContent':['t("Extension only")']})
        r=scan(self.tr,en);self.assertTrue(any(x['kaynak']=='Extension only' for x in r['bulgular']))
    def test_missing_reference_directory_is_error(self):
        with self.assertRaises(ValueError):scan(self.tr,self.base/'nope')

if __name__=='__main__':unittest.main()
