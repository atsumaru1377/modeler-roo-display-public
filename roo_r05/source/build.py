"""Roo modular hex r05. Blender 5.2, manifold3d 4.0.0. Units mm."""
from pathlib import Path
import sys,math,json,argparse
from math import radians,cos,sin,sqrt,pi
src=Path(__file__).resolve().parent
sys.path[:0]=[str(src),str(src.parent/'.deps')]
import bpy,bmesh
from mathutils import Vector
import manifold3d as m
from mesh_harness import *
args=argparse.ArgumentParser()
args.add_argument('--out',type=Path,required=True)
args.add_argument('--gap',type=float,default=2,help="tile gap")
args.add_argument('--guide',type=float,default=.5,help='radial play at 48 mm collar')
args.add_argument('--pitch',type=float,default=220)
args.add_argument('--fit',type=float,default=.3,help="dovetail clearance per side")
args.add_argument('--views',action='store_true')
args.add_argument('--beauty',action='store_true')
args.add_argument('--thread',type=float,default=.35,help='radial clearance')
a=args.parse_args(sys.argv[sys.argv.index('--')+1:])
if not (.25<=a.thread<=.45 and .2<=a.fit<=.45 and 1.8<=a.gap<=2.0 and .35<=a.guide<=.65 and 218<=a.pitch<=225):raise ValueError('outside design range')
out=a.out.resolve(); st=out/'STL'; st.mkdir(parents=True,exist_ok=True)
setup_scene()
M=m.Manifold
def C(r,z0,z1,x=0,y=0,n=96):return M.cylinder(z1-z0,r,quality=n).translate((x,y,z0))
def box(x,y,z,X,Y,Z):return M.cube((X-x,Y-y,Z-z)).translate((x,y,z))
def spin(p,t):return p.rotate((0,0,t))
def xy(r,t):return r*cos(radians(t)),r*sin(radians(t))
def Rbox(x,y,z,X,Y,Z,r):
    return M.batch_hull([C(r,z,Z,i,j,48) for i in (x+r,X-r) for j in (y+r,Y-r)])
def diff(p,tools):return M.batch_boolean([p]+tools,m.OpType.Subtract)
def add(parts):return M.batch_boolean(parts,m.OpType.Add)
def flip(p,h):return p.rotate((180,0,0)).translate((0,0,h))
def to_obj(p,name):
    assert p.status()==m.Error.NoError and len(p.decompose())==1,name
    mesh=p.simplify(0.00005).to_mesh()
    vertices=mesh.vert_properties[:,:3].copy()
    vertices[abs(vertices[:,2])<0.00005,2]=0
    data=bpy.data.meshes.new(name);data.from_pydata(vertices.tolist(),[],mesh.tri_verts.tolist());data.update()
    bm=bmesh.new();bm.from_mesh(data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.0005)
    bm.to_mesh(data);bm.free()
    return link_with_outward_normals(name,data)
recs={};parts={};solids={}
def save(i,p,name,count,expected=None):
    obj=to_obj(p,name) if isinstance(p,M) else p
    obj.name=name
    if isinstance(p,M):solids[i]=p
    bpy.context.view_layer.update()
    rec=check_mesh(obj)
    assert max(rec['bounds_mm'][:2])<=246 and rec['bottom_z_mm']==0,rec
    if expected:assert all(abs(u-v)<.02 for u,v in zip(rec['bounds_mm'],expected)),rec
    rec['stl']=check_export(export_stl(obj,st/(name+'.stl')),rec)
    rec['qty']=count;recs[i]=rec;parts[i]=obj;obj.hide_render=True
    print('OK',i,rec['bounds_mm'],rec['solid_volume_mm3'],flush=True)
def ring(name,h,r,b):
    return revolve(name,[(0,r-.35),(.35,r),(h-.35,r),(h,r-.35),(h,b+.25),(h-.25,b),(.25,b),(0,b+.25)])
