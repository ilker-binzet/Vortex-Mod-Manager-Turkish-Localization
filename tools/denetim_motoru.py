"""Vortex çevirileri için salt okunur denetim motoru."""
from __future__ import annotations
import ast
import csv
import json
import re
import subprocess
from urllib.parse import quote
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TR = ROOT / 'tr'
DEFAULT_EN = Path(r'C:\Program Files\Vortex\resources\locales\en')
TOKENS = re.compile(r'{{\s*([^{}]+?)\s*}}|</?([A-Za-z][\w]*)>|\[(/?)(br|list|\*)\]', re.I)
# Only direct literal first arguments. Dynamic keys, escaped/combined strings, and JSX text
# are deliberately excluded: this scanner provides candidates, never complete coverage.
CALL = re.compile(r'''\b(?:t|translate)\s*\(\s*(?:'([^'\\\r\n]*)'|"([^"\\\r\n]*)"|`([^`$\\\r\n]*)`)''')

def tokens(text):
    return set(TOKENS.findall(text))

def flatten(obj, prefix=''):
    for key, val in obj.items():
        name = f'{prefix}::{key}' if prefix else key
        if isinstance(val, dict):
            yield from flatten(val, name)
        else:
            yield name, val

def load_json(path, findings):
    duplicates = []
    def pairs(entries):
        result = {}
        for k, v in entries:
            if k in result: duplicates.append(k)
            result[k] = v
        return result
    try:
        data = json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=pairs)
        if not isinstance(data, dict): raise ValueError('JSON kökü bir nesne olmalı')
        for k in duplicates:
            findings.append(row('JSON sorunu', path.name, k, '', 'Tekrarlanan anahtar; son değer kullanılır.', str(path)))
        return dict(flatten(data))
    except (OSError, UnicodeError, ValueError) as e:
        findings.append(row('JSON sorunu', path.name, '', '', str(e), str(path)))
        return None

def row(kind, namespace, key, value, detail, location=''):
    return {'durum': kind, 'dosya': namespace, 'kaynak': key, 'ceviri': value,
            'aciklama': detail, 'konum': location}

def scan(tr_dir=DEFAULT_TR, en_dir=DEFAULT_EN, source_dir=None):
    tr_dir, en_dir = Path(tr_dir), Path(en_dir)
    if not tr_dir.is_dir(): raise ValueError('Türkçe klasörü bulunamadı: ' + str(tr_dir))
    if not en_dir.is_dir(): raise ValueError('İngilizce klasörü bulunamadı: ' + str(en_dir))
    en_files = sorted(en_dir.glob('*.json'))
    if not en_files: raise ValueError('İngilizce klasöründe JSON dosyası bulunamadı.')
    findings, catalogs = [], {}
    for p in sorted(tr_dir.glob('*.json')):
        d = load_json(p, findings)
        if d is not None:
            catalogs[p.stem] = d
            for key, value in d.items():
                if not isinstance(value, str):
                    findings.append(row('JSON sorunu', p.name, key, str(value), 'Çeviri değeri metin değil.', str(p)))
                elif key and not value.strip():
                    findings.append(row('Boş çeviri', p.name, key, value, 'Boş çeviri kullanılıyor.', str(p)))
                elif value != key:
                    missing_variables = {x[0] for x in tokens(key) if x[0]} - {x[0] for x in tokens(value) if x[0]}
                    if missing_variables:
                        findings.append(row('Değişken / etiket', p.name, key, value, 'Anahtardaki değişkenler çeviride yok: ' + ', '.join(sorted(missing_variables)), str(p)))
    known = {k for k,v in catalogs.get('common', {}).items() if isinstance(v,str) and v.strip()}
    locations = {}
    for namespace, catalog in catalogs.items():
        for key, value in catalog.items():
            if namespace != 'common' and isinstance(value,str) and value.strip(): locations.setdefault(key, []).append(namespace)
    reference_count = 0
    for p in en_files:
        en = load_json(p, findings)
        if en is None: continue
        tr = catalogs.get(p.stem, {})
        for key, original in en.items():
            if key.endswith('_comment') or not isinstance(original, str): continue
            reference_count += 1
            val = tr.get(key)
            if not isinstance(val, str) or not val.strip():
                findings.append(row('Eksik anahtar', p.name, key, '', original, str(p)))
            else:
                missing = tokens(original) - tokens(val)
                if missing:
                    findings.append(row('Değişken / etiket', p.name, key, val, 'Kaynak değerindeki değişken veya etiket korunmamış: '+repr(missing), str(p)))
                if val == original and original.strip():
                    findings.append(row('Aynı metin', p.name, key, val, 'Özel ad veya bilinçli tercih olabilir; gözden geçirin.', str(p)))
    scanned = 0
    if source_dir:
        source_dir = Path(source_dir)
        if not source_dir.is_dir(): raise ValueError('Kaynak kodu klasörü bulunamadı: '+str(source_dir))
        seen = set()
        for p in source_dir.rglob('*'):
            if p.suffix.lower() not in ('.ts','.tsx','.js','.jsx') or any(x in p.parts for x in ('node_modules','.git','test-utils','__tests__')) or re.search(r'\.(test|spec|stories)\.', p.name): continue
            try: text = p.read_text(encoding='utf-8')
            except (OSError, UnicodeError): continue
            scanned += 1
            for match in CALL.finditer(text):
                key = next((x for x in match.groups() if x is not None), '')
                # Avoid partial concatenations, nested keys, labels without letters and duplicates.
                remainder = text[match.end():].lstrip()
                if remainder.startswith('+') or not key.strip() or not re.search('[A-Za-z]', key) or key in known or '::' in key or key.startswith(('collection:', 'common:')) or key in seen: continue
                seen.add(key)
                line = text.count('\n', 0, match.start()) + 1
                where = ', '.join(locations.get(key, []))
                detail = ('Bu anahtar şu dosyalarda var: ' + where + '. Çağrının doğru alanı kullandığını doğrulayın.') if where else 'Olası eksik; kapsamı ve anahtarın tam kullanımı doğrulanmalı.'
                findings.append(row('Kaynak adayı', 'common.json ?', key, '', detail, f'{p}:{line}'))
    # Source maps shipped with Vortex can contain extension source code absent from the core checkout.
    bundled = en_dir.parent.parent / 'app.asar.unpacked' / 'bundledPlugins'
    if bundled.is_dir():
        seen_maps = set()
        for map_path in bundled.rglob('*.map'):
            try:
                if map_path.stat().st_size > 10_000_000: continue
                mapping = json.loads(map_path.read_text(encoding='utf8'))
            except (OSError, UnicodeError, ValueError): continue
            for name, content in zip(mapping.get('sources', []), mapping.get('sourcesContent', [])):
                if not isinstance(content, str) or 'node_modules' in name or not name.endswith(('.ts','.tsx','.js','.jsx')): continue
                for match in CALL.finditer(content):
                    key = next((x for x in match.groups() if x is not None), '')
                    if content[match.end():].lstrip().startswith('+') or not key.strip() or not re.search('[A-Za-z]',key) or key in known or '::' in key or key in seen_maps: continue
                    seen_maps.add(key);line=content.count('\n',0,match.start())+1
                    where=', '.join(locations.get(key, []))
                    detail=('Şu dosyalarda da var: '+where+'. Kullanılan alanı doğrulayın.') if where else 'Paketlenmiş eklentinin kaynak haritasında bulundu; kullanımını doğrulayın.'
                    findings.append(row('Kaynak adayı', map_path.parent.name+' ?', key, '', detail, f'{map_path}!{name}:{line}'))
    return {'bulgular': findings, 'referans_sayisi': reference_count, 'kaynak_dosya_sayisi': scanned,
            'kapsam': 'İngilizce JSON anahtarları ve seçildiyse kaynak kodundaki basit metin çağrıları. Dinamik metinler, doğrudan yazılmış arayüz ve tüm eklentiler kapsanmayabilir.'}

