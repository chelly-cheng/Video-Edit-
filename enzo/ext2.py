import json,subprocess,os,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor as T
S='/tmp/claude-0/s/378525135813/scratchpad/p2/'; tl=json.load(open(S+'ed/tl.json'))
def g(c):
    vf='fps=30,crop=900:1040:480:40,colortemperature=temperature=6900:mix=0.5,eq=brightness=0.035:contrast=1.1:saturation=1.04:gamma=1.06,unsharp=5:5:0.5,scale=1080:1248:flags=lanczos,format=yuvj420p'
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(c['a']),'-i',S+'main/main.mp4','-an','-vf',vf,'-frames:v',str(c['n']),'-start_number',str(c['f']),'-q:v','2','-threads','2',S+'ed/face/%05d.jpg'],check=True)
def v():
    subprocess.run(['ffmpeg','-v','error','-y','-i',S+'main/main.mp4','-ac','1','-ar','48000','-af','highpass=f=75,afftdn=nr=10:nf=-55,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3800:t=q:w=1:g=2.5',S+'ed/full.wav'],check=True)
    a,sr=sf.read(S+'ed/full.wav'); o=[]
    for c in tl['cuts']:
        i=int(c['a']*sr); x=a[i:i+c['n']*1600].copy(); k=360; x[:k]*=np.linspace(0,1,k); x[-k:]*=np.linspace(1,0,k); o.append(x)
    o.append(np.zeros(48000*13//10)); sf.write(S+'ed/vo.wav',np.concatenate(o),sr)
    subprocess.run(['ffmpeg','-v','error','-y','-i',S+'ed/vo.wav','-af','acompressor=threshold=-34dB:ratio=3:attack=6:release=120:makeup=4,loudnorm=I=-17:TP=-2:LRA=6','-ar','48000',S+'ed/vo_n.wav'],check=True)
with T(4) as p:
    f=p.submit(v); list(p.map(g,tl['cuts'])); f.result()
n=len(os.listdir(S+'ed/face')); print(n,tl['total'])
