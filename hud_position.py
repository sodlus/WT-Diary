import json, tkinter as tk, ctypes as c
from tkinter import messagebox

def read(path):
 try:
  v=json.loads(path.read_text('utf8'))
  if isinstance(v,dict):v=v.get('pos')
  if isinstance(v,list) and len(v)==2 and all(type(n) in (float,int) and 0<=n<=1 for n in v):return tuple(v)
 except (OSError,ValueError):pass
 return None

def offset(w,h,pos,style=None):
 k=max(.65,min(w/2560,h/1440))*(style or DEFAULT)['size']
 a,b=round(88*len((style or DEFAULT)['items'])*k),round(66*k)
 if pos is None:return w-a-round(w/160),round(h/20),a,b
 return round((w-a)*pos[0]),round((h-b)*pos[1]),a,b


import re,sys
from pathlib import Path
from tkinter import filedialog,colorchooser
LABELS=('K/D','K/B','Бои','Убийства','Смерти')
DEFAULT=dict(always=False,crop_y=.5,picture="",transparency=0,size=1.0,items=list(range(5)),font='Segoe UI',layout='solid',edge=0,clear=False,radius=0,accent='#70e1cc',fg='#eff6ff',bg='#0f1721',line='#467489')
def settings(path):
 st=DEFAULT.copy();shot=''
 try:
  cfg=json.loads(path.read_text('utf8'))
  if isinstance(cfg,dict):
   shot=cfg.get('shot','')
   v=cfg.get('style',{})
   if isinstance(v,dict):
    for k in ('bg','fg','accent','line','labels','values','kd'):
     if re.fullmatch('#[a-fA-F0-9]{6}',str(v.get(k))):st[k]=v[k]
    for k,options in [('size',(.85,1.0,1.2)),('font',('Segoe UI','Arial','Consolas')),('layout',('solid','split','tiles')),('edge',range(6)),('clear',(False,True)),('radius',(0,6,12,20,30))]:
     if type(v.get(k)) is type(st[k]) and v[k] in options:st[k]=v[k]
    if type(v.get('size')) in (int,float) and .8<=v['size']<=2.5:st['size']=float(v['size'])
    st['always']=v.get('always') is True
    if type(v.get('crop_y')) in (int,float) and 0<=v['crop_y']<=1:st['crop_y']=float(v['crop_y'])
    if isinstance(v.get('picture'),str):st['picture']=v['picture']
    st['transparency']=100 if st['clear'] else 0
    for key,limit in [('transparency',100),('edge',6),('radius',120)]:
     if type(v.get(key))==int and 0<=v[key]<=limit:st[key]=v[key]
    ids=v.get('items')
    if isinstance(ids,list):st['items']=[i for i in range(5) if i in ids] or DEFAULT['items']
 except (ValueError,OSError):pass
 return st,shot if isinstance(shot,str) else ''


import time
from hangar_hud import Panel,u,ptr,wt
BG='#0d1117';FG='#f5f5f3';MINT='#ffb844';CARD='#171d24';DIM='#c2c9d0'
def capture(state,controls):
 from hangar_anchors import sample,window
 hwnd,w,h,_=state
 try:
  origin=wt.POINT()
  if not u.ClientToScreen(ptr(hwnd),c.byref(origin)) or w*h>34000000:return None
  grab=controls.stream.sample if controls.stream else sample
  result=grab([(0,0,w,h)],state,lambda data,a,b:bytes(data),editor=True)
  if not result or window()!=state:return None
  raw=result[0];probe=raw[1::4092]
  if not probe or max(probe)-min(probe)<15:return None
  return origin.x,origin.y,w,h,raw
 except Exception:return None

