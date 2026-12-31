import bpy,math,random,sys,os
from mathutils import Vector
sin,cos,pi=math.sin,math.cos,math.pi
FPS=24
SHOTS=[('run',2.3),('line',2.4),('mine',2.8),('grow',3.2),('shake',2.3),('burst',3.2)]
def ease(x): x=max(0,min(1,x)); return x*x*(3-2*x)
def pop(x):
    x=max(0,min(1,x)); return 1+2.7*(x-1)**3+1.7*(x-1)**2
MC={}
KIDS=[]
def mat(c,em=0,rough=.45,name=None):
    k=(c,em,rough)
    if k in MC: return MC[k]
    m=bpy.data.materials.new('m'); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough
    if em: b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=em
    MC[k]=m; return m
def H(h):
    f=lambda v:(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4)
    return tuple(f(int(h[i:i+2],16)/255) for i in(0,2,4))
def fin(o,m,par,smooth=False):
    if m: o.data.materials.append(m)
    if par: o.parent=par
    if smooth:
        for p in o.data.polygons:p.use_smooth=True
    return o
def box(s,loc,m,par=None,bev=.06):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object
    for v in o.data.vertices: v.co=Vector((v.co.x*s[0],v.co.y*s[1],v.co.z*s[2]))
    if bev:
        b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3
    return fin(o,m,par)
def ball(r,loc,m,par=None,sc=(1,1,1),seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,segments=seg,ring_count=seg//2,location=loc); o=bpy.context.object; o.scale=sc
    return fin(o,m,par,True)
def cone(r,h,loc,m,par=None,v=6,r2=0,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r2,depth=h,location=loc,rotation=rot); return fin(bpy.context.object,m,par)
def ico(r,loc,m,par=None,seed=0,j=.18):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r,subdivisions=2,location=loc); o=bpy.context.object; R=random.Random(seed)
    for v in o.data.vertices: v.co*=1+R.uniform(-j,j)
    return fin(o,m,par)
def empty(loc=(0,0,0),par=None):
    o=bpy.data.objects.new('e',None); bpy.context.collection.objects.link(o); o.location=loc; o.parent=par; return o
