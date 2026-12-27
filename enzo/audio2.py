import json,numpy as np,soundfile as sf,re
from numpy.random import default_rng
S='/tmp/claude-0/s/378525135813/scratchpad/p2/ed/'; sr=48000; R=default_rng(5)
vo,_=sf.read(S+'vo_n.wav'); N=len(vo); tot=N/sr; E=json.load(open(S+'ev.json')); TL=json.load(open(S+'tl.json'))
def fil(x,a,b):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr); H=1/np.sqrt(1+(f/b)**8)
    if a: H*=1/np.sqrt(1+(a/np.maximum(f,1))**8)
    return np.fft.irfft(X*H,len(x))
env=lambda n,d:np.exp(-np.arange(n)/sr/d); noise=lambda d:R.standard_normal(int(d*sr)); T=lambda d:np.arange(int(d*sr))/sr
def put(b,x,t,g):
    i=int(t*sr)
    if i<0: x=x[-i:]; i=0
    m=min(len(x),N-i)
    if m>0: b[i:i+m]+=x[:m]*g
t=T(.4); kick=np.sin(2*np.pi*(46*t+7*(1-np.exp(-t*32))))*env(len(t),.12)
clap=fil(noise(.25),900,5500)*env(int(.25*sr),.05); hat=fil(noise(.05),7500,14000)*env(int(.05*sr),.011)
def b808(f,d): t=T(d); return np.tanh(2.4*np.sin(2*np.pi*(f*t+1.1*(1-np.exp(-t*26)))))*env(len(t),d*.55)*np.minimum(1,(d-t)/.02)
def bell(f): t=T(.32); q=lambda x:np.tanh(3*np.sin(2*np.pi*x*t)); return fil(q(f)+.7*q(f*1.483),350,5200)*env(len(t),.085)
def pad(f,d):
    t=T(d); a=np.minimum(1,t/.4)*np.minimum(1,(d-t)/.4); return fil(sum(np.sign(np.sin(2*np.pi*f*m*(1+e)*t)) for m in(2,2.3784,2.9966) for e in(-.003,.003)),60,850)*a
dr,ba,me,pa=[np.zeros(N) for _ in range(4)]
bpm=124; b=60/bpm; bar=4*b; roots=[43.65,43.65,34.65,38.89]; mel=[0,3,7,3,8,7,3,0,0,3,10,7,8,7,5,3]
END=122.95; k=0
def lev(t): # arrangement: (drums,bells,bass)
    if t<1.33: return(0,0,0)
    if 50.2<=t<53: return(0,0,0)
    if 59.5<=t<65.7: return(.55,0,.8)
    if 93.9<=t<97.9: return(.25,.4,.7)
    if 106.3<=t<107.5: return(0,0,.6)
    if 113.8<=t<117.5: return(.35,.3,.8)
    return(1,1 if (int(t//12)%2==0 or t>117) else .45,1)
t0=1.33-bar; 
while t0+k*bar<END:
    s=t0+k*bar; f=roots[k%4]
    put(pa,pad(f*2,bar+.3),s,.05 if not 50.2<=s<52 else .02)
    for q in range(16):
        u=s+q*b/4
        if u<0 or u>END: continue
        d,m,ba_=lev(u)
        if q in(0,6,10): put(dr,kick,u,.95*d)
        if q in(4,12): put(dr,clap,u,.5*d)
        if q%2==0 or (k%4==3 and q>11): put(dr,hat,u,(.3 if q%4 else .2)*d)
        if q in(0,6,10): put(ba,b808(f,b*(1.4 if q else 1.5)),u,.5*ba_)
        if q in(0,3,6,8,11,14): put(me,bell(f*8*2**(mel[(q+k*3)%16]/12)),u,.17*m)
    k+=1
mus=dr+ba+me+pa; mus[int(END*sr):]=0; e=int(.02*sr); mus[int(END*sr)-e:int(END*sr)]*=np.linspace(1,0,e)
lv=np.sqrt(np.convolve(vo[::480]**2,np.ones(12)/12,'same')); lv=np.interp(np.arange(N),np.arange(len(lv))*480,lv)
mus*=1-.5*np.clip(lv/.06,0,1)
sfx=np.zeros(N)
def whoosh(d,lo=400,hi=4200): n=int(d*sr); w=np.sin(np.pi*np.linspace(0,1,n)**1.5)**2; return fil(noise(d)[:n],lo,hi)*w
t=T(.9); boom=np.tanh(1.8*np.sin(2*np.pi*(38*t+9*(1-np.exp(-t*20)))))*env(len(t),.24); boom[:len(clap)]+=clap*.6
thud=np.tanh(1.5*kick); thud[:len(clap)]+=clap*.18
t=T(.09); pop=np.sin(2*np.pi*(700+2500*t)*t)*env(len(t),.02)
t=T(.7); sh=fil(noise(.7),3000,9000)*env(len(t),.16)*.5
def riser(d): t=T(d); return (fil(noise(d),900,7000)*.5+.35*np.sin(2*np.pi*(180*t+260*t*t/d)))*(t/d)**2.2
last={}
for kd,u in sorted(E['EV'],key=lambda e:e[1]):
    if u-last.get(kd,-9)<.09: continue
    last[kd]=u
    if kd=='whip': put(sfx,whoosh(.34),u-.12,.42)
    elif kd=='zoom': put(sfx,whoosh(.45,200,2600),u-.2,.5)
    elif kd=='punch': put(sfx,thud,u,.32)
    elif kd=='slam': put(sfx,thud,u,.4)
    elif kd=='hit': put(sfx,boom,u,.85)
    elif kd=='pop': put(sfx,pop,u,.14)
for u,d in[(1.33,1.2),(50.25,1.6),(56.42,.8),(121.13,.9),(34.98,.9),(97.9,.8)]: put(sfx,riser(d),u-d,.28)
put(sfx,fil(noise(.4),1200,9000)*np.abs(np.sin(np.linspace(0,60,int(.4*sr))))*np.linspace(1,.1,int(.4*sr)),88.4,.4) # tear
# crowd
c=fil(noise(tot+1)[:N],220,1500)+.5*fil(noise(tot+1)[:N],500,900); w=np.interp(np.arange(N),np.arange(0,N,sr//2),.6+.4*R.random(len(range(0,N,sr//2)))); cr=np.zeros(N)
ramp=lambda a,z:np.clip(np.minimum((np.arange(N)/sr-a)/.25,(z-np.arange(N)/sr)/.4),0,1)
for a,z,g in[(0,2.8,1),(7.6,9.5,.8),(11.7,13.2,.6),(42.27,44.8,.7),(53,59.5,.9),(65.8,68,.6),(69.4,71.1,.6),(112.3,113.8,.7),(120.09,tot-.05,1)]: cr+=ramp(a,z)*g*(1.5 if a==56 else 1)
crowd=c*w*cr
rm=lambda x:np.sqrt(np.mean(x[np.abs(x)>1e-4]**2)); rv=rm(vo)
mus*=rv*10**(-14.5/20)/rm(mus); crowd*=rv*10**(-20/20)/rm(crowd); sfx*=.42/np.abs(sfx).max()
m=vo+mus+sfx+crowd; print('peak',abs(m).max(),'music dB',20*np.log10(rm(mus)/rv)); m=np.tanh(m*.95)/.95
L=m+.12*np.roll(me,480)*0; hs=.35*(np.roll(mus,520)-mus)*.5; sf.write(S+'mix.wav',np.stack([m+hs,m-hs],1)*.9,sr)
