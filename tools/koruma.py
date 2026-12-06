"""Klasör keşfi, ayarlar ve doğrulanabilir çeviri yedekleri."""
from __future__ import annotations
import ctypes
import hashlib
import json
import os
import subprocess
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DATA=Path(os.getenv('LOCALAPPDATA', str(Path.home()))) / 'VortexCeviriDenetimi'
SETTINGS=DATA/'ayarlar.json'
BACKUPS=DATA/'yedekler'

def defaults():
    return {'tr':str(ROOT/'tr'), 'en':'', 'source':'', 'backup_dir':str(BACKUPS)}

def discover():
    results=defaults()
    candidates=[Path(os.environ.get('ProgramW6432',r'C:\Program Files'))/'Vortex',Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Black Tree Gaming Ltd'/'Vortex']
    try:
        import winreg
        for root in (winreg.HKEY_LOCAL_MACHINE,winreg.HKEY_CURRENT_USER):
            for branch in (r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',r'SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall'):
                try:
                    with winreg.OpenKey(root,branch) as key:
                        for i in range(winreg.QueryInfoKey(key)[0]):
                            try:
                                with winreg.OpenKey(key,winreg.EnumKey(key,i)) as sub:
                                    name=winreg.QueryValueEx(sub,'DisplayName')[0]
                                    if name.lower()=='vortex':
                                        location=winreg.QueryValueEx(sub,'InstallLocation')[0]
                                        if location:candidates.append(Path(location))
                            except OSError:pass
                except OSError:pass
    except ImportError:pass
    for base in candidates:
        folder=base/'resources'/'locales'/'en'
        if (base/'Vortex.exe').is_file() and folder.is_dir():
            results['en']=str(folder);results['vortex_exe']=str(base/'Vortex.exe');break
    source=Path(os.getenv('TEMP',str(Path.home())))/'vortex-source-audit'/'src'/'renderer'/'src'
    if source.is_dir():results['source']=str(source)
    return results

def load_settings():
    result=discover()
    try:
        data=json.loads(SETTINGS.read_text(encoding='utf8'))
        if isinstance(data,dict):result.update({k:v for k,v in data.items() if k in ('tr','en','source','backup_dir') and isinstance(v,str)})
    except (OSError,ValueError):pass
    return result

def save_settings(values):
    DATA.mkdir(parents=True,exist_ok=True)
    data={k:values.get(k,'') for k in ('tr','en','source','backup_dir')}
    tmp=SETTINGS.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(tmp,SETTINGS)

def version_info(exe):
    """Read the executable's version resource using Windows' own version.dll."""
    if os.name!='nt' or not exe or not Path(exe).is_file():return None
    dll=ctypes.WinDLL('version',use_last_error=True)
    dll.GetFileVersionInfoSizeW.argtypes=[ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_ulong)];dll.GetFileVersionInfoSizeW.restype=ctypes.c_ulong
    dll.GetFileVersionInfoW.argtypes=[ctypes.c_wchar_p,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_void_p];dll.GetFileVersionInfoW.restype=ctypes.c_int
    dll.VerQueryValueW.argtypes=[ctypes.c_void_p,ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_void_p),ctypes.POINTER(ctypes.c_uint)];dll.VerQueryValueW.restype=ctypes.c_int
    size=dll.GetFileVersionInfoSizeW(str(exe),None)
    if not size:return None
    buf=ctypes.create_string_buffer(size)
    if not dll.GetFileVersionInfoW(str(exe),0,size,buf):return None
    ptr=ctypes.c_void_p();length=ctypes.c_uint()
    if not dll.VerQueryValueW(buf,'\\',ctypes.byref(ptr),ctypes.byref(length)) or length.value<16:return None
    vals=ctypes.cast(ptr,ctypes.POINTER(ctypes.c_uint32));ms,ls=vals[2],vals[3]
    return f'{ms>>16}.{ms&65535}.{ls>>16}.{ls&65535}'

def _files(folder):
    folder=Path(folder)
    if not folder.is_dir():raise ValueError('Çeviri klasörü bulunamadı.')
    files=sorted(folder.glob('*.json'))
    if not files:raise ValueError('Çeviri klasöründe JSON dosyası yok.')
    for p in files:
        if p.is_symlink() or not p.is_file():raise ValueError('Bağlantı dosyası yedeklenemez: '+p.name)
    return files

def backup(folder, backup_dir):
    files=_files(folder);out=Path(backup_dir);out.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now().strftime('%Y%m%d-%H%M%S-%f');path=out/f'vortex-ceviri-{stamp}.zip'
    payload={p.name:p.read_bytes() for p in files}
    manifest={'format':1,'files':{name:hashlib.sha256(data).hexdigest() for name,data in payload.items()}}
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        for name,data in payload.items():z.writestr('tr/'+name,data)
        z.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2))
    return path

def vortex_running():
    if os.name!='nt':return False
    result=subprocess.run(['tasklist','/FI','IMAGENAME eq Vortex.exe','/NH'],capture_output=True,text=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    return 'vortex.exe' in result.stdout.casefold()

def restore(archive, folder, backup_dir):
    folder=Path(folder).resolve()
    if not folder.is_dir():raise ValueError('Hedef çeviri klasörü bulunamadı.')
    appdata=os.environ.get('APPDATA')
    if appdata and folder.is_relative_to((Path(appdata)/'Vortex').resolve()) and vortex_running():raise ValueError('Vortex açık. Kurulu çeviriyi geri yüklemeden önce Vortex’i kapatın.')
    with zipfile.ZipFile(archive) as z:
        entries=z.infolist()
        if len(entries)>2000 or len({i.filename for i in entries})!=len(entries):raise ValueError('Yedek arşivi geçersiz veya tekrarlanan dosyalar içeriyor.')
        if sum(i.file_size for i in entries)>100_000_000:raise ValueError('Yedek çok büyük.')
        manifest=json.loads(z.read('manifest.json'))
        if manifest.get('format')!=1 or not isinstance(manifest.get('files'),dict) or not manifest['files']:raise ValueError('Bu dosya desteklenen bir yedek değil.')
        if set(z.namelist()) != {'manifest.json'} | {'tr/'+n for n in manifest['files']}:raise ValueError('Yedekte beklenmeyen dosyalar var.')
        payload={}
        for name,digest in manifest['files'].items():
            if not isinstance(name,str) or Path(name).name!=name or '/' in name or '\\' in name or not name.endswith('.json'):raise ValueError('Yedekte geçersiz dosya adı var.')
            data=z.read('tr/'+name)
            if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('Yedek bütünlüğü doğrulanamadı: '+name)
            json.loads(data.decode('utf-8-sig'));payload[name]=data
    for name in payload:
        if (folder/name).is_symlink():raise ValueError('Hedef bağlantı dosyası içeriyor: '+name)
    before=backup(folder,backup_dir) if list(folder.glob('*.json')) else None
    previous={name:(folder/name).read_bytes() if (folder/name).exists() else None for name in payload}
    try:
        for name,data in payload.items():
            with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
                temp=Path(f.name);f.write(data)
            try:os.replace(temp,folder/name)
            finally:
                if temp.exists():temp.unlink()
    except Exception:
        for name,data in previous.items():
            target=folder/name
            if data is None:target.unlink(missing_ok=True)
            else:target.write_bytes(data)
        raise
    return before,len(payload)
