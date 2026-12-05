"""Reads option definitions (PrintConfig.cpp) and Elegoo system profiles from an ElegooSlicer/OrcaSlicer checkout."""
import glob, json, os, re

def load_options(pcfg):
    """Option name -> {'t': ConfigOption type, 'e': enum values or None, 'd': C++ default (scalars only)}."""
    src = open(pcfg, encoding='utf-8').read()
    maps = {}
    for m in re.finditer(r's_keys_map_(\w+)\s*(?:=\s*)?\{(.*?)\};', src, re.S):
        maps[m.group(1)] = re.findall(r'\{\s*"([^"]+)"\s*,', m.group(2))
    pat = re.compile(r'this->add(?:_nullable)?\(\s*"([^"]+)"\s*,\s*(co\w+)\s*\)')
    ms = list(pat.finditer(src))
    defs = {}
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else m.end() + 5000
        blk = src[m.end():end]
        k, t = m.group(1), m.group(2)
        e = None
        mm = re.search(r'enum_keys_map\s*=\s*&(?:ConfigOptionEnum<(\w+)>::get_enum_values\(\)|s_keys_map_(\w+))', blk)
        if mm: e = maps.get(mm.group(1) or mm.group(2))
        if k not in defs: defs[k] = {'t': t, 'e': e}
    enum_consts = {}
    for m in re.finditer(r's_keys_map_(\w+)\s*(?:=\s*)?\{(.*?)\};', src, re.S):
        for a, b in re.findall(r'\{\s*"([^"]+)"\s*,\s*([^}]+?)\s*\}', m.group(2)):
            c = b.strip().split('(')[-1].rstrip(')').split('::')[-1].strip()
            enum_consts.setdefault((m.group(1), c), a)
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else m.end() + 5000
        blk = src[m.end():end]; k = m.group(1)
        if k not in defs or 'd' in defs[k]: continue
        d = re.search(r'set_default_value\(\s*new\s+ConfigOption(Float|Int|Percent|Bool|FloatOrPercent|String|Enum<\w+>)\s*\((.*?)\)\s*\)\s*;', blk, re.S)
        if not d: continue
        typ, val = d.group(1), d.group(2).strip()
        if typ == 'Bool': v = {'true': '1', 'false': '0'}.get(val)
        elif typ.startswith('Enum'):
            c = val.split('::')[-1].strip(); v = enum_consts.get((typ[5:-1], c))
        elif typ == 'String':
            mm2 = re.fullmatch(r'L?\(?\s*"([^"]*)"\s*\)?', val); v = mm2.group(1) if mm2 else ('' if val == '' else None)
        elif typ == 'FloatOrPercent':
            mm2 = re.fullmatch(r'([-\d.e]+)\s*,\s*(true|false)', val); v = (mm2.group(1) + ('%' if mm2.group(2) == 'true' else '')) if mm2 else None
        else:
            v = val if re.fullmatch(r'-?[\d.]+(e-?\d+)?f?', val) else None
            if v: v = v.rstrip('f')
        if v is not None: defs[k]['d'] = v
    return defs

def load_profiles(root):
    """Profile name -> (json, path) for all profiles below resources/profiles/Elegoo, and a resolver for inheritance."""
    by = {}
    for f in sorted(glob.glob(root + '/**/*.json', recursive=True)):
        try: d = json.load(open(f, encoding='utf-8'))
        except Exception: continue
        if 'name' in d: by[d['name']] = (d, f)
    def res(name):
        d, f = by[name]; out = {}
        if d.get('inherits'): out.update(res(d['inherits']))
        out.update(d); return out
    return by, res
