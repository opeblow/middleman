import bpy,bmesh,sys,math,os,random
from mathutils import Vector,Euler
TAU=math.tau
def mat(name,col,metal=0,rough=.3,coat=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough; b.inputs['Coat Weight'].default_value=coat
    return m
def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles
    c.samples=24; c.use_denoising=True; c.use_adaptive_sampling=True; c.max_bounces=6
    s.render.resolution_x=s.render.resolution_y=720; s.render.film_transparent=True
    s.render.use_persistent_data=True; s.view_settings.view_transform='Standard'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links
    tc=n.new('ShaderNodeTexCoord'); sx=n.new('ShaderNodeSeparateXYZ'); r=n.new('ShaderNodeValToRGB'); mr=n.new('ShaderNodeMapRange')
    l.new(tc.outputs['Generated'],sx.inputs[0]); l.new(sx.outputs['Z'],mr.inputs['Value']); mr.inputs['From Min'].default_value=-1
    l.new(mr.outputs[0],r.inputs[0]); e=r.color_ramp.elements
    e[0].position=0; e[0].color=(.55,.57,.6,1); e[1].position=1; e[1].color=(.85,.87,.9,1)
    for p,v in ((.42,.9),(.52,.16),(.62,.75)):
        q=e.new(p); q.color=(v,v,v*1.03,1)
    l.new(r.outputs[0],n['Background'].inputs[0]); n['Background'].inputs[1].default_value=.75
    def area(loc,energy,size):
        d=bpy.data.lights.new('a','AREA'); d.energy=energy; d.size=size; o=bpy.data.objects.new('a',d); s.collection.objects.link(o)
        o.location=loc; o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    area((-4,-4,6),330,3); area((5,-1,3),110,2); area((1,4,4),120,2)
    cam=bpy.data.cameras.new('c'); cam.lens=85; o=bpy.data.objects.new('c',cam); s.collection.objects.link(o)
    o.location=(0,-13,4.6); o.rotation_euler=(Vector((0,0,.1))-o.location).to_track_quat('-Z','Y').to_euler(); s.camera=o
    bpy.ops.mesh.primitive_plane_add(size=40,location=(0,0,-1.9)); bpy.data.objects.remove(bpy.context.object)
def add(o,m,bev=0,smooth=True):
    o.data.materials.clear(); o.data.materials.append(m)
    if bev:
        md=o.modifiers.new('b','BEVEL'); md.width=bev; md.segments=5
    if smooth and o.type=='MESH': bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.shade_auto_smooth()
    return o
def box(sx,sy,sz,m,bev=.06,loc=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.scale=(sx,sy,sz); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); return add(o,m,bev)
def prism(pts,th,m,bev=.02):
    me=bpy.data.meshes.new('p'); bm=bmesh.new(); vs=[bm.verts.new((x,0,z)) for x,z in pts]; f=bm.faces.new(vs)
    r=bmesh.ops.extrude_face_region(bm,geom=[f]); bmesh.ops.translate(bm,verts=[v for v in r['geom'] if isinstance(v,bmesh.types.BMVert)],vec=(0,th,0))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new('p',me); bpy.context.collection.objects.link(o); return add(o,m,bev)
def empty(children,loc=(0,0,0)):
    e=bpy.data.objects.new('e',None); bpy.context.collection.objects.link(e)
    for c in children: c.parent=e
    e.location=loc; return e
def coin(r,m,m2):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=r,depth=r*.22,rotation=(math.pi/2,0,0)); a=add(bpy.context.object,m,.05)
    bpy.ops.mesh.primitive_torus_add(major_radius=r*.78,minor_radius=r*.035,major_segments=96,location=(0,-r*.11,0),rotation=(math.pi/2,0,0)); t=add(bpy.context.object,m)
    cu=bpy.data.curves.new('t','FONT'); cu.body='M'; cu.size=r*1.05; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=r*.04; cu.bevel_depth=r*.012
    f='/usr/share/fonts'
    for root,_,fs in os.walk(f):
        for x in fs:
            if x in('InterDisplay-Black.ttf','InterDisplay-Black.otf','Inter-Black.ttf','Poppins-Bold.ttf') and cu.font.name=='Bfont': cu.font=bpy.data.fonts.load(os.path.join(root,x))
    o=bpy.data.objects.new('t',cu); bpy.context.collection.objects.link(o); o.location=(0,-r*.13,0); o.rotation_euler=(math.pi/2,0,0); o.data.materials.append(m2)
    return empty([a,t,o])