A=100.8;P=2*A+a.gap;S=2*A/sqrt(3);H=a.pitch-72
tri=[0,120,240];six=range(0,360,60)

modes=[('slide',43.8),('roll',45.)]; 
def thru(r,t,h):return C(2.85,-1,h+1,*xy(r,t),48)
def up(p,z):return p.translate((0,0,z))
def down(p,z):return flip(p,z)
def overlap(p,q):return round(abs((p^q).volume()),6)
def hexagon(h):
 k=2/sqrt(3)
 return spin(add([M.cylinder(.6,S-.6*k,S,quality=6),up(M.cylinder(h-1.2,S,quality=6),.6),up(M.cylinder(.6,S,S-.6*k,quality=6),h-.6)]),30)
# Vertical drop-in joint, wider toward the axis. Slots are open upward.
def key(c,h):
 # The sloping edge joins (73,31) to (91,22).
 q=c*sqrt(1.25)
 return m.CrossSection([[(68-c,-28-c),(71-c,-31-c),(73,-31-q),(91,-22-q),(109,-22-q),(109,22+q),(91,22+q),(73,31+q),(71-c,31+c),(68-c,28+c)]]).extrude(h)
seat=hexagon(16).translate((P,0,0))+key(0,16)
save('tile',seat.translate((-P,0,0)),'01_tile_r05_AF201p6_key68',12,[P+A-68,2*S,16])
import numpy as np
# Coarse single start trapezoidal right hand thread, pitch 4.8, depth 1.6.
# Mesh sampling is 0.05 or 0.025 mm / angle, aligned with the two flanks.
from functools import lru_cache
@lru_cache(None)
def screwform(r,h,c=None):
    n=192 if r<30 else 288
    female=c is not None
    start=-.4
    end=h+.4 if female else h
    z=np.linspace(start,end,1+round((end-start)/.05)).reshape((-1,1))
    angle=np.arange(n)[None,:]/n
    dh=np.abs(((z-4.8*angle+2.4)%4.8)-2.4)
    rad=r-1.6+np.clip(2.-dh,0,1.6)
    if female:rad=np.maximum(rad+c,r+.55-np.maximum(z,0))
    else:rad=np.minimum(rad,r-1.8+(h-z))
    v=np.stack((np.cos(2*pi*angle)*rad,np.sin(2*pi*angle)*rad,z+np.zeros_like(rad)),axis=-1).reshape((-1,3))
    k=np.arange(len(v)-n);j=k+1-n*((k+1)%n==0)
    # Across z the rising helix follows diagonal from lower i to upper i+1.
    t=np.arange(n);u=(t+1)%n;L=len(v)-n
    faces=np.vstack((np.stack((k,j,j+n),1),np.stack((k,j+n,k+n),1),
                     np.stack((t[1:-1],np.zeros(n-2,int),t[2:]),1),
                     np.stack((t[1:-1]+L,t[2:]+L,np.full(n-2,L)),1)))
    sol=M(m.Mesh(v.astype(np.float32),faces.astype(np.uint32))).simplify(.003)
    assert sol.status()==m.Error.NoError
    return sol
ct=round(100*a.thread)
def female36(c):
    return screwform(18,20,c)+C(18.6,19.3,20.2,n=192)+up(M.cylinder(5,18.6,13.6,quality=192),20.2)
def flange(r,h):
    return C(r,0,h,n=256)
def ring80(c,height=10,outer=99):
    return flange(outer,height)-screwform(40,height,c)
core=ring80(a.thread)
save('core',core,'02_lock_r05_D198_P48_c%03d'%ct,2,[198,198,10])
def cutout(c):return up(key(c,18),10)
hub=diff(C(120,0,10,n=360)+up(hexagon(16.2),10)+up(screwform(40,9.6),26.2),[C(24+a.guide,-1,38,n=256)]+[spin(cutout(a.fit),t) for t in six])
save('hub',hub,'03_rotor_r05_D240_P48_fit%03d'%round(a.fit*100),2,[240,240,35.8])
def saddles():
 return add([box(u,-10,7.5,v,10,26)-box(47.6,-4.2,17,78.4,4.2,28) for u,v in [(44,57.5),(68.5,82)]])