def primary_frame(w,h):
 if not 0<w*h<=34000000:return None
 api=c.WinDLL('user32');g=c.WinDLL('gdi32')
 for f in (api.GetDC,g.CreateCompatibleDC,g.CreateCompatibleBitmap,g.SelectObject):f.restype=ptr
 dc=mem=bmp=old=None
 try:
  c.windll.dwmapi.DwmFlush()
  dc=api.GetDC(None)
  if not dc:return None
  mem=g.CreateCompatibleDC(ptr(dc));bmp=g.CreateCompatibleBitmap(ptr(dc),w,h)
  if not mem or not bmp:return None
  old=g.SelectObject(ptr(mem),ptr(bmp))
  if not old or not g.BitBlt(ptr(mem),0,0,w,h,ptr(dc),0,0,0x00CC0020):return None
  g.SelectObject(ptr(mem),ptr(old));old=None
  info=(c.c_int*12)(40,w,-h,2097153)
  data=c.create_string_buffer(w*h*4)
  if g.GetDIBits(ptr(mem),ptr(bmp),0,h,data,info,0)!=h:return None
  return data.raw if any(data.raw[1::4092]) else None
 finally:
  if old:g.SelectObject(ptr(mem),ptr(old))
  if bmp:g.DeleteObject(ptr(bmp))
  if mem:g.DeleteDC(ptr(mem))
  if dc:api.ReleaseDC(None,ptr(dc))

def photo(frame,W,H):
 from __main__ import gd,draw_scene,ok
 _,_,w,h,raw=frame
 if (w,h)!=(W,H):
  bitmap=ptr()
  try:
   ok(gd.GdipCreateBitmapFromScan0(w,h,w*4,0x22009,c.c_char_p(raw),c.byref(bitmap)))
   raw=draw_scene(bitmap,W,H,(0,0,w,h))
  finally:
   if bitmap:gd.GdipDisposeImage(bitmap)
 rgb=bytearray(W*H*3)
 for i in range(3):rgb[i::3]=raw[2-i::4]
 return tk.PhotoImage(data=f'P6 {W} {H} 255\n'.encode()+rgb,format='PPM')

def btn(parent,text,fn,primary=False):
 return tk.Button(parent,text=text,command=fn,highlightthickness=0,overrelief='flat',bg=MINT if primary else '#2a323c',fg=BG if primary else FG,activebackground='#624b2d',activeforeground='white',relief='flat',bd=0,padx=9,pady=7,font=('Segoe UI',-13,'bold'),cursor='hand2')

def edit(owner):
 if getattr(owner,'editor',None):return
 owner.editor=Editor(owner)
 owner.editor.offline()

