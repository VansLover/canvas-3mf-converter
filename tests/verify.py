"""Independent check of a converted 3MF against the loading logic of ElegooSlicer 1.5 / OrcaSlicer 2.4–2.5
(re-implemented from their source code: PrintConfig.cpp and the Elegoo system profiles).

Usage:  TARGET=elegoo|orca  SLICER_SRC=<path to ElegooSlicer or OrcaSlicer checkout>  [USERPRINTER=<COSMOS profile .json>]
        python3 tests/verify.py converted.3mf
Prints "ERGEBNIS: OK" or the list of problems (messages are German) and exits with 1 on problems."""
import sys,zipfile,json,re,os
TARGET=os.environ.get('TARGET','elegoo')
SRC=os.environ['SLICER_SRC']
PCFG=os.path.join(SRC,'src/libslic3r/PrintConfig.cpp')
PROOT=os.path.join(SRC,'resources/profiles/Elegoo')
os.environ['PCFG']=PCFG
# --- Optionen aus PrintConfig.cpp ---
import re,json
import os
src=open(PCFG).read()
maps={}
for m in re.finditer(r's_keys_map_(\w+)\s*(?:=\s*)?\{(.*?)\};',src,re.S):
    maps[m.group(1)]=re.findall(r'\{\s*"([^"]+)"\s*,',m.group(2))
pat=re.compile(r'this->add(?:_nullable)?\(\s*"([^"]+)"\s*,\s*(co\w+)\s*\)')
ms=list(pat.finditer(src))
defs={}
for i,m in enumerate(ms):
    end=ms[i+1].start() if i+1<len(ms) else m.end()+5000
    blk=src[m.end():end]
    k,t=m.group(1),m.group(2)
    e=None
    mm=re.search(r'enum_keys_map\s*=\s*&(?:ConfigOptionEnum<(\w+)>::get_enum_values\(\)|s_keys_map_(\w+))',blk)
    if mm: e=maps.get(mm.group(1) or mm.group(2))
    if k not in defs: defs[k]={'t':t,'e':e}
# C++ default values for scalar options
rev={}
for name,mm in re.finditer(r's_keys_map_(\w+)\s*(?:=\s*)?\{(.*?)\};',src,re.S) and [] or []: pass
enum_consts={}
for m in re.finditer(r's_keys_map_(\w+)\s*(?:=\s*)?\{(.*?)\};',src,re.S):
    for a,b in re.findall(r'\{\s*"([^"]+)"\s*,\s*([^}]+?)\s*\}',m.group(2)):
        c=b.strip().split('(')[-1].rstrip(')').split('::')[-1].strip()
        enum_consts.setdefault((m.group(1),c),a)
for i,m in enumerate(ms):
    end=ms[i+1].start() if i+1<len(ms) else m.end()+5000
    blk=src[m.end():end]; k=m.group(1)
    if k not in defs or 'd' in defs[k]: continue
    d=re.search(r'set_default_value\(\s*new\s+ConfigOption(Float|Int|Percent|Bool|FloatOrPercent|String|Enum<\w+>)\s*\((.*?)\)\s*\)\s*;',blk,re.S)
    if not d: continue
    typ,val=d.group(1),d.group(2).strip()
    if typ=='Bool': v={'true':'1','false':'0'}.get(val)
    elif typ.startswith('Enum'):
        c=val.split('::')[-1].strip(); et=typ[5:-1]; v=enum_consts.get((et,c))
    elif typ=='String':
        mm2=re.fullmatch(r'L?\(?\s*"([^"]*)"\s*\)?',val); v=mm2.group(1) if mm2 else ('' if val=='' else None)
    elif typ=='FloatOrPercent':
        mm2=re.fullmatch(r'([-\d.e]+)\s*,\s*(true|false)',val); v=(mm2.group(1)+('%' if mm2.group(2)=='true' else '')) if mm2 else None
    else:
        v=val if re.fullmatch(r'-?[\d.]+(e-?\d+)?f?',val) else None
        if v: v=v.rstrip('f')
    if v is not None: defs[k]['d']=v

