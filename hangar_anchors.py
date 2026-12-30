"""Read only a foreground War Thunder client's lower UI band, except explicit editor preview."""
import ctypes as c
from ctypes import wintypes as wt
import re
from hangar_hud import u,g,ptr
u.GetDC.restype=ptr
g.CreateDIBSection.restype=ptr
def window():
 w=ptr(u.GetForegroundWindow())
 if not w.value or not u.IsWindowVisible(w) or u.IsIconic(w):return None
 from hud_window import identify
 if not identify(w):return None
 r=wt.RECT()
 if not u.GetClientRect(w,c.byref(r)) or r.right<1024 or r.bottom<640:return None
 return w.value,r.right,r.bottom,u.GetDpiForWindow(w)
def sample(boxes,expected,consume,*,editor=False):
 if not expected or window()!=expected:return None
 hwnd,width,height,dpi=expected
 w=ptr(hwnd)
 src=ptr(u.GetDC(w))
 if not src.value:return None
 try:
  out=[]
  for x,y,cx,cy in boxes:
   if not (editor and (x,y,cx,cy)==(0,0,width,height)) and not (0<=x<x+cx<=width and height*.80<=y<y+cy<=height and cy<=height*.15):return None
   dc=ptr(g.CreateCompatibleDC(src))
   if not dc.value:return None
   bitmap=ptr();old=ptr();bits=ptr()
   try:
    info=(c.c_int*10)(40,cx,-cy,0x200001,0,0,0,0,0,0)
    bitmap=ptr(g.CreateDIBSection(dc,info,0,c.byref(bits),None,0))
    if not bitmap.value or not bits.value:return None
    old=ptr(g.SelectObject(dc,bitmap))
    if not old.value or window()!=expected:return None
    if not g.BitBlt(dc,0,0,cx,cy,src,x,y,0x00CC0020):return None
    g.GdiFlush()
    if window()!=expected:return None
    out.append(consume((c.c_ubyte*(cx*cy*4)).from_address(bits.value),cx,cy))
   finally:
    if old.value:g.SelectObject(dc,old)
    if bitmap.value:
     if bits.value:c.memset(bits,0,cx*cy*4)
     g.DeleteObject(bitmap)
    g.DeleteDC(dc)
  return out if window()==expected else None
 finally:u.ReleaseDC(w,src)
from hashlib import sha256
from time import monotonic

def fingerprint(pixels,w,h):
 # Static text/flag contrast only. Never retain raw pixels or recognized text.
 if min(w,h)<8:return None
 bright=color=dark=0
 digest=sha256()
 for row in range(1,h-1,2):
  parts=bytearray()
  for col in range(1,w-1,2):
   j=4*(row*w+col)
   b,g,r=pixels[j],pixels[j+1],pixels[j+2]
   white=min(r,g,b)>150
   vivid=max(r,g,b)-min(r,g,b)>65 and max(r,g,b)>120
   dim=max(r,g,b)<95
   bright+=white;color+=vivid;dark+=dim
   parts.append(white+2*vivid+4*dim)
  digest.update(parts)
 if dark<6 or bright+color<6:return None
 return digest.digest(),bright,color

class DualAnchor:
 """Opt-in calibration test. No live reference is loaded by WT Diary."""
 def __init__(self):
  self.bounds=None;self.reference=None;self.boxes=None;self.reset()
 def reset(self):
  self.hits=0;self.last=None;self.start=None
  return False
 def clear(self):
  self.__init__()
 def configure(self,bounds,boxes,reference):
  self.clear()
  if not bounds or len(boxes)!=2 or not reference or len(reference)!=2 or not all(reference):return False
  _,w,h,dpi=bounds
  x,y,a,b=boxes[0];i,j,k,l=boxes[1]
  if not(x+a<=i or i+k<=x or y+b<=j or j+l<=y):return False
  if any(not(0<=xx<xx+ww<=w and h*.8<=yy<yy+hh<=h and hh<=h*.1) for xx,yy,ww,hh in boxes):return False
  if reference[0][1]<12 or reference[1][2]<20 or reference[0][0]==reference[1][0]:return False
  self.bounds=bounds;self.reference=tuple(reference);self.boxes=tuple(boxes)
  return True
 def evaluate(self,frame,bounds,now):
  if not self.reference or bounds!=self.bounds or not frame or tuple(frame)!=self.reference:return self.reset()
  if self.last is None or now-self.last>.25 or now<=self.last:
   self.reset();self.start=now
  self.last=now;self.hits+=1
  return self.hits>=5 and now-self.start>=.6
 def check(self,enabled):
  if not enabled:
   self.clear();return False
  if not self.reference:return False
  try:
   state=window()
   if state!=self.bounds:return self.reset()
   start=monotonic()
   found=sample(self.boxes,state,fingerprint)
   now=monotonic()
   if now-start>.08 or window()!=state:return self.reset()
   return self.evaluate(found,state,now)
  except Exception:return self.reset()
