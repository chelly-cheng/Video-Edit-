"""Original synthesised music, crowd and effects + the host's voice, ducked and mastered."""
import numpy as np, soundfile as sf, subprocess
from scipy.signal import butter, sosfilt, sosfiltfilt
from timeline import *
sr=48000; N=TOTAL*sr//FPS; R=np.random.default_rng(7)
T=lambda d:np.arange(int(d*sr))/sr
def filt(x,lo=None,hi=None,o=2):
    if lo and hi: s=butter(o,[lo,hi],'bandpass',fs=sr,output='sos')
    elif lo: s=butter(o,lo,'high',fs=sr,output='sos')
    else: s=butter(o,hi,'low',fs=sr,output='sos')
    return sosfilt(s,x)
def put(b,x,t,g=1.):
    i=int(t*sr); 
    if i<0: x=x[-i:]; i=0
    m=min(len(x),N-i)
    if m>0: b[i:i+m]+=x[:m]*g
nz=lambda d:R.standard_normal(int(d*sr))
saw=lambda f,t:2*((f*t)%1)-1
def kick(): t=T(.34); return np.tanh(2.2*np.sin(2*np.pi*(46*t+7*(1-np.exp(-t*32)))))*np.exp(-t/.12)
def clap(): 
    t=T(.25); e=sum(np.exp(-np.clip(t-d,0,9)/.012)*(t>=d) for d in(0,.011,.022))+1.2*np.exp(-np.clip(t-.03,0,9)/.07)*(t>=.03)
    return filt(nz(.25),900,6500)*e*.5
def hat(o=0): d=.22 if o else .06; return filt(nz(d),7500)*np.exp(-T(d)/(.07 if o else .015))
def brass(notes,d=.42):
    t=T(d); x=sum(saw(f*m,t+p) for f in notes for m,p in((1,.0),(1.006,.3),(.994,.7)))
    b=filt(x,hi=2600)*np.exp(-t/.22)*np.minimum(1,t/.006); return b/np.abs(b).max()
def boom(): 
    t=T(1.6); x=np.sin(2*np.pi*(34*t+6*(1-np.exp(-t*9))))*np.exp(-t/.5); n=filt(nz(1.6),hi=900)*np.exp(-t/.16); return np.tanh(1.6*x+.5*n)
def whoosh(d=.5,up=True):
    t=np.linspace(0,1,int(d*sr)); e=(t**2.2 if up else (1-t)**1.6)*np.minimum(1,(1-t)/.06)
    n=nz(d); return (filt(n,300,1500)*(1-t)+filt(n,1500,7000)*t)*e
def riser(d=1.): t=T(d); return (filt(nz(d),2500)*.5+.3*np.sin(2*np.pi*(200*t+300*t**2/d)))*(t/d)**2
k,c,h,oh=kick(),clap(),hat(),hat(1)
mid=lambda n:440*2**((n-69)/12)
prog=[(38,[62,65,69]),(34,[58,62,65]),(41,[60,65,69]),(36,[60,64,67])]   # Dm Bb F C
mus=np.zeros(N); drums=np.zeros(N)
beats=TOTAL//15
for b in range(beats):
    t=b*.5; f=b*15; sec=[s for s in SEC if s[1]<=f][-1][0]; bar=b//4; root,ch=prog[bar%4]
    intro=sec[0]=='i'; low=sec=='teaser'
    if not low or b%2==0: put(drums,k,t,.95)
    if b%4 in(1,3) and not low: put(drums,c,t,.6)
    if not low and b%4==3: put(drums,k,t+.375,.6)
    for j in range(4): put(drums,h,t+j*.125,(.22,.10,.0,.12)[j])
    if not low: put(drums,oh,t+.25,.2)
    for j in ((0,1,2,3) if not low else (0,2)):     # driving 8th/16th bass
        d=.115; tt=T(d); x=filt(saw(mid(root),tt)+.6*np.sign(np.sin(2*np.pi*mid(root)/2*tt)),hi=520)*np.minimum(1,(d-tt)/.02)*np.minimum(1,tt/.004)
        put(mus,x,t+j*.125,.0 if j==0 else .42)
    if (b%4==0) or intro or (b%8==5): put(mus,brass([mid(n) for n in ch]),t,.42 if intro else .26)
    if not low:                                     # arpeggio
        for j,n in enumerate([0,1,2,1]):
            tt=T(.16); put(mus,np.sin(2*np.pi*mid(ch[n]+12)*tt+1.5*np.sin(4*np.pi*mid(ch[n]+12)*tt))*np.exp(-tt/.05),t+j*.125,.055)
    if b%4==0:
        tt=T(2.0); p=sum(saw(mid(n)*q,tt) for n in ch for q in(.997,1.003)); put(mus,filt(p,hi=900)*np.minimum(1,tt/.1)*np.minimum(1,(2-tt)/.1),t,.035)
