import subprocess,sys,math,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
F='../fonts/'; FPS=24; W,HH=1080,1920; OUT=(16,16,42); preview=len(sys.argv)>1 and sys.argv[1]=='p'
SH=[('run',2.3),('line',2.4),('mine',2.8),('grow',3.2),('shake',2.3),('burst',3.2)]
W_='white';Y=(255,214,46);G=(120,240,110);R_=(255,77,94);P=(214,140,255);B=(70,130,250);C=(110,225,255)
T={'run':[(0,9,['I HAD THE','SMALLEST EGG!'],W_)],'line':[(0,9,['EVERYONE','LAUGHED...'],R_)],'mine':[(0,9,['SO I MINED','ALL NIGHT'],C)],
'grow':[(0,.8,['IT ATE EVERY ROCK'],W_),(.8,1.6,['GOLDEN!'],Y),(1.6,2.4,['MAGMA!'],(255,140,40)),(2.4,9,['COSMIC!!!'],P)],'shake':[(0,1.2,['WAIT...'],W_),(1.2,9,["IT'S HATCHING!"],Y)],'burst':[(.25,9,['WHO IS','LAUGHING NOW?'],G)]}
PILL={'line':('LEVEL 1',B),'shake':('LEVEL 50 MAX',R_)}
def lucky(s): return ImageFont.truetype(F+'Lucky.ttf',s)
def fred(s):
    f=ImageFont.truetype(F+'Fredoka.ttf',s); f.set_variation_by_axes([700 if b'eight' in (a['name'] if isinstance(a['name'],bytes) else a['name'].encode()) else 100 for a in f.get_variation_axes()]); return f
def pop(x): x=max(0,min(1,x)); return 1+2.7*(x-1)**3+1.7*(x-1)**2
cache={}
def text(s,size,col,font='l',st=16):
    k=(s,size,col,font)
    if k not in cache:
        f=lucky(size) if font=='l' else fred(size); b=f.getbbox(s,stroke_width=st); im=Image.new('RGBA',(b[2]-b[0]+20,b[3]-b[1]+30),(0,0,0,0)); d=ImageDraw.Draw(im)
        d.text((10-b[0],20-b[1]),s,font=f,fill=OUT,stroke_width=st,stroke_fill=OUT); d.text((10-b[0],8-b[1]),s,font=f,fill=col,stroke_width=st,stroke_fill=OUT); cache[k]=im
    return cache[k]
def pill(s,col,size,tc='white'):
    k=('p',s,col)
    if k not in cache:
        f=lucky(size); w=int(f.getlength(s))+110; h=size+66; im=Image.new('RGBA',(w,h+12),(0,0,0,0)); d=ImageDraw.Draw(im); d.rounded_rectangle((0,12,w-1,h+11),h//2,fill=OUT); d.rounded_rectangle((0,0,w-1,h-1),h//2,fill=col,outline=OUT,width=9)
        d.text((w/2,h/2+4),s,font=f,anchor='mm',fill=tc,**({'stroke_width':6,'stroke_fill':OUT} if tc=='white' else {})); cache[k]=im
    return cache[k]
def put(im,o,x,y,s=1):
    if s<=.02: return
    if abs(s-1)>.004: o=o.resize((max(1,int(o.width*s)),max(1,int(o.height*s))),Image.BICUBIC)
    im.paste(o,(int(x-o.width/2),int(y-o.height/2)),o)
def load(p): return Image.open(p).convert('RGB').resize((W,HH),Image.LANCZOS)
def frames():
    last=None
    for n,d in SH:
        for i in range(round(d*FPS)):
            t=i/FPS
            if preview and i not in(8,round(d*FPS*.7)): continue
            im=load(f'fr/{n}_{i:04d}.png'); last=im.copy()
            for a,b,ls,c in T[n]:
                if a<=t<b:
                    s=pop((t-a)/.22) if (n!='run') else 1
                    for j,l in enumerate(ls):
                        sz=150 if len(l)<9 else 126 if len(l)<13 else 108
                        put(im,text(l,sz,c),W/2,(300 if len(ls)>1 else 350)+j*150,s*(1+.015*math.sin(t*9+j)))
            if n in PILL: put(im,pill(*PILL[n],66),W/2,1490,pop((t-.2)/.25))
            yield im
    bg=Image.blend(last.filter(ImageFilter.GaussianBlur(16)),Image.new('RGB',(W,HH),(20,16,70)),.4)
    for i in range(round(3.8*FPS)):
        t=i/FPS
        if preview and i!=60: continue
        im=bg.copy()
        for q,l,sz,c,y in((0,'MINE A ROCK',150,Y,520),(.12,'AND GROW',96,W_,660),(.24,'A MONSTER',172,G,810)): put(im,text(l,sz,c),W/2,y,pop((t-q)/.25))
        put(im,pill('PLAY FREE ON ROBLOX',Y,64,OUT),W/2,1010,pop((t-.5)/.25))
        put(im,text('Search the name in Roblox',54,W_,'f',8),W/2,1130,pop((t-.65)/.25))
        put(im,pill('CODE: COSMIC',R_,94),W/2,1310,pop((t-1)/.3)*(1+.025*math.sin(t*8)))
        put(im,text('Free reward in the game!',56,W_,'f',8),W/2,1450,pop((t-1.2)/.25)); yield im
if __name__=='__main__':
    if preview:
        ims=[x.resize((270,480)) for x in frames()]; s=Image.new('RGB',(270*7,960)); [s.paste(x,(270*(i%7),480*(i//7))) for i,x in enumerate(ims)]; s.save('prev.jpg')
    else:
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-i','a.wav','-c:v','libx264','-crf','18','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',sys.argv[1]],stdin=subprocess.PIPE)
        for x in frames(): p.stdin.write(x.tobytes())
        p.stdin.close(); print(p.wait())