class Editor:
 def __init__(self,o):
  self.o=o;self.root=o.root;self.st=o.style.copy();self.pos=o.position
  self.frame=self.pending=self.stage=self.panel=self.temp=None
  self.state=self.root.state();self.controls=[]
 def change(self,k,v):
  if k=='items':
   v=sorted(set(self.st[k])^{v})
   if not v:return
  self.st[k]=v
  if k=='transparency':self.st['clear']=v==100
  self.draw()
  self.bar.update_idletasks()
  self.reposition()
 def draw(self):
  for b,k,v in self.controls:
   on=v in self.st[k] if k=='items' else v==(min(3,self.st[k]) if k=='edge' else self.st[k])
   b.config(bg=MINT if on else '#2a323c',fg=BG if on else FG,activebackground='#ffd080' if on else '#4b4438',activeforeground=BG if on else FG)
  self.scope_switch.delete('all')
  on=self.st['always']
  self.scope_switch.create_line(10,10,29,10,width=18,capstyle='round',fill=MINT if on else '#526172')
  knob=29 if on else 10
  self.scope_switch.create_oval(knob-6,4,knob+6,16,fill=BG if on else FG,outline='')
  if self.st['picture']:self.cropbox.grid()
  else:self.cropbox.grid_remove()
  self.colors['bg'].config(text='Цвет' if self.st['picture'] else '✓ Цвет')
  self.file.config(text='✓ Картинка' if self.st['picture'] else 'Картинка')
  for k,b in self.colors.items():
   color=self.st.get(k,self.st['accent' if k=='kd' else 'fg'])
   b.config(bg=color,fg='white' if sum(bytes.fromhex(color[1:]))<390 else '#101318')
 def dialog(self,key):
  self.busy=True
  try:
   if key=='picture':
    path=filedialog.askopenfilename(parent=self.stage,title='Фон HUD · до 16 МБ и 20 Мп',filetypes=[('Изображения','*.jpg *.jpeg *.png *.bmp')])
    if not path:return
    from hangar_hud import load_art
    from __main__ import gd
    try:
     src,_,_=load_art(path);gd.GdipDisposeImage(src)
    except Exception:
     messagebox.showwarning('Фон HUD','Нужен локальный PNG, JPEG или BMP до 16 МБ, 20 Мп и 8192 пикселей по стороне.',parent=self.stage);return
    self.panel.artpath=None;self.panel.last=None
    self.change(key,path)
   else:
    value=colorchooser.askcolor(self.st.get(key,self.st['accent' if key=='kd' else 'fg']),parent=self.stage)[1]
    if value:
     if key=='bg':self.st['picture']=''
     self.change(key,value)
  finally:
   if self.stage:self.stage.lift();self.stage.focus_force();self.stage.after(300,lambda:setattr(self,'busy',False))
 def dispose(self):
  self.reposition=None
  self.cancel()
  if self.panel:self.panel.close();self.panel=None
  if self.stage:
   for widget in self.stage.winfo_children():
    if hasattr(widget,"pic"):widget.pic=None
   self.stage.destroy();self.stage=None
  if getattr(self,'ctx',None):u.SetThreadDpiAwarenessContext(ptr(self.ctx));self.ctx=None
  self.frame=None;self.ticket=[];self.controls=[];self.o.editor=None
  self.reposition=None
 def leave(self):self.finish(False)
 def cancel(self):
  if self.pending:self.root.after_cancel(self.pending);self.pending=None
  if self.temp:
   if self.temp.request is self.ticket:self.temp.request=None
   if self.temp is not self.o.monitor:self.temp.close()
   self.temp=None
 def offline(self):
  self.root.withdraw()
  try:
   if not getattr(self,"ctx",None) and hasattr(u,'SetThreadDpiAwarenessContext'):
    u.SetThreadDpiAwarenessContext.restype=ptr
    self.ctx=u.SetThreadDpiAwarenessContext(ptr(-4))
   self.root.update_idletasks()
   w,h=u.GetSystemMetrics(0),u.GetSystemMetrics(1)
   try:self.frame=(0,0,w,h,primary_frame(w,h))
   except (OSError,MemoryError,ValueError,AttributeError):self.frame=(0,0,w,h,None)
   self.desktop=True
   self.position()
  except Exception:
   self.finish(False)
   raise
 def snapshot(self):
  self.busy=True;self.reposition=None
  self.panel.close();self.panel=None
  for widget in self.stage.winfo_children():
   if hasattr(widget,'pic'):
    widget.delete('all');widget.pic=None
  self.stage.withdraw();self.stage.destroy();self.stage=None
  self.controls=[];self.frame=None
  self.offline()
 def save(self):
  try:
   p=self.o.posfile;tmp=p.with_suffix('.tmp')
   tmp.write_text(json.dumps(dict(pos=self.pos,style=self.st)),encoding='utf8');tmp.replace(p)
  except OSError:return False
  self.o.position=self.pos;self.o.style=self.st.copy()
  if self.o.monitor:self.o.monitor.position=self.pos;self.o.monitor.style=self.o.style
  return True
 def restore(self):
  self.root.deiconify()
  if self.state=='zoomed':self.root.state('zoomed')
  self.root.lift();self.root.focus_set()
 def position(self):
  X,Y,w,h,_=self.frame
  self.original=self.pos;self.original_size=self.st["size"]
  d=self.stage=tk.Toplevel(self.root);d.withdraw()
  neutral=self.frame[4] is None or getattr(self,"desktop",False)
  if neutral and (w,h)==(u.GetSystemMetrics(0),u.GetSystemMetrics(1)):
   d.title('WT Diary · Редактор HUD');d.attributes('-fullscreen',True)
  else:d.overrideredirect(True)
  d.geometry(f'{w}x{h}+{X}+{Y}')
  cv=tk.Canvas(d,highlightthickness=0,bg=BG);cv.pack(fill='both',expand=True)
  if self.frame[4] is not None:
   cv.pic=photo(self.frame,w,h);cv.create_image(0,0,image=cv.pic,anchor='nw')
  else:
   cv.configure(bg='#182028')
   step=max(48,w//26)
   for x in range(w//2%step,w,step):cv.create_line(x,0,x,h,fill='#222d37')
   for y in range(h//2%step,h,step):cv.create_line(0,y,w,y,fill='#222d37')
   cv.create_text(w//2,h//2-24,text=f'WT DIARY    /    {w} × {h}',fill='#81909e',font=('Bahnschrift',-15,'bold'))
  vals=self.o.metrics() or ('—',)*5
  self.panel=Panel(w,h,self.st);self.panel.paint(vals)
  self.frame=None
  bar=self.bar=tk.Frame(d,bg=CARD,padx=14,pady=10,highlightthickness=1,highlightbackground='#756043')
  head=tk.Frame(bar,bg=CARD)
  head.grid(row=0,column=0,columnspan=3,sticky='ew',padx=6,pady=(0,6))
  tk.Frame(head,bg=MINT,width=3,height=19).pack(side='left')
  tk.Label(head,text='РЕДАКТОР HUD',font=('Bahnschrift',-18,'bold'),bg=CARD,fg=FG).pack(side='left',padx=9)
  tk.Frame(head,height=1,bg='#454341').pack(side='left',fill='x',expand=True)
  tk.Label(head,text='WT  DIARY',font=('Bahnschrift',-12,'bold'),bg=CARD,fg=MINT).pack(side='right',padx=(10,0))
  def row(title,key):
   i=['items','font','paint','alpha','edge','radius'].index(key)
   box=tk.Frame(bar,bg=CARD);box.grid(row=1+i//2,column=i%2,sticky='ew',padx=6,pady=3)
   tk.Label(box,text=title.upper(),bg=CARD,fg=DIM,font=('Bahnschrift',-13,'bold')).pack(anchor='w')
   f=tk.Frame(box,bg=CARD);f.pack(fill='x');return f
  for k,title,opts in [('items','Показатели',enumerate(LABELS)),('font','Шрифт',[(v,v) for v in ('Segoe UI','Arial','Consolas')])]:
   f=row(title,k)
   for v,t in opts:
    b=btn(f,t,lambda k=k,v=v:self.change(k,v));b.pack(side='left',expand=True,fill='x',padx=1)
    if k=='font':b.config(font=(v,-13,'bold'))
    self.controls.append((b,k,v))
  scope=tk.Frame(bar,bg=CARD)
  scope.grid(row=1,column=2,sticky='ew',padx=6,pady=3)
  sh=tk.Frame(scope,bg=CARD);sh.pack(fill='x')
  tk.Label(sh,text='ПОКАЗ HUD',bg=CARD,fg=DIM,font=('Bahnschrift',-13,'bold')).pack(side='left')
  self.scope_switch=tk.Canvas(sh,width=40,height=21,bg=CARD,highlightthickness=0,cursor='hand2')
  self.scope_switch.pack(side='right')
  self.scope_switch.bind('<Button-1>',lambda e:self.change('always',not self.st['always']))
  choices=tk.Frame(scope,bg=CARD);choices.pack(fill='x')
  for v,title in [(False,'Только в ангаре'),(True,'Всегда при открытой игре')]:
   b=btn(choices,title,lambda v=v:self.change('always',v))
   b.pack(side='left',expand=True,fill='x',padx=1)
   self.controls.append((b,'always',v))
  self.colors={};self.busy=False
  paint=row('Фон','paint')
  self.colors['bg']=btn(paint,'Цвет',lambda:self.dialog('bg'))
  self.colors['bg'].pack(side='left',expand=True,fill='x')
  self.file=btn(paint,'Картинка',lambda:self.dialog('picture'));self.file.pack(side='left',expand=True,fill='x',padx=3)
  self.reposition=None;self.fields={};self.inputs={}
  self.cropbox=tk.Frame(bar,bg=CARD)
  self.cropbox.grid(row=3,column=2,sticky='ew',padx=6,pady=3)
  palette=row('Цвет текста','paint')
  palette.master.grid(row=2,column=2)
  for key,title in [('labels','Подписи'),('values','Значения'),('kd','K/D')]:
   b=self.colors[key]=btn(palette,title,lambda k=key:self.dialog(k))
   b.pack(side='left',fill='x',expand=True,padx=2)
  tk.Label(self.cropbox,text='Кадрирование по высоте',font=('Bahnschrift',-13,'bold'),bg=CARD,fg=DIM).pack(anchor='w')
  self.slider=tk.Scale(self.cropbox,from_=0,to=100,orient='horizontal',length=192,showvalue=False,bg=CARD,fg=FG,troughcolor='#0e1319',activebackground=MINT,highlightthickness=0,bd=0,sliderlength=16)
  self.slider.set(round(100*self.st['crop_y']));self.slider.pack(fill='x',pady=4)
  crop=tk.StringVar(value=str(round(self.st['crop_y']*100)))
  self.cropentry=tk.Entry(self.cropbox,textvariable=crop,width=4,justify='center',bg=BG,fg=FG,insertbackground=FG,highlightbackground='#454e57',highlightcolor=MINT,highlightthickness=1,relief='flat',bd=3)
  self.cropentry.pack(side='right')
  def crop_update(*args):
   v=crop.get()
   valid=v.isascii() and v.isdigit() and len(v)<=3 and int(v)<=100
   self.cropentry.configure(fg=FG if valid or not v else '#ff9988')
   if valid and self.reposition:
    self.slider.set(int(v))
    if self.st['crop_y']!=int(v)/100:self.change('crop_y',int(v)/100)
  crop.trace_add('write',crop_update)
  self.cropentry.bind('<FocusOut>',lambda e:crop.set(str(round(self.st['crop_y']*100))))
  self.slider.config(command=lambda v:crop.set(str(int(float(v)))) if self.reposition and round(self.st['crop_y']*100)!=int(float(v)) else None)
  self.hint=tk.Label(self.cropbox,font=('Segoe UI',-12),fg=DIM,bg=CARD);self.hint.pack()
  def pixels(title,k,limit):
   f=row(title,'alpha' if k=='transparency' else k)
   var=tk.StringVar(value=str(self.st[k]));self.fields[k]=var
   spin=tk.Entry(f,justify='center',width=6,textvariable=var,font=('Segoe UI',-14),bg='#0e1319',fg=FG,insertbackground=FG,highlightbackground='#454e57',highlightcolor=MINT,highlightthickness=1,relief='flat',bd=5)
   spin.pack(side='left');self.inputs[k]=spin
   tk.Label(f,text='%' if k=='transparency' else 'пикс.',bg=CARD,fg=DIM,font=('Segoe UI',-12)).pack(side='left',padx=5)
   def update(*_):
    v=var.get()
    valid=v.isascii() and v.isdigit() and len(v)<=3 and int(v)<=limit
    spin.config(fg=FG if valid or not v else '#ffa59c')
    if valid and self.reposition and int(v)!=self.st[k]:self.change(k,int(v))
   var.trace_add('write',update)
   def normalize(e):
    if self.reposition:var.set(str(self.st[k]))
   spin.bind('<FocusOut>',normalize);spin.bind('<Return>',normalize)
   return f
  pixels('Прозрачность фона · 0–100','transparency',100)
  f=pixels('Обводка · 0–6','edge',6)
  self.colors['line']=btn(f,'◈  Цвет рамки',lambda:self.dialog('line'));self.colors['line'].pack(side='right')
  pixels('Радиус углов · 0–120','radius',120)
  actions=tk.Frame(bar,bg=CARD);actions.grid(row=4,column=0,columnspan=3,sticky='ew',pady=(10,0),padx=5)
  tk.Label(actions,text='Центр — движение  ·  Край — размер',font=('Segoe UI',-12),fg=DIM,bg=CARD).pack(side='left')
  btn(actions,'Новый снимок',self.snapshot).pack(side='left',padx=12)
  btn(actions,'✓  Сохранить',lambda:self.finish(True),True).pack(side='right')
  btn(actions,'Отмена  ·  Esc',lambda:self.finish(False)).pack(side='right',padx=6)
  self.warning=cv.create_text(w//2,50,text='Картинка недоступна · используется цвет',font=('Segoe UI',-15,'bold'),fill='#ffd497',state='hidden')
  self.draw()
  d.update_idletasks()
  def place():
   x,y,a,b=offset(w,h,self.pos,self.st)
   if self.panel.style!=self.st or self.panel.last is None:
    if any(self.panel.style.get(k)!=self.st.get(k) for k in ('bg','line','labels','values','kd')):
     self.panel.close();self.panel=Panel(w,h,self.st)
    self.panel.style=self.st.copy()
    self.panel.scale=max(.65,min(w/2560,h/1440))*self.st['size']
    self.panel.width=a;self.panel.height=b;self.panel.last=None
    self.panel.paint(vals)
   if self.st['picture']:
    art=self.panel.art
    enabled=bool(art and not self.panel.art_error and art[2]*a>art[1]*b)
    self.cropentry.config(state='normal' if enabled else 'disabled')
    self.slider.config(state='normal' if enabled else 'disabled')
    self.hint.config(text='Верх       Центр       Низ' if enabled else 'Файл недоступен' if self.panel.art_error else 'Вся высота видна')
   cv.itemconfigure(self.warning,state='normal' if self.panel.art_error else 'hidden')
   if not getattr(self,'hidden_preview',False):self.panel.show(X+x+a+self.panel.dx,Y+y-self.panel.dy)
   bh=bar.winfo_reqheight()
   top=getattr(self,'top',False)
   if top and y<bh+28:top=False
   elif not top and y+b>h-bh-28:top=True
   self.top=top
   bar.place(relx=.5,anchor='n',y=12 if top else h-bh-12)
  self.reposition=place
  base=max(.65,min(w/2560,h/1440))
  cv.grip=None
  def hit(e):
   x,y,a,b=offset(w,h,self.pos,self.st)
   r=min(b//4,max(6,round(base*9)))
   if not (x-r<=e.x<=x+a+r and y-r<=e.y<=y+b+r):return None
   return (-1 if e.x<=x+r else 1 if e.x>=x+a-r else 0,-1 if e.y<=y+r else 1 if e.y>=y+b-r else 0)
  def hover(e):
   mode=hit(e)
   if mode is None:cursor='arrow'
   else:
    i,j=mode
    cursor='size_nw_se' if i*j>0 else 'size_ne_sw' if i*j<0 else 'size_we' if i else 'size_ns' if j else 'fleur'
   if cv['cursor']!=cursor:cv.config(cursor=cursor)
  def press(e):
   hover(e);mode=hit(e)
   if mode is not None:cv.grip=(mode,e.x,e.y,offset(w,h,self.pos,self.st),self.st['size'])
  def drag(e):
   if not cv.grip:return
   (i,j),sx,sy,(x,y,a,b),size=cv.grip
   dx,dy=e.x-sx,e.y-sy
   if i or j:
    factor=1+(dx*i*a+dy*j*b)/((i*a)**2+(j*b)**2)
    mw=w-x if i>0 else x+a if i<0 else w
    mh=h-y if j>0 else y+b if j<0 else h
    limit=min(2.5,mw/(base*88*len(self.st['items'])),mh/(base*66))
    self.st['size']=max(.8,min(limit,size*factor))
    _,_,A,B=offset(w,h,None,self.st)
    x+=(a-A)*(1-i)/2;y+=(b-B)*(1-j)/2
    a,b=A,B
   else:x+=dx;y+=dy
   self.pos=tuple(max(0,min(1,v)) for v in (x/max(1,w-a),y/max(1,h-b)))
   place()
  def release(e):
   cv.grip=None;hover(e)
  cv.bind('<Motion>',hover);cv.bind('<Button-1>',press);cv.bind('<B1-Motion>',drag);cv.bind('<ButtonRelease-1>',release)
  d.bind('<Escape>',lambda e:self.finish(False));d.protocol('WM_DELETE_WINDOW',lambda:self.finish(False))
  self.hidden_preview=False
  d.deiconify();d.lift();d.update_idletasks();d.focus_force();place()
  self.hidden_preview=False
  def guard():
   if self.stage!=d:return
   if u.GetForegroundWindow()!=u.GetAncestor(ptr(d.winfo_id()),2):
    if not self.busy and not neutral:self.finish(False);return
    self.panel.hide();self.hidden_preview=True
   elif self.hidden_preview:
    self.hidden_preview=False;place()
   d.after(100,guard)
  d.after(150,guard)
 def finish(self,commit):
  if self.o.editor is not self:return
  failed=commit and not self.save()
  self.dispose();self.restore()
  if failed:messagebox.showerror('Редактор HUD','Не удалось сохранить изменения.',parent=self.root)