pump=np.ones(N); tt=T(.5); one=.45+.55*np.minimum(1,tt/.22)
for b in range(beats): i=b*sr//2; pump[i:i+len(one)]=one[:N-i]
mus=mus*pump+drums*.8
# clean end hit
e=int((TOTAL/FPS-.9)*sr); mus[e:]*=np.linspace(1,0,N-e)**1.5
fx=np.zeros(N)
for n,s,l in SEC:
    t=s/FPS
    if n=='title': put(fx,riser(1.2),t-1.2,.5); put(fx,boom(),t,1.); put(fx,boom(),t+1,.55)
    elif n[0]=='i': put(fx,whoosh(.45),t-.40,.9); put(fx,boom(),t+.1,.75); put(fx,whoosh(.3,False),t+.5,.4); put(fx,whoosh(.4),t+1.62,.8)
    elif n=='outro': put(fx,riser(.9),t-.9,.4); put(fx,boom(),t,.9)
    if n=='outro':
        for j in range(4): put(fx,k,t+.5+j*.25,.5)
for n,l in FB.items():
    t0=start[n]/FPS
    for j,(o,a,b,sp,kd) in enumerate(l):
        if n=='teaser': put(fx,boom(),t0+o,.35); put(fx,whoosh(.22),t0+o-.2,.5)
        elif j and l[j-1][4]!=kd: put(fx,whoosh(.35),t0+o-.3,.6)
for n in GOAL: put(fx,boom(),start[n]/FPS+GOAL[n],.7); put(fx,boom(),start[n]/FPS+STAMP[n][0],.4)
# stadium bed + goal roars (synthesised: the supplied recording has no broadcast sound)
bed=filt(nz(N/sr),250,1800); f=np.fft.rfft(R.standard_normal(N//400+1)); f[60:]=0; am=np.fft.irfft(f,N//400+1); am=np.interp(np.arange(N),np.arange(len(am))*400,1+.25*am/am.std())
env=np.zeros(N)
for n,s,l in SEC:
    a,b=int(s/FPS*sr),min(N,int((s+l)/FPS*sr)); env[a:b]={'g':.5,'t':.45,'o':.5,'i':.25}[n[0]]
for n,g in GOAL.items():
    t=np.arange(N)/sr-(start[n]/FPS+g); env+=np.where(t>-.15,np.minimum(1,(t+.15)/.35)*np.exp(-np.clip(t-.3,0,99)/1.3),0)*2.3
crowd=bed*am*filt(env,hi=6)
# voice
subprocess.run(['ffmpeg','-v','error','-y','-i',S+'an/src.wav','-ac','1','-af','highpass=f=85,afftdn=nr=10:nf=-50,equalizer=f=280:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1:g=3,acompressor=threshold=-22dB:ratio=3.5:attack=6:release=120:makeup=4',S+'b/v.wav'],check=True)
v,_=sf.read(S+'b/v.wav'); vo=np.zeros(N); fd=int(.012*sr)
for o,a,b in VO:
    x=v[int(a*sr):int(b*sr)].copy(); x[:fd]*=np.linspace(0,1,fd); x[-fd:]*=np.linspace(1,0,fd); put(vo,x,o)
act=np.sqrt(np.maximum(0,sosfiltfilt(butter(2,4,fs=sr,output='sos'),vo**2))); vr=np.sqrt(np.mean(vo[np.abs(vo)>.01]**2)); d=np.clip(act/(vr*.5),0,1)
norm=lambda x,db:x*vr*10**(db/20)/np.sqrt(np.mean(x**2))
mus=norm(mus,-6)*(1-.62*d); crowd=norm(crowd,-15)*(1-.35*d); fx=fx/np.abs(fx).max()*vr*2.6*(1-.3*d)
def st(x,ms): i=int(ms/1000*sr); return np.stack([x,np.concatenate([np.zeros(i),x[:-i]])],1)
L=vo[:,None]*np.ones(2)+mus[:,None]*.75+st(filt(mus,2500),9)*.35+st(crowd,17)+fx[:,None]
sf.write(S+'b/raw.wav',L/np.abs(L).max()*.9,sr)
subprocess.run(['ffmpeg','-v','error','-y','-i',S+'b/raw.wav','-af','loudnorm=I=-14:TP=-1.2:LRA=9,alimiter=limit=0.88:level=false','-ar','48000',S+'b/mix.wav'],check=True)
r=lambda x:20*np.log10(np.sqrt(np.mean(x[d>.6]**2))); print('while speaking, dB: voice %.1f music %.1f crowd %.1f'%(r(vo),r(mus),r(crowd)))