# --- Elegoo-Systemprofile ---
import json,glob,os,sys
import os
ROOT=PROOT
by={}
for f in glob.glob(ROOT+'/**/*.json',recursive=True):
    try: d=json.load(open(f))
    except Exception as e: continue
    if 'name' in d: by[d['name']]=(d,f)
def res(name):
    d,f=by[name]
    out={}
    if d.get('inherits'): out.update(res(d['inherits']))
    out.update(d); return out

APP_VERSION=(1,5,3,5) if TARGET=='elegoo' else (2,4,0,0)
SYSTEM={n for n,(d,f) in by.items() if d.get('instantiation')=='true'}
RENAMED={}
for n,(d,f) in by.items():
    for r in (d.get('renamed_from') or '').split(';'):
        if r.strip(): RENAMED[r.strip()]=n
problems=[];notes=[]
def P(m):problems.append(m)
LEGACY_RENAME={'enable_wipe_tower':'enable_prime_tower','wipe_tower_width':'prime_tower_width','wall_filament':'outer_wall_filament_id','sparse_infill_filament':'sparse_infill_filament_id','solid_infill_filament':'internal_solid_filament_id','support_material_extruder':'support_filament','infill_extruder':'sparse_infill_filament_id','top_one_wall_type':'only_one_wall_top','sparse_infill_anchor':'infill_anchor','sparse_infill_anchor_max':'infill_anchor_max','wall_infill_order':'wall_sequence'}
def legacy(k,v):
    k2=LEGACY_RENAME.get(k,k)
    if k2=='ensure_vertical_shell_thickness': v={'1':'ensure_all','0':'ensure_moderate'}.get(v,v)
    if k2=='support_type': v={'normal':'normal(manual)','tree':'tree(manual)','hybrid(auto)':'tree(auto)'}.get(v,v)
    if k2 in('sparse_infill_pattern','top_surface_pattern','bottom_surface_pattern','internal_solid_infill_pattern','ironing_pattern','support_ironing_pattern') and v=='zig-zag': v='rectilinear'
    if k2=='support_base_pattern' and v=='none': v='hollow'
    if k=='top_one_wall_type': v='1' if v!='none' else v
    if k2=='enable_arc_fitting' and defs.get(k2,{}).get('t')=='coEnum': v={'1':'enabled','0':'disabled','true':'enabled','false':'disabled'}.get(v,v)
    return k2,v
num=re.compile(r'^\s*[-+]?(\d+\.?\d*|\.\d+)')
def deser(k,v,where):
    """Simuliert set_deserialize: 'ok', 'subst' (Dialog), 'throw' (Ladefehler), 'unknown' (still ignoriert)."""
    k,v=legacy(k,v)
    d=defs.get(k)
    if not d: return 'unknown'
    t=d['t']; vec=t.endswith('s') and t not in('coPercent','coString','coPointsGroups')
    items=[v] if not vec else (v.split(';') if t=='coStrings' else v.split(','))
    if t=='coFloatsOrPercents' or t=='coPercents': items=v.split(',')
    for x in items:
        x=x.strip().strip('"')
        if t in('coEnum','coEnums'):
            if x not in d['e']: return 'subst'
        elif t in('coBool','coBools'):
            if x.lower() not in('0','1','true','false') and not (t=='coBools' and x=='nil'): return 'subst'
        elif t in('coFloat','coFloats','coInt','coInts','coPercent','coPercents','coFloatOrPercent','coFloatsOrPercents'):
            if x=='nil' and t.endswith('s'): continue
            if not num.match(x): return 'throw'
    return 'ok'
def semver(s):
    m=re.search(r'(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?',s); return tuple(int(g or 0) for g in m.groups()) if m else None

