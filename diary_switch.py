import tkinter as tk,sys,winreg,time
from pathlib import Path
from tkinter import messagebox
KEY=r'Software\Microsoft\Windows\CurrentVersion\Run'
NAME='WT Diary'
def command():
 exe=Path(sys.executable)
 if getattr(sys,'frozen',False):return f'"{exe}" --tray'
 return f'"{exe.with_name("pythonw.exe")}" "{Path(__file__).with_name("diary.py")}" --tray'
def current():
 try:
  with winreg.OpenKey(winreg.HKEY_CURRENT_USER,KEY) as key:return winreg.QueryValueEx(key,NAME)[0]
 except FileNotFoundError:return None
def register(on):
 old=current()
 if old and not old.endswith('" --tray'):raise OSError('Конфликт имён')
 cmd=command()
 if on and len(cmd)>260:raise OSError('Слишком длинный путь')
 with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,KEY,0,winreg.KEY_SET_VALUE) as key:
  if on:winreg.SetValueEx(key,NAME,0,winreg.REG_SZ,cmd)
  elif old:winreg.DeleteValue(key,NAME)
class Switch(tk.Canvas):
 def __init__(self,parent,text,var,callback,font):
  self.s=parent.density
  super().__init__(parent,width=1,height=round(32*self.s),bg=parent['bg'],highlightthickness=0,cursor='hand2',takefocus=True)
  self.var=var;self.fn=callback;self.pos=float(var.get());self.job=None
  self.caption=self.create_text(3,0,text=text,anchor='w',font=(font,-round(13*self.s),'bold'),fill='#f4f2eb')
  self.bar=self.create_polygon(0,0,1,0,1,1,fill='',outline='')
  self.dot=self.create_oval(0,0,1,1,outline='')
  self.barline=self.create_line(0,0,0,0,capstyle='round')
  self.tag=self.create_text(0,0,font=('Segoe UI',-round(9*self.s),'bold'))
  self.tag_raise(self.dot)
  self.bind('<Configure>',self.draw)
  for event in ('<Button-1>','<space>','<Return>'):self.bind(event,self.flip)
  for event in ('<FocusIn>','<Enter>'):self.bind(event,lambda e:self.itemconfigure(self.caption,fill='#ffbc47'))
  for event in ('<FocusOut>','<Leave>'):self.bind(event,lambda e:self.itemconfigure(self.caption,fill='#f4f2eb'))
 def draw(self,*_):
  p=lambda x:round(x*self.s)
  y=self.winfo_height()//2;x=self.winfo_width()-p(3)
  from diary_ui import blend
  self.coords(self.caption,p(3),y)
  self.coords(self.barline,x-p(37),y,x-p(10),y)
  self.itemconfigure(self.barline,width=p(20),fill=blend('#485564','#ffb744',self.pos))
  center=x-p(37)+p(27*self.pos);r=p(7)
  self.coords(self.dot,center-r,y-r,center+r,y+r)
  self.itemconfigure(self.dot,fill=blend('#f1f5fb','#261e12',self.pos))
  on=self.pos>=.5
  self.coords(self.tag,x-p(31 if on else 16),y)
  self.itemconfigure(self.tag,text=('ON' if on else 'OFF') if self.pos<.15 or self.pos>.85 else '',fill='#261e12' if on else '#ffffff')
 def flip(self,*_):
  self.var.set(not self.var.get())
  try:self.fn()
  except OSError as e:
   self.var.set(not self.var.get());messagebox.showerror('WT Diary',str(e),parent=self);return
  if self.job:self.after_cancel(self.job)
  start=time.monotonic();a=self.pos;b=float(self.var.get())
  def step():
   t=min(1,(time.monotonic()-start)/.16)
   self.pos=a+(b-a)*(1-(1-t)**3);self.draw()
   self.job=self.after(15,step) if t<1 else None
  step()
def startup(side,rail,font):
 try:on=(current() or '').endswith('" --tray')
 except OSError:on=False
 var=tk.BooleanVar(value=on)
 return rail(Switch(side,'Автозапуск',var,lambda:register(var.get()),font),True,1)
