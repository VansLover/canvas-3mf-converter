"""Generates src/profiles_elegoo.b64 and src/profiles_orca.b64: the Centauri Carbon system profiles
(printer, process, filament, inheritance resolved) and the option list of each slicer, gzip + base64.

  python tools/build_profiles.py --elegoo-src PATH/ElegooSlicer --orca-src PATH/OrcaSlicer-2.5.3 --orca-old-src PATH/OrcaSlicer-2.4.2

The Orca option list is limited to enum values both Orca versions know, so files work in 2.4 and 2.5."""
import argparse, base64, gzip, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from slicer_data import load_options, load_profiles

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'compatible_printers', 'compatible_prints', 'compatible_printers_condition', 'compatible_prints_condition', 'inherits', 'print_settings_id', 'printer_settings_id', 'filament_settings_id'}
TC = {'coFloat': 'f', 'coFloats': 'F', 'coInt': 'i', 'coInts': 'I', 'coString': 's', 'coStrings': 'S', 'coPercent': 'p', 'coPercents': 'P', 'coFloatOrPercent': 'q', 'coFloatsOrPercents': 'Q', 'coBool': 'b', 'coBools': 'B', 'coEnum': 'e', 'coEnums': 'E', 'coPoint': 'x', 'coPoints': 'X', 'coPoint3': 'y', 'coPointsGroups': 'z'}

def build(src, version, old_src=None):
    defs = load_options(os.path.join(src, 'src/libslic3r/PrintConfig.cpp'))
    by, res = load_profiles(os.path.join(src, 'resources/profiles/Elegoo'))
    clean = lambda r: {k: v for k, v in r.items() if k in defs and k not in SKIP}
    prn, proc, fil = {}, {}, {}
    for n, (d, f) in by.items():
        if '/ECC/' not in f.replace(os.sep, '/') or d.get('instantiation') != 'true': continue
        r = res(n)
        if '/machine/' in f: prn[n] = {'nz': r['nozzle_diameter'][0], 'c': clean(r)}
        elif '/process/' in f: proc[n] = {'p': r['compatible_printers'], 'lh': float(r['layer_height']), 'c': clean(r)}
        elif '/filament/' in f: fil[n] = {'t': r['filament_type'][0], 'id': r.get('filament_id', ''), 'c': clean(r)}
    if old_src:
        old = load_options(os.path.join(old_src, 'src/libslic3r/PrintConfig.cpp'))
        for k in defs:
            if k in old and defs[k]['e'] and old[k]['e']: defs[k]['e'] = [x for x in defs[k]['e'] if x in old[k]['e']]
    sch = {}
    for k, v in defs.items():
        t = TC.get(v['t'], '?'); d = v.get('d')
        if d is not None and t in 'fipq' and re.fullmatch(r'-?\d+\.', d): d = d[:-1]
        sch[k] = [t, v['e'] or 0, d] if (v['e'] or d is not None) else t
    data = {'v': version, 'printers': prn, 'processes': proc, 'filaments': fil, 'schema': sch}
    s = json.dumps(data, separators=(',', ':'), ensure_ascii=False)
    print(f'{version}: {len(prn)} printers, {len(proc)} processes, {len(fil)} filaments, {len(sch)} options')
    return base64.b64encode(gzip.compress(s.encode(), 9, mtime=0)).decode()

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--elegoo-src', required=True); ap.add_argument('--elegoo-version', default='1.5.3.5')
    ap.add_argument('--orca-src', required=True); ap.add_argument('--orca-version', default='2.5.3')
    ap.add_argument('--orca-old-src', help='older OrcaSlicer checkout (e.g. 2.4.2) to stay compatible with')
    ap.add_argument('--out-dir', default=os.path.join(ROOT, 'src'))
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    open(os.path.join(a.out_dir, 'profiles_elegoo.b64'), 'w').write(build(a.elegoo_src, a.elegoo_version))
    open(os.path.join(a.out_dir, 'profiles_orca.b64'), 'w').write(build(a.orca_src, a.orca_version, a.orca_old_src))