z=zipfile.ZipFile(sys.argv[1]); names=z.namelist()
# 1) Dateityp
gens=[]
for n in names:
    if n.endswith('.model'):
        t=z.read(n).decode()
        for m in re.finditer(r'<metadata name="Application">([^<]*)<',t): gens.append(m.group(1))
        if TARGET=='elegoo' and '<metadata name="OrcaSlicer">' in t: P('OrcaSlicer-Tag noch vorhanden in '+n)
generator=gens[-1] if gens else ''
if TARGET=='elegoo':
    ftype='Elegoo' if 'ElegooSlicer' in generator else ('BBS' if generator.startswith('BambuStudio-') else 'Other')
    if ftype!='Elegoo': P('Dateityp wäre '+ftype+' -> Dialog "may be incompatible / Load Whole File"')
    fv=semver(generator)
else:
    mm0=z.read('3D/3dmodel.model').decode()
    otag=re.findall(r'<metadata name="OrcaSlicer">([^<]*)<',mm0)
    isbbl=generator.startswith('BambuStudio-') or generator.startswith('OrcaSlicer-') or bool(otag)
    ftype='Orca' if otag else ('BBS' if isbbl else 'Other')
    fv=semver(otag[0]) if otag else semver(generator)
    if ftype!='Orca': P('Orca-Dateityp wäre '+ftype)
    if 'OrcaSlicer' in [m for n in names if n.endswith('.model') and n!='3D/3dmodel.model' for m in re.findall(r'<metadata name="(OrcaSlicer)">',z.read(n).decode())]: P('OrcaSlicer-Tag in Untermodell')
if fv and fv>APP_VERSION: P(f'Dateiversion {fv} > App {APP_VERSION} -> Versionsdialog möglich')
notes.append(f'[{TARGET}, Optionen aus {os.path.basename(os.path.dirname(os.path.dirname(os.environ.get("PCFG","es/x/y"))))}:{os.environ.get("PCFG","")[-30:]}] Generator={generator!r} -> From_{ftype}, Version {fv}')
# 2) Projekteinstellungen laden
cfg=json.loads(z.read('Metadata/project_settings.config'))
subst=[];unknown=[];thrown=[]
for k,v in cfg.items():
    if k in('name','from','version','inherits','setting_id','filament_id','type','description','instantiation','url','is_custom_defined','renamed_from'): continue
    sv=v if isinstance(v,str) else (';' if defs.get(k,{}).get('t')=='coStrings' else ',').join(map(str,v))
    r=deser(k,sv,'project')
    if r=='subst':subst.append((k,v))
    elif r=='throw':thrown.append((k,v))
    elif r=='unknown':unknown.append(k)
if subst:P('Projekt: Ersetzungsdialog für '+str(subst[:6]))
if thrown:P('Projekt: Ladefehler für '+str(thrown[:6]))
notes.append(f'Projekt: {len(cfg)} Schlüssel, {len(unknown)} unbekannt (still ignoriert): {unknown[:8]}')
M=len(cfg['filament_colour'])
for k in['filament_diameter','filament_settings_id','filament_self_index','filament_extruder_variant','filament_type','filament_ids']:
    if len(cfg.get(k,[]))!=M:P(f'{k} hat {len(cfg.get(k,[]))} statt {M} Einträge (normalize würde Filamente kürzen)')
if str(cfg.get('single_extruder_multi_material'))!='1':P('single_extruder_multi_material != 1')
if len(cfg['different_settings_to_system'])!=M+2 or len(cfg.get('inherits_group',[]))!=M+2:P('different_settings/inherits_group Länge falsch')
if len(cfg.get('flush_volumes_matrix',[]))!=M*M:P('flush matrix Größe falsch')
# 3) Profile
pn=cfg['printer_settings_id'];cn=cfg['print_settings_id'];fns=cfg['filament_settings_id']
def sysname(n): return n if n in SYSTEM else RENAMED.get(n)
# Eigene Filamentprofile (USERFILAMENTS=Pfade, getrennt mit os.pathsep): müssen von einem Elegoo-Systemprofil erben
UF={}
for f in [x for x in os.environ.get('USERFILAMENTS','').split(os.pathsep) if x]:
    d=json.load(open(f,encoding='utf-8'));UF[d['name']]=d