def eggmat(base,spot,em=0,veins=False,scale=2.6):
    m=bpy.data.materials.new('egg'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']
    tc=n.new('ShaderNodeTexCoord'); v=n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=scale
    if veins: v.feature='DISTANCE_TO_EDGE'
    r=n.new('ShaderNodeValToRGB'); r.color_ramp.interpolation='CONSTANT' if not veins else 'LINEAR'
    e=r.color_ramp.elements; e[0].color=(*spot,1); e[1].color=(*base,1); e[1].position=.09 if veins else .33
    l.new(tc.outputs['Object'],v.inputs['Vector']); l.new(v.outputs['Distance'],r.inputs['Fac']); l.new(r.outputs['Color'],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.3
    if em: l.new(r.outputs['Color'],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=em
    return m
def egg(m,loc=(0,0,0),par=None,s=1):
    """height ~2.6*s, base at origin"""
    p=empty(loc,par); o=ball(1,(0,0,0),m,p,seg=48)
    for v in o.data.vertices:
        z=v.co.z; k=1-.2*z if z>0 else 1; v.co=Vector((v.co.x*k,v.co.y*k,(z*1.45 if z>0 else z*1.15)+1.15))
    p.scale=(s,)*3; p['m']=0; return p,o
BLACK=H('1a1426'); WHITE=H('ffffff'); SKIN=H('ffc99a')
def kid(shirt,pants,hair,loc=(0,0,0),mouth='smile',skin=SKIN,cap=None):
    k={}; r=k['root']=empty(loc); body=k['body']=empty((0,0,1.0),r)
    box((1,.55,1.05),(0,0,.55),mat(shirt),body)
    hd=k['head']=empty((0,0,1.1),body); box((.95,.85,.85),(0,0,.45),mat(skin),hd,.16)
    for x in(-.22,.22):
        ball(.105,(x,-.43,.5),mat(BLACK,rough=.15),hd,(1,.4,1.5)); ball(.035,(x+.03,-.475,.57),mat(WHITE,1),hd)
        ball(.09,(x*1.55,-.425,.3),mat(H('ff9a8a')),hd,(1.2,.15,.6))
    if mouth=='smile':
        bpy.ops.mesh.primitive_torus_add(major_radius=.1,minor_radius=.02,location=(0,-.43,.29),rotation=(pi/2,0,0)); o=bpy.context.object
        import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y>.0],context='VERTS'); bm.to_mesh(o.data); bm.free(); fin(o,mat(BLACK),hd)
    else: ball(.11,(0,-.425,.24),mat(H('7a1f35')),hd,(1.15 if mouth=='laugh' else .8,.2,.8 if mouth=='laugh' else 1.2))
    R=random.Random(sum(hair)*99)
    if cap:
        box((1.02,.95,.28),(0,.02,.92),mat(cap),hd,.12); box((.8,.45,.07),(0,-.6,.82),mat(cap),hd,.03)
    else:
        for i in range(26):
            a=R.uniform(0,2*pi); rr=R.uniform(0,.45); y=.08+rr*sin(a)*.9
            ball(.2,(rr*cos(a)*1.05,y,.9+R.uniform(-.03,.1)),mat(hair,rough=.7),hd,seg=16)
        for z in(.7,.45):
            for x in(-.48,.48): ball(.17,(x,.15,z),mat(hair,rough=.7),hd,seg=16)
    for s,n in((-1,'L'),(1,'R')):
        a=k['arm'+n]=empty((s*.7,0,1.0),body); box((.38,.45,.5),(0,0,-.2),mat(shirt),a); box((.36,.42,.5),(0,0,-.68),mat(skin),a)
        g=k['leg'+n]=empty((s*.26,0,1.02),r); box((.46,.5,.98),(0,0,-.5),mat(pants),g)
    KIDS.append(k); return k
def pick(par):
    p=empty((0,-.1,-.85),par); p.rotation_euler=(2.62,0,0)
    box((.13,.13,1.9),(0,0,.55),mat(H('9a5a2c')),p,.03); box((.24,.24,.3),(0,0,1.45),mat(H('ffc82e')),p,.03)
    for s in(-1,1): cone(.17,.95,(0,s*.5,1.38),mat(H('4fd6ff'),.4),p,4,.02,(-s*(pi/2+.35),0,0))
    return p
def world(night=False):
    w=bpy.data.worlds.new('w'); w.use_nodes=True; bpy.context.scene.world=w; nt=w.node_tree; n=nt.nodes; bg=n['Background']
    tc=n.new('ShaderNodeTexCoord'); s=n.new('ShaderNodeSeparateXYZ'); r=n.new('ShaderNodeValToRGB'); e=r.color_ramp.elements
    c=('3b2a86','0b0a38') if night else ('9fe0ff','1c74f0')
    e[0].color=(*H(c[0]),1); e[1].color=(*H(c[1]),1); e[1].position=.55
    nt.links.new(tc.outputs['Generated'],s.inputs[0]); nt.links.new(s.outputs['Z'],r.inputs[0]); nt.links.new(r.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=.85 if night else .8
    bpy.ops.object.light_add(type='SUN',rotation=(.75,.25,-.5)); L=bpy.context.object.data; L.energy=1.1 if night else 3.2; L.angle=.08; L.color=(.65,.7,1) if night else (1,.94,.84)
    g=H('2f7a4a') if night else H('7fe05a')
    box((80,80,1),(0,20,-.5),mat(g,rough=.9),bev=0); box((5,60,.06),(0,10,0),mat(H('f3d3a4') if not night else H('6d6390'),rough=.9),bev=.02)
    R=random.Random(4); cr=[H('b04dff'),H('ff5fc8'),H('48c8ff')]
    for i in range(26):
        s=R.choice((-1,1)); x=s*R.uniform(5,13); y=R.uniform(4,24); h=R.uniform(1.2,4.5)
        if i%2: 
            m=mat(cr[i%3],1.6 if night else .25,.2)
            cone(h*.22,h,(x,y,h/2),m,v=6,r2=h*.13); cone(h*.13,h*.3,(x,y,h*1.15),m,v=6)
        else:
            box((.5,.5,1.2),(x,y,.6),mat(H('9a5a2c')))
            for j in range(3): cone(1.5-j*.35,1.3,(x,y,1.7+j*.8),mat(H('3fb757') if not night else H('1f6b4a'),rough=.8),v=8,r2=.2)
    for s in(-1,1):
        for y in range(-2,16,2):
            box((.25,.25,1.1),(s*4,y,.55),mat(H('c98546'))); box((.14,2,.18),(s*4,y+1,.8),mat(H('e0a25e')),bev=.02); box((.14,2,.18),(s*4,y+1,.4),mat(H('e0a25e')),bev=.02)
    for i in range(7):
        x=-14+i*5; z=9+R.uniform(0,6)
        if not night:
            for j in range(4): ball(R.uniform(1,1.7),(x+j*1.3,32,z+R.uniform(-.3,.4)),mat(WHITE,.35),seg=16)
    if night:
        for i in range(70): ball(R.uniform(.04,.1),(R.uniform(-22,22),34,R.uniform(4,26)),mat(WHITE,6),seg=8)
def pedestal(loc,r=1.5):
    p=empty(loc)
    cone(r,.35,(0,0,.17),mat(H('a8434e')),p,12,r*.92); cone(r*.85,.25,(0,0,.45),mat(H('d9606a')),p,12,r*.8); return p
def camera(lens=32):
    c=bpy.data.cameras.new('c'); c.lens=lens; c.sensor_fit='VERTICAL'; c.sensor_height=36; o=bpy.data.objects.new('cam',c); bpy.context.collection.objects.link(o); bpy.context.scene.camera=o; return o
def look(c,p,t):
    c.location=p; c.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
HERO=dict(shirt=H('ff9416'),pants=H('2f6fe0'),hair=H('7a4322'))
RIV=[dict(shirt=H('e8354a'),pants=H('2b2b45'),hair=H('2a1a14'),cap=H('e8354a')),dict(shirt=H('8b46e8'),pants=H('333a55'),hair=H('ffd34d')),dict(shirt=H('18b08a'),pants=H('5a3a2a'),hair=H('d8442a'))]
M_W=lambda:eggmat(H('fff6e6'),H('5fd043')); M_G=lambda:eggmat(H('ffb91f'),H('fff3a0'),.1); M_M=lambda:eggmat(H('2a0f14'),H('ff5a14'),1.5,True); M_C=lambda:eggmat(H('190c3c'),H('ff3fd0'),2.2,True)
def shards(n,r,cols,em,seed=1,s=.18):
    R=random.Random(seed); out=[]
    for i in range(n):
        o=ico(R.uniform(.5,1)*s,(0,0,-50),mat(cols[i%len(cols)],em),seed=i); o['a']=R.uniform(0,2*pi); o['u']=R.uniform(.35,1.4); o['v']=R.uniform(.6,1)*r; out.append(o)
    return out
def fly(sh,t,org,g=9):
    for o in sh:
        if t<0: o.location=(0,0,-50); continue
        a,u,v=o['a'],o['u'],o['v']; z=org[2]+v*sin(u)*t-g*t*t/2
        o.location=(org[0]+v*cos(u)*cos(a)*t,org[1]+v*cos(u)*sin(a)*t,max(.08,z)); o.rotation_euler=(t*6*u,t*5,a)
def runpose(k,t,f=3.2,amp=.9,arms=True):
    s=sin(2*pi*f*t/2)
    k['legL'].rotation_euler.x=s*amp; k['legR'].rotation_euler.x=-s*amp
    if arms: k['armL'].rotation_euler.x=-s*amp; k['armR'].rotation_euler.x=s*amp
    k['root'].location.z=abs(sin(2*pi*f*t/2))*.14
def rings(c,z,par=None):
    o=[]
    for i,(r,col) in enumerate(((1.55,'ff7be8'),(1.85,'5fe0ff'))):
        bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=.045,major_segments=64,location=(c[0],c[1],z)); q=fin(bpy.context.object,mat(H(col),4),par,True); q.rotation_euler=(.35-.7*i,.2,0); o.append(q)
    return o
def build(name):
    bpy.ops.wm.read_factory_settings(use_empty=True); MC.clear(); KIDS.clear()
    if name=='run':
        world(); c=camera(26); k=kid(**HERO,mouth='o'); eg,_=egg(M_W(),(0,-.75,.55),k['body'],.24)
        for a in('armL','armR'): k[a].rotation_euler=(1.25,0,0)
        k['armL'].rotation_euler.z=.42; k['armR'].rotation_euler.z=-.42
        big=[]
        for i,r in enumerate(RIV):
            q=kid(**r,mouth='laugh',loc=((i-1)*2.1,9+(i%2),0)); e,_=egg([M_G,M_M,M_G][i](),((i-1)*2.6,12,0),None,1.7+.3*(i%2)); big.append((q,e))
        def f(t):
            runpose(k,t,arms=False); k['armL'].rotation_euler.x=k['armR'].rotation_euler.x=1.25; k['root'].location.y=6.5-t*3.3; k['body'].rotation_euler.x=.12; k['head'].rotation_euler.z=.12*sin(t*9); k['head'].rotation_euler.x=-.1
            for i,(q,e) in enumerate(big):
                q['root'].location.z=abs(sin(t*9+i))*.25; q['armL'].rotation_euler.x=q['armR'].rotation_euler.x=2.7+.3*sin(t*14+i); e.rotation_euler.y=.06*sin(t*8+i)
            look(c,(.15*sin(t*7),-4.2,1.6),(0,3,1.9))
        return f
    if name=='line':
        world(); c=camera(27); es=[]
        for i,(x,s,m) in enumerate(((-2.4,1.25,M_G),(0,1.5,M_M),(2.4,1.2,M_G))):
            pedestal((x,6,0)); e,_=egg(m(),(x,6,.5),None,s); es.append(e); q=kid(**RIV[i],mouth='laugh',loc=(x*.92+.0,3.8,0)); es[-1]=(e,q)
        k=kid(**HERO,mouth='o',loc=(-1.0,.6,0)); pedestal((.75,0,0),.6); eg,_=egg(M_W(),(.75,0,.5),None,.22); k['root'].rotation_euler.z=.5
        def f(t):
            for i,(e,q) in enumerate(es):
                q['body'].rotation_euler.x=.12*sin(t*16+i); q['head'].rotation_euler.x=-.2+.12*sin(t*16+i); q['armR'].rotation_euler.x=1.35; q['root'].location.z=.06*abs(sin(t*16+i))
            k['head'].rotation_euler=(.3*ease(t*2),0,-.2); k['body'].rotation_euler.x=.12*ease(t*2); eg.rotation_euler.y=.15*sin(t*7)
            u=ease(t/2.2); look(c,(.7-.5*u,-7.0+1.5*u,2.3-.2*u),(.05,2,1.9-.25*u))
        return f
    if name=='mine':
        world(True); c=camera(28); k=kid(**HERO,loc=(-1.25,.1,0),mouth='o'); k['root'].rotation_euler.z=1.15; pick(k['armL'])
        rk=empty((.95,-.55,0)); ico(.85,(0,0,.6),mat(H('6b7fb8')),rk,3)
        for x,y,h in((-.3,-.25,.8),(.2,-.1,1.1),(.45,.2,.7)): cone(.2,h,(x,y,1.25),mat(H('4fd6ff'),3),rk,6,.04,(y,x*.8,0))
        sh=[shards(16,5,[H('4fd6ff'),H('b04dff'),H('8a9acb')],2,i,.16) for i in range(4)]
        bpy.ops.object.light_add(type='POINT',location=(1.2,-2,2)); P=bpy.context.object.data; P.energy=160; P.color=(.4,.8,1)
        per=.62
        def f(t):
            x=(t/per)%1; a=(.95+1.75*ease(x/.65) if x<.65 else 2.7-1.75*((x-.65)/.35)**2)
            k['armR'].rotation_euler.x=a; k['armL'].rotation_euler.x=a*.85; k['body'].rotation_euler.x=.35-.13*a; hit=x*per
            for i in range(4): fly(sh[i],t-per*(i+1),(.9,-.8,1.1))
            rk.scale=(1+.12*math.exp(-hit*14)*(t>per),)*2+(1-.14*math.exp(-hit*14)*(t>per),)
            j=.07*math.exp(-hit*10)*(t>per); u=t/2.8; look(c,(.2+j*sin(t*90),-7.4+.9*u,1.9+j*cos(t*80)),(-.1,0,1.95))
        return f
    if name=='grow':
        world(); c=camera(26); pedestal((0,2,0),1.7); ms=[M_W(),M_G(),M_M(),M_C()]; eg,o=egg(ms[0],(0,2,.5)); k=kid(**HERO,loc=(-1.55,1.5,0),mouth='laugh'); k['root'].rotation_euler.z=-.5+.3
        rs=[ico(.22,(0,0,-50),mat(H(['8a9acb','4fd6ff','ff8a2a','b04dff'][i%4]),.6),seed=i) for i in range(12)]; rg=rings((0,2),2.6)
        ct=[.8,1.6,2.4]; sh=[shards(18,7,[WHITE,H('ffd34d'),H('ff7be8')],3,i+5,.13) for i in range(3)]
        def f(t):
            st=sum(t>=q for q in ct); o.data.materials[0]=ms[st]; b=[.45,.8,1.15,1.55]; s=b[st]
            if st: s=b[st-1]+(b[st]-b[st-1])*pop((t-ct[st-1])/.35)
            s*=1+.03*sin(t*22); eg.scale=(s*(1+.03*sin(t*22)),s,s); eg.rotation_euler.z=t*.8
            for i,r in enumerate(rs):
                q=(t-i*.24)/.4
                r.location=(-1.2+1.2*q,1.2+.4*q,1.5+2.2*q*(1-q)*2) if 0<=q<=1 else (0,0,-50); r.rotation_euler=(t*9,t*7,0)
            for i in range(3): fly(sh[i],t-ct[i],(0,1,1.8))
            for i,r in enumerate(rg): r.scale=(1.35*pop((t-2.4)/.4) if t>2.4 else .001,)*3; r.rotation_euler.z=t*3
            k['armR'].rotation_euler.x=1.9+.6*sin(t*26); k['armL'].rotation_euler.x=1.9-.6*sin(t*26); k['root'].location.z=.18*abs(sin(t*10))
            u=ease(t/3); look(c,(.2,-4.2-2.6*u,1.6+.2*u),(-.3,2,1.7+1.0*u))
        return f
    if name=='shake':
        world(); c=camera(24); pedestal((0,5,0),2.8); eg,o=egg(M_C(),(0,5,.5),None,3.0); rg=rings((0,5),4.6)
        for r in rg: r.scale=(2.3,)*3
        ks=[kid(**r,mouth='o',loc=((i-1)*1.6,.6-(i==1)*.3,0)) for i,r in enumerate(RIV)]
        for q in ks:q['root'].rotation_euler.z=pi
        def f(t):
            a=.03+.13*ease(t/2.1); eg.rotation_euler=(a*sin(t*31)*.6,a*sin(t*37),0); eg.location.z=.5+.15*abs(sin(t*15))*ease(t)
            for i,r in enumerate(rg): r.rotation_euler.z=t*(4+3*t)
            for i,q in enumerate(ks):
                q['head'].rotation_euler.x=-.4; b=ease((t-1.0)*2); q['root'].location.y=.6-(i==1)*.3-.8*b; q['armL'].rotation_euler.x=q['armR'].rotation_euler.x=2.2*b+.25*sin(t*20+i)
            j=.04*ease(t/2); look(c,(j*sin(t*70),-7.0,.9+j*cos(t*63)),(0,4,3.3))
        return f
    if name=='burst':
        world(); c=camera(24); pedestal((0,4,0),2.4); P1=H('8a3df0')
        mo=empty((0,4,.5)); ball(1.7,(0,0,1.9),mat(P1,.12),mo,(1,.95,1),48)
        ball(.85,(0,-1.2,2.15),mat(WHITE,.2,.1),mo,(1,.6,1),48); ball(.5,(0,-1.62,2.15),mat(H('ff3fd0'),.6,.1),mo,(1,.35,1)); ball(.27,(0,-1.77,2.15),mat(BLACK,rough=.05),mo,(1,.35,1)); ball(.11,(.17,-1.87,2.35),mat(WHITE,4),mo,(1,.4,1))
        bpy.ops.mesh.primitive_torus_add(major_radius=.4,minor_radius=.07,location=(0,-1.5,1.1),rotation=(pi/2-.35,0,0)); o=bpy.context.object
        import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y>-.05],context='VERTS'); bm.to_mesh(o.data); bm.free(); fin(o,mat(BLACK),mo)
        for s in(-1,1): cone(.35,1.1,(s*.95,0,3.6),mat(H('ffd34d'),.5),mo,8,.03,(0,s*.45,0))
        ten=[ball(.42,(1.45*cos(a),1.35*sin(a),.35),mat(H('6a28c8')),mo,(1,1,.9),24) for a in [i*pi/4 for i in range(8)]]
        arms=[ball(.38,(s*1.75,-.3,1.7),mat(H('6a28c8')),mo,(1,1,1.5),24) for s in(-1,1)]
        rg=rings((0,4),2.6); sh=shards(60,12,[H('190c3c'),H('ff3fd0'),H('5fe0ff'),H('ffd34d')],2.2,3,.3)
        k=kid(**HERO,mouth='laugh',loc=(-1.25,-.3,0)); k['root'].rotation_euler.z=.25; bpy.ops.mesh.primitive_uv_sphere_add(radius=1,location=(0,4,2.4)); fl=fin(bpy.context.object,mat(WHITE,12),None,True)
        def f(t):
            fly(sh,t-.04,(0,3.4,2.5),7); s=.3+1.2*pop(t/.55); w=.05*sin(t*11); mo.scale=(s*(1+w),s*(1+w),s*(1-w)); mo.location.z=.5+.5*abs(sin(t*5.5))*(t>.6); mo.rotation_euler.z=.2*sin(t*3)
            fl.scale=(max(.001,2.4*(1-t/.3)),)*3
            for i,r in enumerate(rg): r.rotation_euler.z=t*4; r.scale=(1.9+.1*sin(t*6),)*3; r.location.z=3+.3*sin(t*3)
            for s_,a in zip((-1,1),arms): a.location.z=1.9+.5*sin(t*11)
            k['root'].location.z=.45*abs(sin(t*8)); k['armL'].rotation_euler.x=k['armR'].rotation_euler.x=2.9; k['armL'].rotation_euler.y=.3; k['armR'].rotation_euler.y=-.3
            j=.15*math.exp(-t*4); u=ease(t/3.2); look(c,(j*sin(t*80),-7.6+1.1*u,1.1+j*cos(t*70)),(.0,4,3.1))
        return f