def build(name):
    setup()
    silver=mat('s',(.72,.74,.78),1,.24); chrome=mat('c',(.8,.81,.84),1,.07); gold=mat('g',(.83,.6,.22),1,.22); gold2=mat('g2',(.95,.74,.34),1,.14)
    white=mat('w',(.82,.84,.87),0,.28,.5); dark=mat('d',(.012,.013,.016),0,.25,.6)
    def sphere(r,m,loc):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r,segments=64,ring_count=32,location=loc); return add(bpy.context.object,m)
    def pose(o,loc,rot):
        o.location=loc; o.rotation_euler=rot
    if name=='hero':
        W,H=1.65,1.05
        back=box(W*2,.16,H*2,white,.07,(0,.08,0))
        parts=[back,prism([(-W+.04,H-.04),(-W+.04,-H+.04),(0,0)],-.05,silver),prism([(W-.04,H-.04),(0,0),(W-.04,-H+.04)],-.05,silver),
               prism([(-W+.04,-H+.04),(W-.04,-H+.04),(0,.12)],-.08,white),prism([(-W+.04,H-.02),(0,-.14),(W-.04,H-.02)],-.11,silver)]
        env=empty(parts); seal=coin(.42,gold,gold2); seal.parent=env; seal.location=(0,-.18,-.1)
        a=box(.95,.14,.62,dark,.07); b=box(.95,.14,.62,chrome,.07); ball=sphere(.34,chrome,(0,0,0))
        def f(p):
            w=p*TAU
            pose(env,(0,0,-.15+.12*math.sin(w)),(-.12,.06*math.sin(w),-.28+.08*math.sin(w+1)))
            pose(a,(-1.45,-.3,1.35+.18*math.sin(w+2)),(.2,-.35+.12*math.sin(w),.4))
            pose(b,(1.25,.1,1.55+.18*math.sin(w+4)),(-.2,.3+.12*math.cos(w),-.5))
            ball.location=(1.75,-.7,-1.05+.2*math.sin(w+3))
    elif name=='speak':
        body=box(1.15,1.15,2.0,silver,.56); body.modifiers['b'].segments=16
        bands=[box(1.19,1.19,.07,dark,.03,(0,0,z)) for z in (-.05,)]
        for bd in bands:
            bd.modifiers['b'].width=.03
        mic=empty([body]); rings=[]
        for i in range(3):
            bpy.ops.mesh.primitive_torus_add(major_radius=1,minor_radius=.035,major_segments=128); rings.append(add(bpy.context.object,gold if i==1 else chrome))
        bpy.data.objects.remove(bands[0])
        def f(p):
            w=p*TAU; pose(mic,(0,0,.15*math.sin(w)),(0,.22,w*0+.3))
            for i,r in enumerate(rings):
                k=(p+i/3)%1; s=.95+1.15*k; r.scale=(s,s,s*(1-k*.75)+.02); r.location=(0,0,-.35+.15*math.sin(w)); r.rotation_euler=(.12,.1,0)
    elif name=='verdict':
        rs=[]
        for m in (silver,gold):
            bpy.ops.mesh.primitive_torus_add(major_radius=1.15,minor_radius=.3,major_segments=128,minor_segments=48); rs.append(add(bpy.context.object,m))
        ball=sphere(.28,chrome,(0,0,0))
        def f(p):
            w=p*TAU
            pose(rs[0],(-.6,0,.08*math.sin(w)),(math.pi/2-.25,0,.45+.18*math.sin(w)))
            pose(rs[1],(.6,0,.08*math.sin(w)),(.3,.15*math.sin(w),.1*math.cos(w)))
            ball.location=(1.6,-.6,1.45+.15*math.sin(w+2))
    else:
        random.seed(3); cubes=[]
        for x in range(3):
            for y in range(3):
                for z in range(3):
                    m=[white,white,silver,chrome][random.randrange(4)]
                    if (x,y,z)==(0,0,2): m=gold
                    c=box(.62,.62,.62,m,.07); base=Vector((x-1,y-1,z-1))*.66
                    d=base.normalized() if base.length else Vector((0,0,1))
                    cubes.append((c,base,d*random.uniform(.3,1.25),Vector([random.uniform(-1.4,1.4) for _ in range(3)])))
        def f(p):
            k=(1-math.cos(p*TAU))/2; k=k*k*(3-2*k); rz=.65
            R=Euler((0,0,rz)).to_matrix()
            for c,base,d,r in cubes:
                c.location=R@(base+d*k); c.rotation_euler=(r.x*k,r.y*k,rz+r.z*k)
    return f
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:]; name=a[0]; N=int(a[1]); frames=[int(x) for x in a[2:]] or range(N)
    f=build(name); os.makedirs(name,exist_ok=True)
    for i in frames:
        out=f'{name}/{i:03d}.png'
        if os.path.exists(out): continue
        f(i/N); bpy.context.scene.render.filepath=os.path.abspath(out); bpy.ops.render.render(write_still=True)
