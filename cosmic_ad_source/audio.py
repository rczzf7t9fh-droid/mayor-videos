import numpy as np,wave
SR=48000; SH=[2.3,2.4,2.8,3.2,2.3,3.2]; END=3.8; st=np.cumsum([0]+SH); T=st[-1]+END; N=int(T*SR); mus=np.zeros(N); fx=np.zeros(N); R=np.random.default_rng(1)
def add(b,t,x,g=1):
    i=int(t*SR); 
    if i<N: x=x[:N-i]; b[i:i+len(x)]+=x*g
def tt(d): return np.arange(int(d*SR))/SR
def S(*a):
    o=np.zeros(max(map(len,a)))
    for x in a:o[:len(x)]+=x
    return o
def tone(f,d,dec=6,kind='s'):
    t=tt(d); p=2*np.pi*f*t; w=np.sin(p) if kind=='s' else sum(np.sin(p*k)/k for k in(1,3,5)) if kind=='q' else np.sin(p)+.4*np.sin(2*p)*np.exp(-9*t)+.2*np.sin(4*p)*np.exp(-16*t)
    return w*np.exp(-dec*t)*np.minimum(1,t/.004)
def sweep(a,b,d,dec=3): 
    t=tt(d); f=a*(b/a)**(t/d); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-dec*t)*np.minimum(1,t/.004)
def noise(d,dec,lp=1):
    t=tt(d); n=R.normal(size=len(t)); n=np.convolve(n,np.ones(lp)/lp**.5,'same'); return n*np.exp(-dec*t)
kick=sweep(150,42,.28,9); snare=noise(.16,24)*.5+tone(190,.16,22)*.6; hat=np.diff(noise(.05,80),prepend=0)*.5
m=lambda n:440*2**((n-69)/12)
bt=60/132; pr=[(48,(60,64,67)),(43,(59,62,67)),(45,(60,64,69)),(41,(60,65,69))]; mel=[72,76,79,76,81,79,76,74, 71,74,79,74,83,79,74,71, 72,76,81,76,84,81,76,72, 72,77,81,77,84,81,79,77]
drop=st[4]; bang=st[5]; k=0
while k*bt/2<T:
    t=k*bt/2; calm=drop<=t<bang; night=st[2]<=t<st[3]; bar=(k//8)%4; root,ch=pr[bar]
    if not calm:
        if k%2==0 and (not night or k%4==0): add(mus,t,kick,.8)
        if k%4==2 and not night: add(mus,t,snare,.35)
        add(mus,t,hat,.12); add(mus,t,tone(m(root),.22,7,'q'),.25)
        if k%2: [add(mus,t,tone(m(c),.2,12,'p'),.09) for c in ch]
        add(mus,t,tone(m(mel[k%32]-(12 if night else 0)),.3,9,'p'),.2)
    k+=1
t=tt(bang-drop); add(mus,drop,(np.sin(2*np.pi*55*t)+.5*np.sin(2*np.pi*82.5*t))*(t/t[-1])*.4); n=int((bang-drop)/.115)
for i in range(n): add(mus,drop+i*.115,snare,.06+.3*(i/n)**2)
x=noise(bang-drop,0,8); add(fx,drop,x*(np.linspace(0,1,len(x))**2)*.16)
for s in st[1:-1]: add(fx,s-.12,noise(.28,8,6)*np.minimum(1,tt(.28)/.1),.22)
for i in range(7): add(fx,i*.31,tone(120,.09,40),.5)
for i in range(9): add(fx,st[1]+.15+i*.2,sweep(620+80*(i%3),380,.13,10),.22)      # laughing
for i in range(1,5): add(fx,st[2]+.62*i,S(tone(1900,.35,14),tone(2830,.3,18)*.6,noise(.12,35)*.8),.35)
for i in range(12): add(fx,st[3]+i*.24+.4,sweep(300,760,.09,12),.28)
for i,c in enumerate((.8,1.6,2.4)): [add(fx,st[3]+c+j*.05,tone(m(72+4*i+q),.5,6,'p'),.2) for j,q in enumerate((0,4,7,12))]
for q in(.3,.8,1.2,1.5,1.75,1.95): add(fx,st[4]+q,S(noise(.09,45)*.9,sweep(900,200,.08,20)),.4)
add(fx,bang,S(noise(1.3,3.5,14)*.6,sweep(130,28,1.2,3)),.75); [add(fx,bang+.15+j*.07,tone(m(72+q),1,3.5,'p'),.2) for j,q in enumerate((0,4,7,12,16,19,24))]
for j,q in enumerate((0,.35,.7)): add(fx,st[6]+q,sweep(380,900,.1,8),.3)
add(fx,st[6]+1.0,tone(m(84),.7,5,'p')+tone(m(88),.7,5,'p'),.25)
mix=mus*.75+fx; mix[-int(.5*SR):]*=np.linspace(1,0,int(.5*SR)); mix=np.tanh(mix*1.15); mix*=.89/abs(mix).max()
w=wave.open('a.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype('<i2').tobytes()); print(T)
