import json,subprocess,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
S='/tmp/claude-0/s/378525135813/scratchpad/'; FPS=30
K=[[(0.40,7.97)],[(20.96,24.76),(25.06,29.3)],[(29.42,31.55),(31.82,34.38)],[(39.58,41.52),(41.74,43.05),(44.22,46.66),(46.9,47.76)],[(49.7,51.85),(52.12,54.72),(54.94,55.88)],[(63.36,66.75),(67.64,69.27)],[(74.98,76.02),(76.32,78.1),(78.5,80.2)],[(82.0,82.68),(83.48,85.66),(85.72,86.9),(87.92,89.8)],[(89.92,90.78),(92.66,94.28),(94.9,97.7),(97.74,98.5)],[(98.58,102.38),(102.58,106.85)],[(107.54,109.04),(109.16,110.7),(111.36,114.2)],[(137.02,139.06),(139.16,143.04)],[(161.82,162.72),(162.98,164.32),(164.62,167.9)]]
fix={'Una':'Unai','Emir':'Emery','Emere':'Emery','Kwanzaa':'Konsa',"Walking's":'Watkins','Harland':'Haaland','Ameria':'Almería','Villarre':'Villarreal','Michael':'Mikel','Ateta':'Arteta','Martinez':'Martínez','Their':'The','what\'s':None,'13':None,'Or':'But'}
DROP={20.68,39.0,39.16,39.4,94.4,24.6,30.66,82.7,82.86,83.02,90.78,90.8,91.1,91.36,91.6,92.16,92.48,109.08,161.28,161.44}
W=json.load(open(S+'an/words.json'))
cuts=[];scenes=[];caps=[];f=0;z=0
for i,seg in enumerate(K):
    s0=f; words=[]
    for a,b in seg:
        n=round((b-a)*FPS); cuts.append(dict(a=a,n=n,f=f,z=z%2)); z+=1
        prev=max([y for x,y in seg if y<=a],default=a-.5)
        for t,w in W[i]:
            if round(t,2) in DROP: 
                if w=='13' and words: words[-1]=(words[-1][0],words[-1][1],True)
                continue
            if (a-0.06<=t<b-0.04) or (max(prev-.04,a-.5)<=t<a):
                c=w.strip('.,?'); 
                if i!=11 and c=='their' : c='the' if i==1 else c
                c=fix.get(c,c)
                if c: words.append((f/FPS+max(0,t-a),c,w[-1] in '.,?'))
        f+=n
    scenes.append([s0/FPS,f/FPS])
    g=[]
    for t,c,p in words:
        if g and not g[-1][2] and len(g[-1][1].split())<2 and len(g[-1][1])+len(c)<16 and t-g[-1][0]<.9: g[-1][1]+=' '+c; g[-1][2]=p
        elif c: g.append([t,c,p])
        elif g: g[-1][2]=True
    for j,x in enumerate(g): caps.append([round(x[0],3),round(min(g[j+1][0] if j+1<len(g) else f/FPS, x[0]+1.6),3),x[1].upper()])
json.dump(dict(cuts=cuts,scenes=scenes,caps=caps,total=f),open(S+'edit/tl.json','w'),ensure_ascii=False)
print(f,f/FPS); print([round(s[0],2) for s in scenes]); print(' | '.join(c[2] for c in caps))
def vid(k):
    i,c=k; w,h,x,y=(900,720,480,350) if c['z']==0 else (842,674,509,366)
    vf=f"fps={FPS},crop={w}:{h}:{x}:{y},scale=1080:864:flags=lanczos,eq=brightness=0.05:contrast=1.08:saturation=1.05,unsharp=5:5:0.4,format=yuv420p"
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(c['a']),'-i',S+'media/main/main.mp4','-an','-vf',vf,'-frames:v',str(c['n']),'-c:v','libx264','-preset','veryfast','-crf','12','-threads','2',S+f'edit/v/{i:02d}.mp4'],check=True)
import sys
if len(sys.argv)>1: sys.exit()
with ThreadPoolExecutor(3) as ex: list(ex.map(vid,enumerate(cuts)))
open(S+'edit/list.txt','w').write(''.join(f"file 'v/{i:02d}.mp4'\n" for i in range(len(cuts))))
subprocess.run(['ffmpeg','-v','error','-y','-i',S+'media/main/main.mp4','-ac','1','-ar','48000','-af','highpass=f=75,afftdn=nr=10:nf=-55,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3800:t=q:w=1:g=2.5',S+'edit/full.wav'],check=True)
a,sr=sf.read(S+'edit/full.wav'); out=[]; fd=int(.008*sr)
for c in cuts:
    s=int(c['a']*sr); x=a[s:s+c['n']*sr//FPS].copy(); r=np.linspace(0,1,fd); x[:fd]*=r; x[-fd:]*=r[::-1]; out.append(x)
sf.write(S+'edit/vo.wav',np.concatenate(out),sr)
