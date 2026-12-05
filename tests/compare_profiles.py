"""Compares the profiles embedded in the converter (src/profiles_*.b64) with freshly generated ones.
  python tests/compare_profiles.py NEW_DIR      -> exit 1 and a summary if Elegoo changed profiles or options"""
import base64, gzip, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load = lambda p: json.loads(gzip.decompress(base64.b64decode(open(p).read())))
changed = False
for name in ('elegoo', 'orca'):
    a = load(os.path.join(ROOT, 'src', f'profiles_{name}.b64')); b = load(os.path.join(sys.argv[1], f'profiles_{name}.b64'))
    lines = []
    for kind in ('printers', 'processes', 'filaments'):
        new = sorted(set(b[kind]) - set(a[kind])); gone = sorted(set(a[kind]) - set(b[kind]))
        diff = sorted(n for n in set(a[kind]) & set(b[kind]) if a[kind][n] != b[kind][n])
        if new: lines.append(f'- new {kind}: ' + ', '.join(new))
        if gone: lines.append(f'- removed {kind}: ' + ', '.join(gone))
        if diff: lines.append(f'- changed {kind} ({len(diff)}): ' + ', '.join(diff[:8]) + (' …' if len(diff) > 8 else ''))
    new = sorted(set(b['schema']) - set(a['schema'])); gone = sorted(set(a['schema']) - set(b['schema']))
    diff = sorted(k for k in set(a['schema']) & set(b['schema']) if a['schema'][k] != b['schema'][k])
    if new: lines.append(f'- new options ({len(new)}): ' + ', '.join(new[:10]) + (' …' if len(new) > 10 else ''))
    if gone: lines.append(f'- removed options ({len(gone)}): ' + ', '.join(gone[:10]) + (' …' if len(gone) > 10 else ''))
    if diff: lines.append(f'- changed options ({len(diff)}): ' + ', '.join(diff[:10]) + (' …' if len(diff) > 10 else ''))
    print(f'{name} {a["v"]} -> {b["v"]}: ' + ('profiles and options unchanged' if not lines else 'CHANGED'))
    if lines: print('\n'.join(lines)); changed = True
sys.exit(1 if changed else 0)