def pad():
 return add([C(8,7.5,29.4,63,0),M.cylinder(1.4,8,6.6,quality=96).translate((63,0,29.4))])
feet=list(range(30,360,60))
peg=[67,101]
# keyhole entry to inner side, then slide outward 16. The locating pin engages on lowering.
def foot_holes():
    return add([C(3.9,-1,9,76,13)]+[C(7.95,-1,9,r-16,0)+box(r-16,-5.25,-1,r,5.25,9)+C(5.25,-1,9,r,0) for r in peg])
disk=diff(C(112,0,8,n=360),[spin(foot_holes(),t) for t in feet])
def spigot(r):
    return C(4.8,12,23.4,r,0)+M.cylinder(2.7,4.8,7.5,quality=96).translate((r,0,23.4))+C(7.5,26.1,28.6,r,0)
foot=add([Rbox(55,-23,0,260,23,13,10),C(3.5,12,14.8,76,13)]+[spigot(r) for r in peg])
save('foot',foot,'05_foot_r05_L205_key16',6,[205,46,28.6])
def axle(shape,h):
    return diff(shape+C(24,0,h,n=256)+up(screwform(18,19.2),h),[female36(a.thread),C(14,20,h+21,n=192)])
fixed=axle(add([disk]+[spin(saddles(),t) for t in tri]+[spin(pad(),t+60) for t in tri]),72)
save('fixed',fixed,'04_base_r05_D224_P48_c%03d'%ct,2,[224,224,91.2])
mast=axle(flange(52,9),H)
save('mast',mast,'06_mast_r05_H%g_P48_c%03d'%(H,ct),1,[104,104,H+19.2])
lid=flange(52,6)+up(M.cylinder(20,52,33,quality=256),6)
lid=flip(lid-screwform(18,20,a.thread),26)
save('lid',lid,'07_cap_r05_D104_P48_c%03d'%ct,1,[104,104,26])
save('shim',revolve('shim',[(0,5.5),(1.8,5.5),(1.8,4.2),(0,4.2)],128),'08_OPT_shim_r05_OD11_ID8p4_h1p8',0,[11,11,1.8])
save('test',box(40,-15,0,86,15,8)+saddles(),'T1_roller_r05_pin84',0,[46,30,26])
# Reduced footprint test joint, kept at actual size.
tongue=key(0,16)^box(65,-34,-1,108,34,18)
save('key',tongue,'T3_tab_r05_w62',0)
for ix,c in enumerate([.2,.3,.4]):
 shoe=diff(box(60,-39,0,100,39,20.2),[up(key(c,18),4)]+[C(1.2,19,21,64,-14+j*7,24) for j in range(ix+1)])
 save('fit%d'%ix,shoe,'T4_%d_r05_c%03d'%(ix+1,round(c*100)),0)
for dia in [36,80]:
 r=dia/2
 save('male%d'%dia,(C(r+3,0,3,n=192)+up(screwform(r,9.6),3))-C(r-5,-1,14,n=192),'T%d_male_r05_D%d_P48'%(dia,dia),0,[dia+6,dia+6,12.6])
 for i,c in enumerate([.25,.35,.45]):
    save('nut%d_%d'%(dia,i),diff(flange(r+5,8)-screwform(r,8,c),[C(.8,7,9,r+3,3*j-3) for j in range(i+1)]),'T%d_ring_r05_D%d_P48_c%03d'%(dia,dia,c*100),0,[dia+10,dia+10,8])