ig_all=cfg.get('inherits_group',[]);ds_all=cfg['different_settings_to_system']
FSKIP={'name','from','inherits','version','setting_id','base_id','user_id','updated_time','instantiation','is_custom_defined','type','compatible_printers','compatible_printers_condition','compatible_prints','compatible_prints_condition','filament_settings_id','filament_id','filament_extruder_variant','filament_self_index','filament_ids','filament_start_gcode','filament_end_gcode','print_host'}
for t,n in enumerate(fns):
    if n not in UF:
        if len(ig_all)>t+1 and ig_all[t+1]:P(f'Filament {n}: inherits_group gesetzt, aber kein eigenes Profil')
        continue
    u=UF[n];par=ig_all[t+1] if len(ig_all)>t+1 else ''
    if par!=u['inherits'] or not sysname(par):P(f'Eigenes Filament {n}: erbt nicht von {u["inherits"]!r} (Datei: {par!r})')
    want={k for k in u if k not in FSKIP and k in defs}
    got={x for x in ds_all[t+1].split(';') if x}
    if got!=want:P(f'Eigenes Filament {n}: geänderte Werte {sorted(got^want)}')
    for k in want:
        v=cfg.get(k);uv=u[k];uv0=uv[0] if isinstance(uv,list) else uv
        cv=v[t] if isinstance(v,list) else v
        if str(cv)!=str(uv0):P(f'Eigenes Filament {n}: {k}={cv!r} statt {uv0!r}')
ppar=pn
if TARGET=='orca':
    ig=cfg.get('inherits_group',[])
    ppar=ig[-1] if ig else ''
    if not sysname(ppar):P('COSMOS-Profil erbt nicht von einem Systemprofil: '+ppar)
    up=json.load(open(os.environ['USERPRINTER']))
    if up['name']!=pn:P(f'Druckername {pn!r} != Benutzerprofil {up["name"]!r}')
    if up['inherits']!=ppar:P('inherits passt nicht zum Benutzerprofil')
    skip={'name','from','inherits','version','printer_settings_id','print_host'}
    ukeys={k for k in up if k not in skip}
    dk={x for x in cfg['different_settings_to_system'][-1].split(';') if x}
    if dk!=ukeys:P(f'Druckerdiff {sorted(dk^ukeys)}')
    for k in ukeys:
        if cfg.get(k)!=up[k]:P(f'Wert {k} weicht vom Benutzerprofil ab: {cfg.get(k)!r} vs {up[k]!r}')
    for k in ('machine_start_gcode','machine_end_gcode'):
        if re.search(r'\bM729\b|\bM8213\b',str(cfg.get(k))):P('Alte Elegoo-Befehle im G-Code -> COSMOS Not-Stopp')
    for n in [cn,*fns]:
        if n not in UF and not sysname(n):P('Kein Systemprofil: '+n)
else:
    for n in [pn,cn,*fns]:
        if n not in UF and not sysname(n):P('Kein Systemprofil: '+n)
    if ig_all[0] or ig_all[-1]:P('inherits_group nicht leer -> Werte würden vom geerbten Profil überschrieben')
if sysname(cn) and ppar in by and ppar not in res(cn).get('compatible_printers',[]):P('Druckprofil nicht kompatibel')
for n in fns:
    nn=UF[n]['inherits'] if n in UF else n
    if sysname(nn) and nn in by and ppar not in res(nn).get('compatible_printers',[]):P('Filament nicht kompatibel: '+n)
