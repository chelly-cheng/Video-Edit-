import onnxruntime as ort,numpy as np,cv2
S='/tmp/claude-0/s/378525135813/scratchpad/'
so=ort.SessionOptions(); so.intra_op_num_threads=3; s=ort.InferenceSession(S+'models/isnet.onnx',so); n=s.get_inputs()[0].name
def go(img,out):
    h,w=img.shape[:2]; x=cv2.resize(img,(1024,1024))[:,:,::-1].astype('float32'); x=x/max(x.max(),1e-6)-.5
    m=s.run(None,{n:x.transpose(2,0,1)[None].astype('float32')})[0][0,0]; m=(m-m.min())/(m.max()-m.min()); m=cv2.resize(m,(w,h)); m=np.clip((m-.12)/.76,0,1)
    cv2.imwrite(S+f'p2/cut/{out}.png',np.dstack([img,(m*255).astype('uint8')])); 
    bg=cv2.inpaint(cv2.resize(img,(w//4,h//4)),(cv2.dilate(cv2.resize(m,(w//4,h//4)),np.ones((9,9)))>.05).astype('uint8')*255,5,cv2.INPAINT_TELEA); cv2.imwrite(S+f'p2/cut/{out}_bg.jpg',cv2.GaussianBlur(cv2.resize(bg,(w,h)),(0,0),8))
I=lambda k:cv2.imread(S+f'p2/pics/{k}.jpg')
go(I(5),'enzo'); go(I(6)[90:1560],'romano'); p=I(4); go(p[0:636,0:618],'maresca'); go(p[0:636,630:1254],'cherki2'); go(I(3)[0:1050],'cherki')
