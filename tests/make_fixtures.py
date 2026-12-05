"""Erzeugt synthetic_multiplate.3mf: ein künstliches Bambu-Studio-Projekt mit 5 Platten für die Tests.

Enthält, was in echten MakerWorld-Projekten vorkommt, ohne fremde Modelle weiterzugeben:
  Platte 1  Objekt A: zwei Teile in Filament 1 und 2
  Platte 2  Objekt B: Bemalung in Filament 3 und 4
  Platte 3  Objekt C: Filament 5, Farbwechsel nach Höhe zu 6 und 7, Höhenbereich mit eigenem Filament
            + eine Kopie von Objekt A (Instanz über Plattengrenzen)
  Platte 4  leer
  Platte 5  Objekt D: Filament 3 mit Stützblocker (Filament 7 – zählt nicht als Farbe)
Die Projekteinstellungen stammen aus einer Kalibrierdatei von Bambu Studio (AGPL-3.0), Drucker H2S (Bett 340 × 320 mm).
Aufruf: python3 tests/make_fixtures.py
"""
import zipfile,json,io,os,struct,zlib
HERE=os.path.dirname(os.path.abspath(__file__))
TEMPLATE=os.path.join(HERE,'fixtures','auto_pa_line_single_all.3mf')
OUT=os.path.join(HERE,'fixtures','synthetic_multiplate.3mf')
COLORS=['#E2533C','#F2C230','#2F8F5B','#2F6FBE','#FFFFFF','#202020','#B357F0']
N=len(COLORS)
BED=(340,320);GAP=0.2

def enc(s):
    out=[]
    if s<3: out.append(s<<2)
    else:
        out.append(0xC);q=s-3
        while q>=15: out.append(15);q-=15
        out.append(q)
    return ''.join('%X'%x for x in reversed(out))

def box(w,d,h,paint=None):
    v=[(x,y,z) for z in (0,h) for y in (0,d) for x in (0,w)]
    tri=[(0,2,1),(1,2,3),(4,5,6),(5,7,6),(0,1,4),(1,5,4),(2,6,3),(3,6,7),(0,4,2),(2,4,6),(1,3,5),(3,7,5)]
    vs=''.join(f'<vertex x="{a}" y="{b}" z="{c}"/>' for a,b,c in v)
    ts=''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"'+(f' paint_color="{enc(paint[i])}"' if paint and paint[i] else '')+'/>' for i,(a,b,c) in enumerate(tri))
    return f'<mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh>'

def png(w,h,rgb):
    raw=b''.join(b'\x00'+bytes(rgb)*w for _ in range(h))
    ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+ch(b'IDAT',zlib.compress(raw))+ch(b'IEND',b'')

def thumb(plate):
    """Isometrische Vorschau der Platte (wie Bambu Studio sie speichert), mit Pillow gezeichnet."""
    from PIL import Image, ImageDraw
    W=256;img=Image.new('RGBA',(W,W),(0,0,0,0));d=ImageDraw.Draw(img)
    hexrgb=lambda h:tuple(int(h[k:k+2],16) for k in (1,3,5))
    shade=lambda c,f:tuple(max(0,min(255,int(v*f))) for v in c)
    P=lambda x,y,z:(W/2+(x-y)*1.9,W*0.56+(x+y)*0.95-z*2.5)
    def block(x,y,z,w,dd,h,col):
        c=hexrgb(col);x0,y0=x-62,y-62
        top=[P(x0,y0,z+h),P(x0+w,y0,z+h),P(x0+w,y0+dd,z+h),P(x0,y0+dd,z+h)]
        left=[P(x0,y0+dd,z),P(x0+w,y0+dd,z),P(x0+w,y0+dd,z+h),P(x0,y0+dd,z+h)]
        right=[P(x0+w,y0,z),P(x0+w,y0+dd,z),P(x0+w,y0+dd,z+h),P(x0+w,y0,z+h)]
        for poly,f in ((left,.72),(right,.55),(top,1.0)):d.polygon(poly,fill=shade(c,f)+(255,),outline=shade(c,.35)+(255,))
    C=COLORS
    if plate==0:block(42,42,0,40,40,10,C[0]);block(52,52,10,20,20,10,C[1])
    if plate==1:block(47,47,0,30,30,10,C[2]);block(47,47,10,30,30,10,C[3])
    if plate==2:
        block(22,37,0,50,50,10,C[4]);block(22,37,10,50,50,10,C[5]);block(22,37,20,50,50,10,C[6])
        block(82,42,0,40,40,10,C[0]);block(92,52,10,20,20,10,C[1])
    if plate==4:block(47,47,0,30,30,15,C[2])
    buf=io.BytesIO();img.save(buf,'PNG',optimize=True);return buf.getvalue()