dlist=[x for x in cfg['different_settings_to_system'][0].split(';') if x]
if any(x for t,x in enumerate(ds_all[1:-1]) if fns[t] not in UF) or (TARGET=='elegoo' and ds_all[-1]):P('Filament/Drucker als geändert markiert')
gk={'machine_start_gcode','machine_end_gcode','change_filament_gcode','layer_change_gcode','before_layer_change_gcode','filament_start_gcode','filament_end_gcode'}
if gk&set(dlist):P('G-Code als geändert markiert -> Dialog "Modified G-code"')
for x in cfg['different_settings_to_system'][1:1+M]:
    if gk&set(x.split(';')):P('Filament-G-Code geändert -> Dialog "Modified G-code"')
base=res(cn) if cn in by else {}
for k in dlist:
    notes.append(f'  Prozess geändert: {k}: Elegoo {base.get(k,"(Standard "+str(defs.get(k,{}).get("d"))+")")} -> {cfg.get(k)}')
notes.append(f'Drucker {pn} | Prozess {cn} | Filamente {fns} | Farben {cfg["filament_colour"]} | Bett {cfg.get("curr_bed_type")}')
# 4) Embedded-Profile / Altlasten
for n in names:
    if re.match(r'Metadata/(print_setting|process_settings|filament_settings|machine_settings)_\d+\.config$',n) or n in('Metadata/print_profile.config','Metadata/slice_info.config') or re.match(r'Metadata/plate_\d+\.(gcode|json)',n):
        P('Altlast noch vorhanden: '+n)
for n in names:
    if n.endswith('.rels'):
        for tg in re.findall(r'Target="/?([^"]+)"',z.read(n).decode()):
            if tg not in names:P(f'{n} verweist auf fehlende Datei {tg}')
# 5) Modelleinstellungen
ms=z.read('Metadata/model_settings.config').decode() if 'Metadata/model_settings.config' in names else ''
SPECIAL={'name','module','matrix','source_file','source_object_id','source_volume_id','source_offset_x','source_offset_y','source_offset_z','source_in_inches','source_in_meters','mesh_shared','volume_type','part_type','object_id','instance_id','identify_id','plater_id','plater_name','locked','thumbnail_file','thumbnail_no_light_file','top_file','pick_file','gcode_file','pattern_bbox_file','filament_maps','filament_map_mode','first_layer_print_sequence','other_layers_print_sequence','other_layers_print_sequence_nums','bed_type','print_sequence','spiral_mode','label_object_enabled','filament_volume_maps','limit_filament_maps'}
bad=[]
for k,v in re.findall(r'<metadata key="([^"]+)" value="([^"]*)"/>',ms):
    if k=='extruder':
        if not(0<=int(v)<=M):P(f'extruder {v} > {M}')
        continue
    if k in SPECIAL: continue
    r=deser(k,v,'object')
    if r in('subst','throw'):bad.append((k,v,r))
if bad:P('Objekteinstellungen: '+str(bad[:6]))
for v in re.findall(r'key="first_layer_print_sequence" value="([^"]*)"',ms):
    if any(int(x)>M for x in v.split()):P('Druckreihenfolge verweist auf Filament > M')
if 'key="bed_type"' in ms:P('Platten-Betttyp aus Bambu noch drin')
if re.search(r'key="gcode_file" value="[^"]+"',ms):P('gcode_file verweist noch auf Datei')
for v in re.findall(r'key="filament_maps" value="([^"]*)"',ms):
    if len(v.split())!=M:P('filament_maps Länge != M')
# 6) Bemalung / Farbwechsel
def states(h):
    out=[];i=len(h)-1
    while i>=0:
        n=int(h[i],16);i-=1
        if n&3:continue
        s=n>>2
        if s==3:
            while True:
                e=int(h[i],16);i-=1;s+=e
                if e!=15:break
        out.append(s)
    return out