def flip():
    for k in KIDS:
        for a in('armL','armR'): k[a].rotation_euler.x=-abs(k[a].rotation_euler.x)
def setup(res,smp):
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=smp; s.cycles.use_denoising=True; s.cycles.denoiser='OPENIMAGEDENOISE'; s.cycles.max_bounces=3; s.cycles.diffuse_bounces=2; s.cycles.glossy_bounces=2; s.cycles.caustics_reflective=False
    s.render.resolution_x=res; s.render.resolution_y=res*16//9; s.render.resolution_percentage=100; s.view_settings.view_transform='Standard'; s.render.use_persistent_data=True; s.render.image_settings.file_format='PNG'
if __name__=='__main__':
    import time
    a=sys.argv; out,res,smp=a[1],int(a[2]),int(a[3]); mode=a[4]; os.makedirs(out,exist_ok=True)
    for name,d in SHOTS:
        if len(a)>5 and name not in a[5].split(','): continue
        f=build(name); setup(res,smp); n=round(d*FPS)
        fr=[int(n*.25),int(n*.8)] if mode=='test' else range(n)
        for i in fr:
            p=f'{out}/{name}_{i:04d}.png'
            if os.path.exists(p): continue
            q=time.time(); f(i/FPS); flip(); bpy.context.scene.render.filepath=p; bpy.ops.render.render(write_still=True)
            if mode=='test': print('TIME',name,i,round(time.time()-q,1),flush=True)
