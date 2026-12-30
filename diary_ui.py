import tkinter as tk
from time import perf_counter

def blend(a,b,t):
 return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}' for i in (1,3,5))

class Action(tk.Canvas):
 def __init__(self,parent,caption,fn,font,scale,role='tool',fill='#21272d',ink='#e1ecf8'):
  self.role=role;self.scale=scale;self.fn=fn
  self.base='#11161c' if role=='nav' else fill;self.active=False;self.level=0.;self.down=self.hover=self.focus=False
  self.opts=dict(text=caption,fg=ink,font=(font,10,'bold'),image=None,state='normal',disabledforeground='#63778d')
  self.timer=None
  w={'mode':94,'date':144,'last':148,'day':99,'cell':47,'arrow':34}.get(role,100)
  h={'utility':34,'nav':43,'mode':44,'cell':36,'arrow':35}.get(role,38)
  super().__init__(parent,width=round(w*scale),height=round(h*scale),bg=parent['bg'],highlightthickness=0,bd=0,takefocus=1,cursor='hand2')
  self.bind('<Configure>',self.paint)
  self.bind('<Enter>',lambda e:self.motion('hover',True))
  self.bind('<Leave>',lambda e:self.motion('hover',False))
  self.bind('<FocusIn>',lambda e:self.motion('focus',True))
  self.bind('<FocusOut>',lambda e:self.motion('focus',False))
  self.bind('<ButtonPress-1>',lambda e:self.motion('down',True))
  self.bind('<ButtonRelease-1>',self.release)
  for key in ('<space>','<Return>'):self.bind(key,lambda e:self.invoke())
  self.bind('<Destroy>',self.stop)
 def stop(self,e=None):
  if self.timer:self.after_cancel(self.timer);self.timer=None
 def __getitem__(self,k):
  return self.opts[k] if k in self.opts else super().__getitem__(k)
 def config(self,**kw):
  for key,val in kw.items():
   if key in self.opts:self.opts[key]=val
  if 'state' in kw:super().configure(cursor='arrow' if kw['state']=='disabled' else 'hand2',takefocus=int(kw['state']!='disabled'))
  self.paint()
 def invoke(self):
  if self.opts['state']!='disabled':return self.fn()
 def release(self,e):
  pressed=self.down;self.motion('down',False)
  if pressed and 0<=e.x<self.winfo_width() and 0<=e.y<self.winfo_height():self.invoke()
 def motion(self,key,val):
  setattr(self,key,val)
  if key=='hover' and not val:self.down=False
  self.ease()
 def ease(self):
  self.stop()
  a=self.level;b=float((self.hover or self.focus) and self.opts['state']!='disabled')
  now=perf_counter()
  def frame():
   t=min(1,(perf_counter()-now)/.145)
   self.level=a+(b-a)*(1-(1-t)**3)
   self.timer=None
   self.paint()
   if t<1 and a!=b:self.timer=self.after(15,frame)
  frame()
 def paint(self,e=None):
  w,h=self.winfo_width(),self.winfo_height()
  if w<5:return
  self.delete('all')
  if hasattr(self,'underlay'):self.underlay(self)
  opt=self.opts;off=opt['state']=='disabled';z=0 if off else self.level
  p=lambda n:round(n*self.scale)
  if self.role=='utility':
   label=opt['text'];pause=label in ('Пауза','Продолжить')
   ink=blend('#e1e7ed','#ffc261',z)
   accent=blend('#b0bdcc','#ffc261',z)
   y=h//2+int(self.down);x=p(15)
   if z or pause:
    self.create_line(p(14),y,w-p(14),y,width=p(28),capstyle='round',fill=blend('#27323e' if pause else '#181f27','#50402c',z))
   def line(*v):self.create_line(*[a+p(b) for a,b in zip([x,y]*8,v)],width=max(1,p(1.5)),fill=accent,joinstyle='round',capstyle='round')
   if pause:
    x=w//2-p(51 if label=='Продолжить' else 31)
    if label=='Пауза':line(-3,-5,-3,5);line(2,-5,2,5)
    else:line(-4,-5,4,0,-4,5,-4,-5)
   else:
    if 'HUD' in label:
     line(-7,0,-4,0,-2,-5,1,5,4,0,7,0)
     line(-7,-4,-7,-7,-3,-7);line(7,4,7,7,3,7)
    else:line(-7,-5,-2,-5,0,-3,7,-3,7,6,-7,6,-7,-5);line(-7,-1,7,-1)
    x=w-p(8);line(-2,-3,1,0,-2,3);x=p(15)
   self.create_text(x+p(14),y,text=label,fill=ink,font=(opt['font'][0],-p(13),'bold' if pause else 'normal'),anchor='w')
   return
  x=2+int(self.down);y=3-round(z*2)+int(self.down);r=w-x;b=h-2
  rad=min(p(2),h//3)
  fill=blend(self.base,'#ffd38c',.11*z+.055*self.down)
  edge=blend('#ecaa39' if self.active else '#40464c','#ffb73b',.85 if self.focus else .56*z)
  if self.role=='nav' and not self.active and not z and not self.focus:edge=fill
  if off:fill='#101b2a';edge='#1c2938'
  self.create_polygon(x+rad,y,r-rad,y,r,y,r,y+rad,r,b-rad,r,b,r-rad,b,x+rad,b,x,b,x,b-rad,x,y+rad,x,y,fill=fill,outline=edge,smooth=True,splinesteps=18)
  mid=(y+b)/2+int(self.down)
  ink=opt['disabledforeground'] if off else opt['fg']
  if self.active:
   if self.role=='nav':self.create_line(p(6),mid-p(9),p(6),mid+p(9),width=p(3),capstyle='round',fill='#ffb73b')
   else:self.create_line(w*.36,b-1,w*.64,b-1,width=2,capstyle='round',fill='#ffb73b')
  if self.role=='utility':
   accent=blend('#c6a46a','#ffbc43',max(z,float(self.focus)))
   x=p(20);m=round(mid)
   if 'HUD' in opt['text']:
    self.create_rectangle(x-p(7),m-p(5),x+p(7),m+p(4),outline=accent,width=p(1))
    self.create_line(x-p(4),m+p(7),x+p(4),m+p(7),fill=accent,width=p(1))
   elif 'Replays' in opt['text']:
    self.create_polygon(x-p(7),m-p(5),x-p(1),m-p(5),x+p(1),m-p(3),x+p(7),m-p(3),x+p(7),m+p(5),x-p(7),m+p(5),outline=accent,fill='')
   elif opt['text']=='Пауза':
    for dx in (-3,3):self.create_line(x+p(dx),m-p(6),x+p(dx),m+p(6),fill=accent,width=p(3))
   else:self.create_polygon(x-p(4),m-p(6),x+p(6),m,x-p(4),m+p(6),fill=accent)
   self.create_text(p(37),m,text=opt['text'],anchor='w',font=('Bahnschrift',10,'bold'),fill=ink)
   return
  if opt['image']:
   self.create_image(p(31) if self.role=='nav' else w/2,mid,image=opt['image'])
   if self.role!='nav':return
  if self.role=='arrow':
   self.create_line(w/2-5,mid-2,w/2,mid+3,w/2+5,mid-2,width=2,fill=ink,joinstyle='round');return
  start=p(53) if self.role=='nav' else w/2
  self.create_text(start,mid,text=opt['text'],anchor='w' if self.role=='nav' else 'center',font=opt['font'],fill=ink,tags='caption')