save('fkey',foot^box(55,-23,-1,118,23,31),'T5_foot_r05_key16',0,[63,46,28.6])
save('fslot',disk^spin(box(39,-24,-1,114,24,9),30),'T6_base_r05_key16',0)
checks={}
fd=up(fixed,13);post=up(mast,85);cap=down(lid,111)
checks['lid']=overlap(fd,cap)
checks['lower_thread']=overlap(fd,post)
checks['upper_thread']=overlap(up(fd,a.pitch),post)
for step,(x,z) in enumerate([(-16,29),(-16,12),(-16,2.1),(-13,2.1),(-8,2.1),(-3,2.1),(0,2.1),(0,0)]):
 leg=spin(foot.translate((x,0,-z)),30)
 checks['foot%d'%step]=overlap(fd,leg)+overlap(leg,spin(leg,60))
for mode,z in modes:
 tile=up(seat,z+10);rotor=up(hub,z);cover=up(core,z+26.2)
 assembly=[tile,rotor,cover]
 checks[mode+'adjacent']=overlap(tile,spin(tile,60))
 checks[mode+'cover']=overlap(tile,cover)+overlap(tile,rotor)+overlap(rotor,cover)
 checks[mode+'guide']=sum(overlap(post,p)+overlap(fd,p)+overlap(cap,p) for p in assembly)
 for t in tri:
  if mode=='roll':
   loc=lambda v,x:spin(v.rotate((0,90,0)).translate((x,0,34)),t)
   roll=loc(C(11,0,7)-C(4,-1,8),59.5);pin=loc(C(4,0,30),48)
   checks[mode+'roller%d'%t]=overlap(fd,roll)+overlap(fd,pin)+overlap(rotor,roll)
for j in range(3):checks['coupon%d'%j]=overlap(up(tongue,4),solids['fit%d'%j])
for d in [36,80]:
 for i in range(3):
  checks['thread%d_%d'%(d,i)]=overlap(solids['male%d'%d],up(solids['nut%d_%d'%(d,i)],3))
for theta in (45,120,270,540,900,1350):
 checks['post_%d'%theta]=overlap(fd,up(spin(post,theta),theta/75))
 if theta<720:checks['cover_%d'%theta]=overlap(hub,up(spin(core,theta),26.2+theta/75))
print(checks,flush=True)
assert max(checks.values())<.001,checks
clear={'turn_radius':math.hypot(P+A,S/2),
 'slide_levels':[69.8,69.8+a.pitch,69.8+2*a.pitch],'bearing_levels':[71,71+a.pitch,71+2*a.pitch],
 'glide_to_bearing_z':1.2,'glide_contact_radius':63,'contact_path_margin':120-63-8-a.guide,
 'plush_to_hex_side':A-65/2-75*sqrt(3)/2,'min_upper_clearance':a.pitch-16-1.2-180,
 'plush_to_next_rotor':P-65-120-2*a.guide,'guide_radial':a.guide,
 'flange_z_slide':5,'flange_z_roll':3.8,'retainer_clearance':.2,'thread_radial':a.thread,
 'foot_pin_radial':.4,'seat_to_saddle_z':43.8-39,'pin_end_total':.8,'shim_play':.4}
assert clear['turn_radius']<=310 and min(v for v in clear.values() if isinstance(v,(int,float)))>0
increase={'tile':6,'core':1,'hub':1,'fixed':1,'mast':1}
for k,v in recs.items():v['add_one']=increase.get(k,0)
recs['shim']['optional_per_level']=6
summary={'inputs':{k:str(v) for k,v in vars(a).items()},'parts':recs,'intersection_mm3':checks,'geometric_mm':clear}
(out/'checks_r05.json').write_text(json.dumps(summary,indent=2))
if a.views:
 for id,o in parts.items():
  o.hide_render=False
  render_views(o,out/'views'/id,480)
  o.hide_render=True
if a.beauty:exec((src/'display.py').read_text())
