import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
u=c.WinDLL('user32')
notify=c.windll.shell32.Shell_NotifyIconW
P=c.c_void_p
L=c.c_ssize_t
proc=c.WINFUNCTYPE(L,P,w.UINT,w.WPARAM,w.LPARAM)
class Icon(c.Structure):
 _fields_=[('size',w.DWORD),('hwnd',P),('id',w.UINT),('flags',w.UINT),('msg',w.UINT),('icon',P),('tip',c.c_wchar*128),('state',w.DWORD),('mask',w.DWORD),('info',c.c_wchar*256),('timeout',w.UINT),('title',c.c_wchar*64),('kind',w.DWORD)]
for f in (u.CreateWindowExW,u.LoadImageW,u.SetWindowLongPtrW,u.CallWindowProcW):f.restype=L
class Tray:
 def __init__(self,root):
  self.root=root
  self.active=False
  self.pending=False
  self.timer=None
  self.h=P(u.CreateWindowExW(0,'STATIC','WT Diary tray',0x80000000,0,0,0,0,None,None,None,None))
  self.icon=P(u.LoadImageW(None,str(Path(__file__).with_name('WTDiary.ico')),1,0,0,0x50))
  self.data=Icon(c.sizeof(Icon),self.h,1,7,0x8041,self.icon,'WT Diary · Открыть')
  self.restart=u.RegisterWindowMessageW('TaskbarCreated')
  self.cb=proc(self.handle)
  self.old=P(u.SetWindowLongPtrW(self.h,-4,self.cb)) if self.h else None
 def handle(self,h,m,a,b):
  if self.active and ((m==self.data.msg and b in (0x202,0x205)) or m==self.restart):
   self.pending=True
   return 0
  return u.CallWindowProcW(self.old,P(h),m,w.WPARAM(a),w.LPARAM(b))
 def hide(self):
  if self.active:return
  if not self.old or not self.icon or not notify(0,c.byref(self.data)):
   self.root.deiconify()
   from tkinter.messagebox import showerror
   showerror('WT Diary','Windows не удалось добавить значок в трей.',parent=self.root)
   return
  self.active=True
  self.zoom=self.root.state()=='zoomed'
  self.pending=False
  self.root.withdraw()
  self.timer=self.root.after(50,self.poll)
 def poll(self):
  self.timer=None
  if not self.active:return
  if self.pending:
   self.pending=False
   self.restore()
  else:self.timer=self.root.after(50,self.poll)
 def remove(self):
  if self.active:notify(2,c.byref(self.data))
  self.active=False
 def restore(self):
  if not self.active:return
  self.root.deiconify()
  if self.zoom:self.root.state('zoomed')
  self.root.lift()
  self.root.focus_force()
  self.remove()
 def close(self):
  if self.timer:self.root.after_cancel(self.timer)
  self.remove()
  if self.old:u.SetWindowLongPtrW(self.h,-4,self.old)
  if self.h:u.DestroyWindow(self.h)
  if self.icon:u.DestroyIcon(self.icon)
