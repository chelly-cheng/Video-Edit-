"""python3 compose.py <worker> <workers> [frame,frame...]  - footage + host + graphics -> video chunk"""
import cv2,numpy as np,subprocess,sys
from PIL import Image,ImageDraw,ImageFont
from timeline import *
cv2.setNumThreads(1)
w,n=int(sys.argv[1]),int(sys.argv[2]); lst=[int(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else None
X0,X1,Y0,Y1=0,1060,953,1528; PH,PW=870,1080
cap=cv2.VideoCapture(S+'dl/src.mp4')
SEG=sorted({(9.6,13.35),(17.9,24.10),(24.15,25.35),(33.4,36.55),(39.2,45.04),(45.08,46.18),(47.55,50.45),(54.25,57.3)})
def grab(a,b):
    a,b=round(a*30),round(b*30); cap.set(cv2.CAP_PROP_POS_FRAMES,a); o=[]
    for i in range(a,b+1):
        ok,f=cap.read()
        if not ok: break
        o.append((i/30,f))
    return o
def rmcursor(f):
    """inpaint the small white mouse pointer"""
    g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY); r=cv2.matchTemplate(g,CUR,cv2.TM_CCOEFF_NORMED); _,v,_,p=cv2.minMaxLoc(r)
    if v>.72:
        m=np.zeros(g.shape,np.uint8); m[p[1]-1:p[1]+CUR.shape[0]+1,p[0]-1:p[0]+CUR.shape[1]+1]=255; return cv2.inpaint(f,m,4,cv2.INPAINT_TELEA)
    return f
# pointer glyph sampled from the recording, where it sits on plain grass
cap.set(cv2.CAP_PROP_POS_FRAMES,1185); CUR=cv2.cvtColor(cap.read()[1][1294:1315,243:257],cv2.COLOR_BGR2GRAY)
bank={}
def uniq(seg):
    if seg not in bank:
        o=[];p=None
        for t,f in grab(*seg):
            f=f[Y0:Y1,X0:X1]; s=cv2.resize(f,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA).astype(np.float32)
            if p is None or np.abs(s-p).mean()>.75: o.append((t,rmcursor(f))); p=s
        bank[seg]=o
    return bank[seg]
DIS=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); fcache={}
gx,gy=np.meshgrid(np.arange(X1-X0,dtype=np.float32),np.arange(Y1-Y0,dtype=np.float32))
def footage(t):
    seg=next(s for s in SEG if s[0]-.02<=t<=s[1]+.02); u=uniq(seg); ts=[x[0] for x in u]
    j=int(np.clip(np.searchsorted(ts,t,'right')-1,0,len(u)-1)); 
    if j==len(u)-1 or t<=ts[0]: return u[j][1]
    a=(t-ts[j])/(ts[j+1]-ts[j])
    if a<.08: return u[j][1]
    if a>.92: return u[j+1][1]
    if seg[0] in(24.15,45.08): return u[j+(a>.5)][1]      # close-ups: motion too large to interpolate
    A,B=u[j][1],u[j+1][1]; key=(seg,j)
    if key not in fcache:
        fcache.clear(); ga,gb=[cv2.cvtColor(x,cv2.COLOR_BGR2GRAY) for x in(A,B)]; fcache[key]=(DIS.calc(ga,gb,None),DIS.calc(gb,ga,None))
    f1,f2=fcache[key]
    wa=cv2.remap(A,gx-a*f1[...,0],gy-a*f1[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    wb=cv2.remap(B,gx-(1-a)*f2[...,0],gy-(1-a)*f2[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(wa,1-a,wb,a,0)
cxt,cxv=zip(*CX)
def grade(f,sat=1.12,con=1.10,lift=4):
    f=f.astype(np.float32); g=f.mean(2,keepdims=True); f=g+(f-g)*sat; f=(f-112)*con+112+lift
    return np.clip(f,0,255).astype(np.uint8)
yy,xx=np.mgrid[-1:1:PH*1j,-1:1:PW*1j]; VIG=(1-.22*np.clip((xx**2+yy**2)-.7,0,1))[...,None].astype(np.float32)
font=ImageFont.truetype(S+'fonts/anton.ttf',38)
def marker(img,x,y,name,k,col):
    im=Image.fromarray(img[...,::-1]); d=ImageDraw.Draw(im,'RGBA'); b=5*np.sin(k*.45); W=d.textlength(name,font=font)
    y+=b; d.polygon([(x-17,y-26),(x+17,y-26),(x,y-4)],fill=(255,223,27,255)); d.rectangle([x-W/2-14,y-86,x+W/2+14,y-32],fill=(8,12,26,225)); d.rectangle([x-W/2-14,y-36,x+W/2+14,y-31],fill=(255,223,27,255)); d.text((x-W/2,y-85),name,font=font,fill=(255,255,255,255))
    return np.array(im)[...,::-1].copy()
def panel(sec,k):
    t=k/30; L=FB[sec]; i=max(j for j,s in enumerate(L) if t>=s[0]-1e-6); o,a,b,sp,kd=L[i]; st=min(b,a+(t-o)*sp)
    f=footage(st); cx=np.interp(st,cxt,cxv); L2=next(j for j in range(i,-1,-1) if j==0 or L[j-1][4]!=kd); tt=t-L[L2][0]
    z=1+.022*tt; cyb=.5
    if kd=='replay': z=1.16+.03*tt; cyb=.45
    if kd=='close': z=1.0+.04*tt
    g=GOAL.get(sec); sx=sy=0
    if g is not None:
        d=t-g
        if 0<=d<.5: q=np.exp(-d/.12); z+=.09*q; sx,sy=16*q*np.sin(d*75),13*q*np.cos(d*91)
    d=tt*30
    if d<6 and (i or sec!='teaser'): z+=.22*(1-d/6)**2
    cw=(Y1-Y0)*PW/PH/z; ch=(Y1-Y0)/z; cx=np.clip(cx-X0+sx/1.5,cw/2,X1-X0-cw/2); cy=np.clip((Y1-Y0)*cyb+sy/1.5,ch/2,Y1-Y0-ch/2)
    s=PW/cw; M=np.float32([[s,0,PW/2-cx*s],[0,s,PH/2-cy*s]]); im=cv2.warpAffine(f,M,(PW,PH),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    im=cv2.addWeighted(im,1.55,cv2.GaussianBlur(im,(0,0),1.8),-.55,0); im=np.clip(grade(im)*VIG,0,255).astype(np.uint8)
    if d<5 and i: im=cv2.blur(im,(int(61*(1-d/5))|1,1))
    if sec in MK and kd=='live':
        nm,K=MK[sec]
        if K[0][0]<=st<=K[-1][0]: T,XX,YY=zip(*K); im=marker(im,(np.interp(st,T,XX)-X0)*s+M[0,2],(np.interp(st,T,YY)-Y0)*s+M[1,2],nm,k,None)
    return im
hc={}
def host(sec,t):
    k=0
    v=[x for x in VO if x[0]<=t+1e-6]; o,a,b=v[-1]; st=min(a+t-o,b+.0); 
    fi=round(st*30)
    if hc.get('i')!=fi:
        if hc.get('n')!=fi: cap2.set(cv2.CAP_PROP_POS_FRAMES,fi)
        ok,f=cap2.read(); hc.update(i=fi,n=fi+1,f=f)
    z=1.256; x0,y0=95,132; cw,ch=1080/z,600/z
    M=np.float32([[z,0,-x0*z],[0,z,-y0*z]]); im=cv2.warpAffine(hc['f'],M,(1080,600),flags=cv2.INTER_CUBIC)
    return grade(cv2.addWeighted(im,1.35,cv2.GaussianBlur(im,(0,0),1.6),-.35,0),1.08,1.08,8)
cap2=cv2.VideoCapture(S+'dl/src.mp4')
def frame(f):
    sec,s,l=[x for x in SEC if x[1]<=f][-1]; ov=cv2.imread(S+f'b/ov/{f:04d}.png',cv2.IMREAD_UNCHANGED)
    if sec not in FB: return ov[...,:3] if ov.shape[2]==3 else ov[...,:3]
    im=np.zeros((1920,1080,3),np.uint8); im[600:1470]=panel(sec,f-s); im[:600]=host(sec,f/30)
    if ov.shape[2]==3: return ov
    a=ov[...,3:].astype(np.float32)/255; return np.clip(im*(1-a)+ov[...,:3]*a+.5,0,255).astype(np.uint8)
if lst:
    for f in lst: cv2.imwrite(S+f'b/t{f:04d}.jpg',frame(f),[1,90])
else:
    a,b=TOTAL*w//n,TOTAL*(w+1)//n
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','17','-maxrate','20M','-bufsize','30M','-threads','1','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',S+f'b/ch/{w}.mp4'],stdin=subprocess.PIPE)
    for f in range(a,b): p.stdin.write(frame(f).tobytes())
    p.stdin.close(); sys.exit(p.wait())