mx=0
for n in names:
    if n.endswith('.model'):
        for h in re.findall(r'(?:paint_color|mmu_segmentation)="([0-9A-Fa-f]+)"',z.read(n).decode()):mx=max([mx]+states(h))
if mx>M:P(f'Bemalung nutzt Farbe {mx} > {M}')
if 'Metadata/custom_gcode_per_layer.xml' in names:
    for e in re.findall(r'type="2" extruder="(\d+)"',z.read('Metadata/custom_gcode_per_layer.xml').decode()):
        if not 1<=int(e)<=M:P('Farbwechsel auf Filament '+e)
# 7) Lage auf dem Bett (Platte 1 Rasterursprung 0,0) und Reinigungsturm
mm=z.read('3D/3dmodel.model').decode()
notes.append(f'Bemalung max. Farbe {mx}; Objekte: {len(re.findall(r"<item ",mm))}')
if 'wipe_tower_x' in cfg:
    x,y=float(cfg['wipe_tower_x'][0]),float(cfg['wipe_tower_y'][0]);w=float(cfg.get('prime_tower_width',35))
    if not(0<=x<=256-w and 0<=y<=256-10):P(f'Reinigungsturm außerhalb: {x},{y}')
    notes.append(f'Reinigungsturm Platte 1 bei {x},{y}')
# 8) Konsistenz: Build, Objekte, Platten, Teil-Dateien, Index-Dateien
items=re.findall(r'<item\b[^>]*objectid="([^"]+)"',mm)
res_ids=re.findall(r'<object id="([^"]+)"',mm)
for i in items:
    if i not in res_ids:P('Build verweist auf fehlendes Objekt '+i)
for pth in re.findall(r'p:path="/?([^"]+)"',mm):
    if pth not in names:P('Komponente verweist auf fehlende Datei '+pth)
plates=re.findall(r'<plate>([\s\S]*?)</plate>',ms)
inst=[x for pl in plates for x in re.findall(r'key="object_id" value="([^"]+)"',pl)]
for x in inst:
    if x not in items:P('Platte enthält Objekt ohne Build-Eintrag '+x)
for x in set(items):
    if ms and x not in inst:P('Objekt keiner Platte zugeordnet '+x)
ms_objs=re.findall(r'<object id="([^"]+)">',ms)
for x in set(items):
    if ms and x not in ms_objs:P('Objekt ohne Modelleinstellungen '+x)
for x in ms_objs:
    if x not in items:P('Modelleinstellungen für entferntes Objekt '+x)
nobj=len(dict.fromkeys(items))
for n in ['Metadata/layer_config_ranges.xml','Metadata/cut_information.xml']:
    if n in names:
        for k in re.findall(r'<object\s+id="(\d+)"',z.read(n).decode()):
            if not 1<=int(k)<=nobj:P(f'{n}: Objektindex {k} > {nobj}')
for n in ['Metadata/brim_ear_points.txt','Metadata/layer_heights_profile.txt']:
    if n in names:
        for k in re.findall(r'object_id=(\d+)\|',z.read(n).decode()):
            if not 1<=int(k)<=nobj:P(f'{n}: Objektindex {k} > {nobj}')
pids=[re.search(r'plater_id" value="([^"]+)"',pl).group(1) for pl in plates]
notes.append(f'Platten {pids}, Objekte {nobj}, Wipe-Tower-Einträge {len(cfg.get("wipe_tower_x",[]))}')
if plates and 'wipe_tower_x' in cfg and len(cfg['wipe_tower_x'])!=len(plates):P('wipe_tower_x Anzahl != Plattenanzahl')
for pl in plates:
    for v in re.findall(r'value="(Metadata/[^"]+\.png)"',pl):
        if v not in names:P('Plattenbild fehlt '+v)
print('ERGEBNIS:', 'OK – keine Probleme' if not problems else f'{len(problems)} PROBLEM(E)')
for p in problems:print('  ✗',p)
for n in notes:print('  ·',n)

sys.exit(1 if problems else 0)
