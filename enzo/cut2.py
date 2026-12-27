import json,re,subprocess,sys,numpy as np,soundfile as sf,sherpa_onnx,glob
S='/tmp/claude-0/s/378525135813/scratchpad/'; P=S+'p2/'; FPS=30
R=[[(2.0,6.65)],[(6.72,9.8)],[(9.95,17.6)],[(17.7,28.38)],[(28.4,32.15)],[(32.15,41.25)],[(41.35,48.1)],[(139.05,150.45)],[(150.8,157.35)],[(157.35,164.25)],[(164.28,181.68)],[(181.7,198.75)],[(230.1,241.95)],[(241.95,258.5)]]
o=subprocess.run(['ffmpeg','-hide_banner','-i',P+'an/main.wav','-af','silencedetect=n=-46dB:d=0.24','-f','null','-'],capture_output=True,text=True).stderr
st=[float(x) for x in re.findall(r'silence_start: ([\d.-]+)',o)]; en=[float(x) for x in re.findall(r'silence_end: ([\d.]+)',o)]
sil=list(zip(st,en))
D=glob.glob(S+'models/p/*/')[0]
r=sherpa_onnx.OfflineRecognizer.from_transducer(encoder=D+'encoder.int8.onnx',decoder=D+'decoder.int8.onnx',joiner=D+'joiner.int8.onnx',tokens=D+'tokens.txt',num_threads=4,model_type='nemo_transducer')
a,sr=sf.read(P+'an/main.wav',dtype='float32'); a=a*min(20,.7/abs(a).max())
cuts=[];sc=[];words=[];f=0
for i,rs in enumerate(R):
    s0=f; W=[]
    for s,e in rs:
        q=r.create_stream(); q.accept_waveform(sr,a[int(s*sr):int(e*sr)]); r.decode_stream(q); ws=[]
        for t,ts in zip(q.result.tokens,q.result.timestamps):
            if t[0] in ' ▁' or not ws: ws.append([s+ts,t.strip(' ▁')])
            else: ws[-1][1]+=t
        ks=[];p=s
        for x,y in sil:
            if x>=s-.3 and y<=e+.3 and x<e and y>s:
                x2=x+.09;y2=y-.07
                if x2>p+.1: ks.append((p,min(e,x2)))
                p=max(p,y2)
        if p<e-.1: ks.append((p,e))
        for k in ks:
            n=round((k[1]-k[0])*FPS); 
            if n<3: continue
            cuts.append(dict(a=round(k[0],3),n=n,f=f)); f+=n
        W+=ws
    sc.append([s0/FPS,f/FPS]); words.append(W)
def o2(t):
    for c in cuts:
        if t<c['a']: return c['f']/FPS
        if t<c['a']+c['n']/FPS: return c['f']/FPS+t-c['a']
    return f/FPS
ow=[[[round(o2(t),3),w,round(t,2)] for t,w in W if True] for W in words]
json.dump(dict(cuts=cuts,scenes=sc,words=ow,total=f),open(P+'ed/tl.json','w'),ensure_ascii=False)
print(f/FPS,len(cuts))
for i,W in enumerate(ow): print(i,[round(x,2) for x in sc[i]],' '.join(f'{w}@{t}' for t,w,_ in W))
