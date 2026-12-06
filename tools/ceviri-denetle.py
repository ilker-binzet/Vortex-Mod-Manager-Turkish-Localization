#!/usr/bin/env python3
"""Compare a Vortex English locale directory with this translation pack."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKEN = re.compile(r'{{\s*([^{}]+?)\s*}}|</?([A-Za-z][\w]*)>')

def flatten(obj, prefix=''):
    for key, value in obj.items():
        name = f'{prefix}::{key}' if prefix else key
        if isinstance(value, dict):
            yield from flatten(value, name)
        else:
            yield name, value

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('english_locales', type=Path, help='Vortex resources/locales/en klasörü')
    args = parser.parse_args()
    files = sorted(args.english_locales.glob('*.json'))
    if not files:
        parser.error('İngilizce JSON dosyası bulunamadı')
    errors = 0
    for path in files:
        english = dict(flatten(json.loads(path.read_text(encoding='utf-8-sig'))))
        target = ROOT / 'tr' / path.name
        translated = dict(flatten(json.loads(target.read_text(encoding='utf-8-sig')))) if target.exists() else {}
        missing = [k for k in english if k not in translated and not k.endswith('_comment')]
        # Source placeholders missing in the translation can lose runtime values.
        mismatches = [k for k, value in english.items() if k in translated and isinstance(value, str)
                      and isinstance(translated[k], str)
                      and set(TOKEN.findall(value)) - set(TOKEN.findall(translated[k]))]
        errors += len(missing) + len(mismatches)
        print(f'{path.name}: eksik={len(missing)}, kaynak değişken/etiket kaybı={len(mismatches)}')
        for key in missing:
            print(f'  EKSİK: {key}')
        for key in mismatches:
            print(f'  DEĞİŞKEN/ETİKET: {key}')
    print('Not: Bu karşılaştırma yalnızca İngilizce JSON dosyalarındaki anahtarları kapsar; kaynak kodu ve eklentilerde başka metinler bulunabilir.')
    return 1 if errors else 0

if __name__ == '__main__':
    raise SystemExit(main())
