# Called by build.py
from mathutils import Euler
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.view_settings.exposure=-.42;scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.cycles.max_bounces=4
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.world.use_nodes=True
world=scene.world.node_tree.nodes.get('Background')
world.inputs[0].default_value=(.84,.89,1,1);world.inputs[1].default_value=.56
def mat(label,c,metal=0,rough=.42):
    v=bpy.data.materials.new(label);v.use_nodes=True
    p=v.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*c,1)
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    v.diffuse_color=(*c,1);return v
cream=mat('Ivory',(.88,.73,.51));jade=mat('Celadon',(.29,.55,.48))
wood=mat('Amber',(.52,.22,.068));ink=mat('Pine',(.038,.112,.112));steel=mat('Metal',(.34,.4,.44),.8,.28)
paper=mat('Stone',(.51,.59,.60))
soft=[mat('Peach',(.83,.42,.22)),mat('Cloud',(.70,.76,.67)),mat('Gold',(.91,.62,.18))]
for o in parts.values():o.hide_set(True)
groups={}
def put(ob,label,xyz,material,group,rot=0,invert=False,axis=False):
    o=bpy.data.objects.new(label,ob.data);scene.collection.objects.link(o)
    o.location=xyz;o.rotation_euler=(pi if invert else 0,pi/2 if axis else 0,radians(rot))
    if not o.data.materials:o.data.materials.append(material)
    o.material_slots[0].link='OBJECT';o.material_slots[0].material=material
    groups.setdefault(group,[]).append(o);return o
def temp(p,name):
    obj=to_obj(p,name);obj.hide_render=True;obj.hide_set(True);return obj