def export_csv(result, path):
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['durum','dosya','kaynak','ceviri','aciklama','konum'])
        writer.writeheader(); writer.writerows(result['bulgular'])


def github_source_url(location, source_dir):
    """Build a link only for a local checkout whose origin is Nexus-Mods/Vortex."""
    match = re.match(r"^(.*):(\d+)$", location)
    if not match or not source_dir:
        return None
    try:
        base = Path(source_dir).resolve()
        source = Path(match.group(1)).resolve()
        source.relative_to(base)
        kwargs = dict(capture_output=True, text=True, check=True, timeout=5)
        root = Path(subprocess.run(['git','-C',str(base),'rev-parse','--show-toplevel'], **kwargs).stdout.strip()).resolve()
        origin = subprocess.run(['git','-C',str(base),'remote','get-url','origin'], **kwargs).stdout.strip().lower().rstrip('/')
        if origin not in ('https://github.com/nexus-mods/vortex.git','https://github.com/nexus-mods/vortex','git@github.com:nexus-mods/vortex.git'):
            return None
        revision = subprocess.run(['git','-C',str(base),'rev-parse','HEAD'], **kwargs).stdout.strip()
        if not re.fullmatch(r'[0-9a-f]{40}',revision): return None
        rel = source.relative_to(root).as_posix()
        return 'https://github.com/Nexus-Mods/Vortex/blob/'+revision+'/'+quote(rel, safe='/')+'#L'+match.group(2)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def search_source(source_dir, term):
    source_dir=Path(source_dir)
    if not source_dir.is_dir(): raise ValueError('Kaynak kodu klasörü bulunamadı.')
    if len(term.strip())<3: raise ValueError('En az 3 karakterlik İngilizce kaynak metin girin.')
    found=[];scanned=0;needle=term.casefold()
    for p in source_dir.rglob('*'):
        if p.suffix.lower() not in ('.ts','.tsx','.js','.jsx') or any(x in p.parts for x in ('node_modules','.git','test-utils','__tests__')):continue
        try:
            if p.stat().st_size > 2_000_000:continue
            lines=p.read_text(encoding='utf8').splitlines()
        except (OSError,UnicodeError):continue
        scanned+=1
        for line,text in enumerate(lines,1):
            if needle in text.casefold():
                found.append(row('Kaynak eşleşmesi',p.name,text.strip(),'','Bu satır kaynak kodunda bulundu; çeviri çağrısı olup olmadığını kontrol edin.',f'{p}:{line}'))
                if len(found)>=500:return {'bulgular':found,'kaynak_dosya_sayisi':scanned,'sinir':True}
    return {'bulgular':found,'kaynak_dosya_sayisi':scanned,'sinir':False}
