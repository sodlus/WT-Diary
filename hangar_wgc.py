"""Opt-in window-only Windows Graphics Capture. No retained images."""
import threading,time,ctypes as c
from ctypes import wintypes as wt
from hangar_anchors import window,u,ptr

_dpi=getattr(u,'SetThreadDpiAwarenessContext',None)
if _dpi:
 _dpi.argtypes=[ptr];_dpi.restype=ptr

def crop(frame,w,h,state,boxes,consume,editor=False):
 hwnd,W,H,_=state
 dx=dy=0
 if (w,h)!=(W,H):
  rect=wt.RECT();p=wt.POINT()
  if c.windll.dwmapi.DwmGetWindowAttribute(ptr(hwnd),9,c.byref(rect),16)!=0 or not u.ClientToScreen(ptr(hwnd),c.byref(p)):raise ValueError()
  if (rect.right-rect.left,rect.bottom-rect.top)!=(w,h):raise ValueError()
  dx=p.x-rect.left;dy=p.y-rect.top
 pitch=frame.bytes_per_row
 if pitch<4*w:raise ValueError()
 raw=memoryview(frame.buffer_view()).cast('B')
 try:
  result=[]
  for x,y,a,b in boxes:
   if not (0<=x<x+a<=W and (0 if editor and (x,y,a,b)==(0,0,W,H) else H*.8)<=y<y+b<=H and 0<=dx+x<dx+x+a<=w and 0<=dy+y<dy+y+b<=h):raise ValueError()
   buf=bytearray(a*b*4)
   try:
    for i in range(b):
     start=(y+dy+i)*pitch+4*(x+dx)
     buf[i*a*4:(i+1)*a*4]=raw[start:start+a*4]
    result.append(consume(buf,a,b))
   finally:buf[:]=bytes(len(buf))
  return result
 finally:raw.release()

class Stream:
 def __init__(self,state,slow=False,cancel=None):
  self.slow=slow;self.cancel=cancel;self.interval=1000 if slow else 125;self.limited=False
  self.state=state;self.control=None;self.request=None;self.dead=False
  self.error='WGC · ожидание первого кадра'
  self.last=0;self.next=0
 def start(self):
  if self.dead or window()!=self.state:return
  try:
   from windows_capture import NativeWindowsCapture
   import sys
   self.limited=sys.getwindowsversion().build>=26100
   def begin(border):
    return NativeWindowsCapture(self.frame,self.closed,False,border,None,self.interval if self.limited else None,None,None,None,self.state[0]).start_free_threaded()
   self.border_requested=False
   if sys.getwindowsversion().build>=22000:
    try:
     self.control=begin(False)
     self.border_requested=True
     return
    except Exception as exc:
     if self.dead or window()!=self.state or isinstance(exc,PermissionError):raise
   self.control=begin(None)
  except BaseException as e:
   self.error='WGC · запуск не удался · '+type(e).__name__+' '+str(e)[:140];self.dead=True
 def closed(self):
  if not self.dead:self.error='WGC · окно или сеанс закрыт'
  self.dead=True
 def close(self):
  self.dead=True;self.request=None
  ctrl=self.control;self.control=None
  if ctrl:
   try:ctrl.stop()
   except BaseException:pass
 def frame(self,frame,n,w,h,stop,stamp):
  previous=_dpi(ptr(-4)) if _dpi else None
  try:
   if self.dead:stop[0]=True;return
   current=window()
   if current!=self.state:
    self.dead=True;stop[0]=True
    self.error='WGC · '+('игра потеряла фокус или свёрнута' if not current else 'сменилось окно игры' if current[0]!=self.state[0] else f'размер или DPI изменились до {current[1]}×{current[2]} · {current[3]} DPI')
    return
   req=self.request
   if req is None or stamp<=self.last:return
   self.last=stamp
   boxes,consume,event,out,editor=req
   values=crop(frame,w,h,self.state,boxes,consume,editor)
   if self.request is req and window()==self.state:
    self.request=None;out.append(values);self.error='';event.set()
  except BaseException as exc:
   self.error=f'WGC · ошибка кадра {w}×{h} · {type(exc).__name__}'
   self.dead=True;stop[0]=True
  finally:
   if previous:_dpi(ptr(previous))
 def sample(self,boxes,state,consume,*,editor=False):
  if self.dead or state!=self.state or window()!=state:return None
  if self.control is None:self.start()
  if self.dead:return None
  event=threading.Event();out=[]
  self.request=(boxes,consume,event,out,editor)
  deadline=time.monotonic()+(1.15 if self.slow else .19)
  while not event.wait(.02):
   if self.dead or window()!=state or time.monotonic()>=deadline or (self.cancel and self.cancel.is_set()):break
  self.request=None
  if not out:
   if not self.dead:self.error='WGC · нет свежего кадра'
   return None
  return out[0] if not self.dead and window()==state else None