# Purchased parts are envelope models. Threads and nuts simplified.
wheel=temp(C(11,0,7)-C(4,-1,8),'608ZZ')
pin=temp(C(4,0,30),'8x30')
def part(i,z,t,g,col,inv=False,rad=0):return put(parts[i],i,(*xy(rad,t),z),col,g,t,inv)
for t in feet:part('foot',0,t,'stand',ink if t!=270 else wood)
model=temp(Rbox(-65,-75,0,65,75,180,26),'Envelope')
gold=mat('Honey',(.93,.45,.08))
for j in range(3):
    z=j*a.pitch
    k=str(j+1);f='fixed'+k;g='rotor'+k
    part('fixed',13+z,0,f,ink)
    for t in tri:
        for ob,x,col in [(pin,48,steel),(wheel,59.5,gold),(parts['shim'],57.7,cream),(parts['shim'],66.5,cream)]:
            put(ob,ob.name,(*xy(x,t),34+z),col,'opt'+k,t,axis=True)
    bottom=43.8+z
    part('hub',bottom,0,g,wood)
    part('core',bottom+26.2,0,'lock'+k,gold)
    for t in six:
        part('tile',bottom+10,t,'seats'+k,jade if j==2 else cream,False,P)
        if j<2:put(model,'150 × 130 × 180',(*xy(P,t),bottom+36),soft[(t//60+j)%3],'load'+k,t)
    part('lid',z+111,0,'lid'+k,wood,True)
    if j<2:part('mast',z+85,0,'mast'+k,ink)
bpy.ops.mesh.primitive_plane_add(size=10000,location=(0,0,-.05))
floor=bpy.context.object;floor.data.materials.append(paper)
for pos,energy,size in [((-510,-520,1000),11500000,750),((420,180,810),8400000,580),((280,-600,480),4000000,500)]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    l=bpy.context.object;l.data.energy=energy;l.data.shape='DISK';l.data.size=size
    l.rotation_euler=(Vector((0,0,150))-Vector(pos)).to_track_quat('-Z','Y').to_euler()
cam_data=bpy.data.cameras.new('Display');cam_data.type='ORTHO';cam_data.clip_end=10000
cam=bpy.data.objects.new('Display',cam_data);scene.collection.objects.link(cam);scene.camera=cam
def render(label,target,view,span,width,height,show):
    for k,objs in groups.items():
        for o in objs:o.hide_render=k not in show;o.hide_set(k not in show)
    v=Vector(view).normalized();cam_data.ortho_scale=span
    cam.location=Vector(target)+v*1600;cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x=width;scene.render.resolution_y=height;scene.render.resolution_percentage=100
    scene.render.filepath=str(out/(label+'.png'))
    bpy.ops.render.render(write_still=True)
def level(i):
    return {n+str(i) for n in ['rotor','seats','lock','guide','fixed','outer']}
base=level(1)|level(2)|{'stand','mast1','lid2'}
expanded=base-{'lid2'}|level(3)|{'mast2','lid3'}
render('hex_r05',(0,0,154),(.25,-1,.73),754,1400,1280,base)
render('third_r05',(0,0,270),(.25,-1,.61),920,1170,1350,expanded)
render('occupied_r05',(0,0,228),(.25,-1,.52),803,1200,1200,base|{'load1','load2'})
render('top_r05',(0,0,170),(0,0,1),675,1040,1040,base)
render('front_r05',(0,0,158),(0,-1,0),730,1100,620,base)
render('side_r05',(0,0,158),(1,0,0),730,1100,620,base)

for label,grp in [('lid',{'lid2'}),('open',set()),('column',{'mast2'})]:
    render(label+'_r05',(0,0,327),(.25,-1,1.0),262,880,730,(base-{'lid2'})|grp)
for label,grp in [('slide',{'fixed1'}),('roll',{'fixed1','opt1'})]:
    render(label+'_r05',(0,0,48),(1,-1.5,1.25),294,1060,870,grp)
render('feet_r05',(0,0,16),(.12,-1,1.24),575,1050,925,{'stand','fixed1'})
foot1=groups['stand'][4]
for label,shift,basez in [('insert',16,22),('slideout',16,2.1),('set',0,0)]:
    foot1.location.y=shift
    groups['fixed1'][0].location.z=13+basez
    render(label+'_r05',(0,-84,22),(.74,-1,1.35),160,920,780,{'stand','fixed1'})
foot1.location.y=0
groups['fixed1'][0].location.z=13
for label,idx,zpos in [('thread',1,55),('mated',1,0)]:
    obj=groups['mast1'][0];obj.location.z+=zpos
    render(label+'_r05',(0,0,115),(.32,-1,.49),299,910,1010,{'fixed1','mast1'})
    obj.location.z-=zpos
for i, (id, z0, tint) in enumerate([('male36',0,ink),('nut36_1',0,gold),('male80',0,ink),('nut80_1',0,gold)]):
    put(parts[id],id,[(-66,41,0),(-66,-27,0),(18,53,0),(18,-48,0)][i],tint,'sample')
render('test_r05',(-8,0,0),(.28,-1,1.4),247,950,835,{'sample'})
render('tray_r05',(0,0,66),(.15,-1,1.48),296,940,820,{'rotor1'})
focus=groups['seats1'][4];focus.location.z+=48
render('seat_r05',(-15,-25,75),(-.45,-1,1.6),477,1170,900,{'rotor1','seats1'})
focus.location.z-=48
render('lock_r05',(0,0,71),(.15,-1,1.48),348,940,820,{'rotor1','seats1','lock1'})

groups['lock1'][0].location.z+=58
render('ring_r05',(0,0,84),(.25,-1,.74),352,980,820,{'rotor1','seats1','lock1'})
groups['lock1'][0].location.z-=58
steps=[('rotor1',53),('seats1',100),('lock1',161),('mast1',239)]
for g,z in steps:
    for obj in groups[g]:obj.location.z+=z
render('exploded_r05',(0,0,218),(.25,-1,.57),756,1250,1330,level(1)|{'stand','mast1'})
for g,z in steps:
    for obj in groups[g]:obj.location.z-=z
for i in '123':
    root=bpy.data.objects.new('Rotor '+i,None);scene.collection.objects.link(root)
    for stem in ['rotor','seats','lock']:
        for o in groups[stem+i]:o.parent=root
for k,objs in groups.items():
    for o in objs:o.hide_render=k not in base;o.hide_set(k not in base)
cam_data.ortho_scale=754;v=Vector((.25,-1,.73)).normalized();cam.location=Vector((0,0,154))+v*1600;cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=1400;scene.render.resolution_y=1280;scene.render.filepath='//hex_r05.png'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'hex_r05.blend'),compress=True)