cols=3  # 5 Platten -> 3 Spalten
def origin(i): return ((i%cols)*BED[0]*(1+GAP),-(i//cols)*BED[1]*(1+GAP))

# Objekte: id -> (Name, Basisfilament, [(Teil-Mesh, Versatz, Filament, Untertyp)])
OBJ={
 2:('Objekt A',1,[(box(40,40,10),(0,0,0),1,'normal_part'),(box(20,20,10),(10,10,10),2,'normal_part')]),
 4:('Objekt B',3,[(box(30,30,20,paint=[3,3,4,4,0,0,3,4,0,0,3,4]),(0,0,0),3,'normal_part')]),
 6:('Objekt C',5,[(box(50,50,30),(0,0,0),5,'normal_part')]),
 8:('Objekt D',3,[(box(30,30,15),(0,0,0),3,'normal_part'),(box(10,10,10),(10,10,0),7,'support_blocker')]),
}
SIZE={2:(40,40),4:(30,30),6:(50,50),8:(30,30)}
# Build-Einträge: (Objekt, Instanz, Platte, Versatz zur Bettmitte)
ITEMS=[(2,0,0,(0,0)),(4,0,1,(0,0)),(6,0,2,(-40,0)),(2,1,2,(50,0)),(8,0,4,(0,0))]

sub=[];comp={};nid=100
for oid,(name,ex,parts) in OBJ.items():
    comp[oid]=[]
    for mesh,off,_,_ in parts:
        nid+=1;sub.append(f'  <object id="{nid}" type="model">{mesh}</object>')
        comp[oid].append((nid,off))
model=['<?xml version="1.0" encoding="UTF-8"?>',
 '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">',
 ' <metadata name="Application">BambuStudio-02.07.01.57</metadata>',' <metadata name="BambuStudio:3mfVersion">1</metadata>',' <metadata name="Title">Canvas converter test project</metadata>',' <resources>']
for oid in OBJ:
    model.append(f'  <object id="{oid}" type="model"><components>'+''.join(f'<component p:path="/3D/Objects/parts.model" objectid="{c}" transform="1 0 0 0 1 0 0 0 1 {o[0]} {o[1]} {o[2]}"/>' for c,o in comp[oid])+'</components></object>')
model.append(' </resources>');model.append(' <build>')
for oid,inst,pl,(dx,dy) in ITEMS:
    ox,oy=origin(pl);w,d=SIZE[oid]
    model.append(f'  <item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {ox+BED[0]/2-w/2+dx} {oy+BED[1]/2-d/2+dy} 0" printable="1"/>')
model+=[' </build>','</model>']
submodel='<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n <metadata name="Application">BambuStudio-02.07.01.57</metadata>\n <resources>\n'+'\n'.join(sub)+'\n </resources>\n <build/>\n</model>'

ms=['<?xml version="1.0" encoding="UTF-8"?>','<config>']
for oid,(name,ex,parts) in OBJ.items():
    ms.append(f'  <object id="{oid}">\n    <metadata key="name" value="{name}"/>\n    <metadata key="extruder" value="{ex}"/>')
    if oid==6: ms.append('    <metadata key="wall_loops" value="3,3"/>\n    <metadata key="sparse_infill_pattern" value="zig-zag"/>')
    for k,(mesh,off,pex,st) in enumerate(parts,1):
        ms.append(f'    <part id="{k}" subtype="{st}">\n      <metadata key="name" value="{name} {k}"/>\n      <metadata key="matrix" value="1 0 0 {off[0]} 0 1 0 {off[1]} 0 0 1 {off[2]} 0 0 0 1"/>\n      <metadata key="extruder" value="{pex}"/>\n    </part>')
    ms.append('  </object>')
names=['Base','Painted','Height colours','Empty','Blocker']
for i in range(5):
    ms.append(f'  <plate>\n    <metadata key="plater_id" value="{i+1}"/>\n    <metadata key="plater_name" value="{names[i]}"/>\n    <metadata key="locked" value="false"/>\n    <metadata key="gcode_file" value="Metadata/plate_{i+1}.gcode"/>\n    <metadata key="thumbnail_file" value="Metadata/plate_{i+1}.png"/>\n    <metadata key="top_file" value="Metadata/top_{i+1}.png"/>\n    <metadata key="pick_file" value="Metadata/pick_{i+1}.png"/>\n    <metadata key="filament_map_mode" value="Auto For Flush"/>\n    <metadata key="bed_type" value="Cool Plate"/>')
    seen=set()
    for oid,inst,pl,_ in ITEMS:
        if pl==i and oid not in seen:
            seen.add(oid);ms.append(f'    <model_instance>\n      <metadata key="object_id" value="{oid}"/>\n      <metadata key="instance_id" value="{inst}"/>\n      <metadata key="identify_id" value="{oid*10+inst}"/>\n    </model_instance>')
    ms.append('  </plate>')
ms.append('  <assemble>')
for oid,inst,pl,_ in ITEMS: ms.append(f'   <assemble_item object_id="{oid}" instance_id="{inst}" transform="1 0 0 0 1 0 0 0 1 0 0 0" offset="0 0 0" />')
ms+=['  </assemble>','</config>']

cg='''<?xml version="1.0" encoding="utf-8"?>
<custom_gcodes_per_layer>
<plate>
<plate_info id="3"/>
<layer top_z="10" type="2" extruder="6" color="#202020" extra="" gcode="tool_change"/>
<layer top_z="20" type="2" extruder="7" color="#B357F0" extra="" gcode="tool_change"/>
<mode value="MultiAsSingle"/>
</plate>
</custom_gcodes_per_layer>'''
# Höhenbereich und Brim-Ohren: Objekt-Index in Reihenfolge der Build-Einträge (A=1, B=2, C=3, D=4)
lcr='''<?xml version="1.0" encoding="utf-8"?>
<objects>
 <object id="3">
  <range min_z="25" max_z="30">
   <option opt_key="extruder">7</option>
   <option opt_key="layer_height">0.2</option>
  </range>
 </object>
</objects>'''
brim='object_id=4|10 10 0 3\nobject_id=1|5 5 0 3\n'

t=zipfile.ZipFile(TEMPLATE)
cfg=json.loads(t.read('Metadata/project_settings.config'))
M0=len(cfg['filament_colour'])
for k,v in list(cfg.items()):
    if not isinstance(v,list):continue
    if len(v)==M0:cfg[k]=v[:N]
    elif len(v)==M0*M0:cfg[k]=[v[r*M0+c] for r in range(N) for c in range(N)]
    elif len(v)==2*M0:cfg[k]=v[:2*N]
    elif len(v)==M0+2 and k in('different_settings_to_system','inherits_group'):cfg[k]=[v[0]]+v[1:N+1]+[v[-1]]
cfg['filament_colour']=COLORS[:]
cfg['filament_type']=['PLA','PLA','PETG','PLA','PLA','PLA','TPU']
cfg['filament_settings_id']=['Bambu PLA Basic @BBL H2S','Bambu PLA Matte @BBL H2S','Bambu PETG HF @BBL H2S','Bambu PLA Silk+ @BBL H2S','Bambu PLA Basic @BBL H2S','Bambu PLA Basic @BBL H2S','Generic TPU @BBL H2S']
cfg['wipe_tower_x']=['200']*5;cfg['wipe_tower_y']=['200']*5
cfg['layer_height']='0.16';cfg['print_settings_id']='0.16mm Optimal @BBL H2S'
cfg['wall_loops']='3';cfg['different_settings_to_system'][0]+=';wall_loops'

ct='''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
 <Default Extension="png" ContentType="image/png"/>
 <Default Extension="gcode" ContentType="text/x.gcode"/>
</Types>'''
rels='''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
 <Relationship Target="/Metadata/plate_1.png" Id="rel-2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/>
</Relationships>'''
mrels='''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/Objects/parts.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>'''
z=zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED)
z.writestr('[Content_Types].xml',ct);z.writestr('_rels/.rels',rels);z.writestr('3D/_rels/3dmodel.model.rels',mrels)
z.writestr('3D/3dmodel.model','\n'.join(model));z.writestr('3D/Objects/parts.model',submodel)
z.writestr('Metadata/project_settings.config',json.dumps(cfg,indent=4))
z.writestr('Metadata/model_settings.config','\n'.join(ms))
z.writestr('Metadata/custom_gcode_per_layer.xml',cg)
z.writestr('Metadata/layer_config_ranges.xml',lcr)
z.writestr('Metadata/brim_ear_points.txt',brim)
z.writestr('Metadata/slice_info.config','<?xml version="1.0" encoding="UTF-8"?>\n<config/>')
for i in range(5):
    if i==3:continue  # leere Platte ohne Vorschaubild
    z.writestr(f'Metadata/plate_{i+1}.png',thumb(i))
    for kind in ('top','pick'):z.writestr(f'Metadata/{kind}_{i+1}.png',png(64,64,(40,40,40)))
z.close()
print('geschrieben:',OUT)
