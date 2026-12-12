import cv2,numpy as np
def read_sheet(path,template,sensitivity=.18):
 im=cv2.imread(path)
 if im is None:raise ValueError("Gambar tidak dapat dibuka.")
 gray=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),(5,5),0);h,w=gray.shape;regions=template.get("regions",[])
 if not regions:raise ValueError("Template belum dikalibrasi: regions kosong.")
 out=[]
 for r in regions:
  start=int(r.get("start",1));count=int(r.get("count",0));by={}
  for b in r.get("bubbles",[]):by.setdefault(int(b["number"]),[]).append(b)
  for n in range(start,start+count):
   vals=[]
   for b in by.get(n,[]):
    x=int(float(b["x"])*w);y=int(float(b["y"])*h);rad=max(3,int(float(b.get("r",.012))*min(w,h)));x1,x2=max(0,x-rad),min(w,x+rad);y1,y2=max(0,y-rad),min(h,y+rad);roi=gray[y1:y2,x1:x2]
    if roi.size:
     mask=np.zeros(roi.shape,np.uint8);cv2.circle(mask,(x-x1,y-y1),max(2,rad//2),255,-1);vals.append((b.get("option"),1-float(np.mean(roi[mask>0]))/255))
   chosen=[o for o,v in vals if v>=sensitivity];out.append({"number":n,"answer":chosen,"confidence":max([v for _,v in vals],default=0),"status":"blank" if not chosen else "multiple" if len(chosen)>1 else "read"})
 return {"answers":[x["answer"] for x in out],"items":out,"identity_notice":"Identitas tidak di-OCR. Isi manual."}
