import json,numpy as np,soundfile as sf,subprocess
from numpy.random import default_rng
S='/tmp/claude-0/s/378525135813/scratchpad/edit/'; sr=48000; R=default_rng(3)
vo,_=sf.read(S+'vo_n.wav'); N=len(vo); tot=N/sr
def env(n,d): return np.exp(-np.arange(n)/sr/d)
def tone(f,d,dec): n=int(d*sr); t=np.arange(n)/sr; return np.sin(2*np.pi*f*t)*env(n,dec)
def lp(x,k): 
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr); return np.fft.irfft(X/(1+(f/k)**4),len(x))
def bp(x,a,b): return lp(x,b)-lp(x,a)
def put(b,x,t,g):
    i=max(0,int(t*sr)); m=min(len(x),N-i)
    if m>0: b[i:i+m]+=x[:m]*g
def kick(d=.35): n=int(d*sr); t=np.arange(n)/sr; return np.sin(2*np.pi*(48*t+9*(1-np.exp(-t*28))/1.6))*env(n,.11)
noise=lambda d:R.standard_normal(int(d*sr))
hat=bp(noise(.06),7000,12000)*env(int(.06*sr),.014); clap=bp(noise(.2),900,4500)*env(int(.2*sr),.045)
mus=np.zeros(N); bpm=96; b=60/bpm; roots=[43.65,43.65,51.91,38.89]
k=0;t=0.
while t<tot:
    bar=k//4; f=roots[(bar//2)%4]; q=k%4; full=t>7.1
    if q in(0,) and full: put(mus,kick(),t,.8); put(mus,kick(),t+1.5*b if t+1.5*b<tot else t,.5)
    if q==2 and full: put(mus,clap,t,.7)
    if full:
        for h in(0,.5): put(mus,hat,t+h*b,.35 if h else .22)
    if q==0:
        n=int(4*b*sr); tt=np.arange(n)/sr; a=np.minimum(1,tt/.08)*np.minimum(1,(4*b-tt)/.2)
        put(mus,(np.sin(2*np.pi*f*tt)+.35*np.sin(4*np.pi*f*tt))*a,t,.3)
        pad=sum(np.sin(2*np.pi*f*m*tt*(1+dt)) for m in(4,4*1.1892,6) for dt in(-.002,.002)); put(mus,pad*a,t,.035)
    for j,m in enumerate([8,9.513,12,9.513]): 
        if (k+j)%2==0: put(mus,tone(f*m,.3,.09),t+j*b/4,.06)
    t+=b;k+=1
lvl=np.sqrt(lp(vo**2,6).clip(0)); duck=1-.45*np.clip(lvl/.06,0,1)
mus*=duck; mus[-int(.8*sr):]*=np.linspace(1,0,int(.8*sr))
sfx=np.zeros(N)
def whoosh(): n=int(.38*sr); w=np.sin(np.pi*np.linspace(0,1,n))**2; return bp(noise(.38)[:n],500,3500)*w
hit=kick(.5)*.9; hit[:len(clap)]+=clap*.35; pop=tone(620,.09,.025)+.5*tone(930,.09,.02); tick=tone(1500,.04,.009)
last={}
for k,t in sorted(json.load(open(S+'ev.json')),key=lambda e:e[1]):
    if t-last.get(k,-9)<.07: continue
    last[k]=t
    if k=='scene': put(sfx,whoosh(),t-.24,.75)
    elif k=='slam': put(sfx,hit,t,.3)
    elif k=='gone': put(sfx,hit,t,.8)
    elif k=='pop': put(sfx,pop,t,.22)
    elif k=='tick': put(sfx,tick,t,.12)
    elif k in('side','left','right'): put(sfx,whoosh(),t-.1,.22)
rms=lambda x:np.sqrt(np.mean(x**2)); mus*=rms(vo)*10**(-17/20)/rms(mus); 
sfx*=.30/np.abs(sfx).max()
sf.write(S+'mix.wav',np.clip(vo+mus+sfx,-1,1),sr); print('music vs voice dB',20*np.log10(rms(mus)/rms(vo)))
