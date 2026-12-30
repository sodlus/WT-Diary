"""External, non-activating Windows panel. Opt-in local comparison of two static hangar controls. No hooks or input."""
import ctypes as c
from ctypes import wintypes as wt
from time import monotonic
from datetime import date
import tkinter as tk

u=c.WinDLL('user32',use_last_error=True)
g=c.WinDLL('gdi32',use_last_error=True)
ptr=c.c_void_p
for fn in [u.CreateWindowExW,u.GetForegroundWindow,g.CreateCompatibleDC,g.CreateBitmap,
           g.CreateRoundRectRgn,g.CreateFontW,g.SelectObject,g.CreateSolidBrush,u.SendMessageW]:
 fn.restype=ptr
EX=0x08000000|0x80000|0x80|0x20|8 # NOACTIVATE, LAYERED, TOOLWINDOW, TRANSPARENT, TOPMOST

def foreground():
 h=ptr(u.GetForegroundWindow())
 if not h.value or u.IsIconic(h) or not u.IsWindowVisible(h):return None
 from hud_window import identify
 if not identify(h):return None
 rect=wt.RECT();point=wt.POINT()
 if not u.GetClientRect(h,c.byref(rect)) or not u.ClientToScreen(h,c.byref(point)):return None
 if rect.right<490 or rect.bottom<180 or u.GetForegroundWindow()!=h.value:return None
 state='unknown'
 return h.value,state,point.x+rect.right,point.y

class Gate:
 def __init__(self):self.window=None;self.start=0
 def allow(self,enabled,sample,now):
  if not enabled or not sample or sample[1]!='hangar':
   self.window=None;return False
  if self.window!=sample[0]:
   self.window=sample[0];self.start=now
  return now-self.start>=.75


def load_art(path):
 from pathlib import Path
 from __main__ import gd,ok
 file=Path(path)
 if not file.is_absolute() or len(file.drive)!=2 or c.windll.kernel32.GetDriveTypeW(c.c_wchar_p(file.anchor)) not in (2,3):raise ValueError()
 if file.suffix.lower() not in ('.png','.jpg','.jpeg','.bmp') or not file.is_file() or file.stat().st_size>16*1024**2:raise ValueError()
 src=ptr()
 try:
  ok(gd.GdipLoadImageFromFile(c.c_wchar_p(str(file)),c.byref(src)))
  w,h=c.c_uint(),c.c_uint()
  ok(gd.GdipGetImageWidth(src,c.byref(w)));ok(gd.GdipGetImageHeight(src,c.byref(h)))
  if not (0<w.value<=8192 and 0<h.value<=8192 and w.value*h.value<=20000000):raise ValueError()
  return src,w.value,h.value
 except Exception:
  if src:gd.GdipDisposeImage(src)
  raise

g.CreateDIBSection.restype=ptr
g.CreateRectRgn.restype=ptr
class Panel:
 def surface(self,dc):
  # STATIC treats nonzero fourth bytes from GDI+ as alpha against its class brush.
  # Keep RGB only. Windows applies the shape and the per-layer opacity separately.
  header=(c.c_int*10)(40,self.width,-self.height,0x180001,0,0,0,0,0,0)
  bits=ptr()
  return ptr(g.CreateDIBSection(dc,header,0,c.byref(bits),None,0))
 def mask(self,radius):
  shape=(self.width,self.height,radius)
  if getattr(self,'shape',None)==shape:return
  for hwnd in (self.back,self.h):
   region=ptr(g.CreateRoundRectRgn(0,0,self.width+1,self.height+1,2*radius,2*radius) if radius else g.CreateRectRgn(0,0,self.width,self.height))
   if not region.value or not u.SetWindowRgn(hwnd,region,True):
    if region.value:g.DeleteObject(region)
    self.hide()
    raise OSError('HUD clipping unavailable')
   # On success the system owns this region.
  self.shape=shape

 def __init__(self,w=2560,h=1440,style=None):
  from hud_position import DEFAULT
  self.style=dict(DEFAULT,**(style or {}))
  self.key=next(i for i in range(0x10002,0x10010) if i not in [int.from_bytes(bytes.fromhex(self.style[k][1:]),'little') for k in ('bg','fg','accent','line','labels','values','kd') if self.style.get(k)])
  self.bounds=(w,h)
  self.scale=max(.65,min(w/2560,h/1440))*self.style['size']
  self.width=round(88*len(self.style['items'])*self.scale);self.height=round(66*self.scale)
  self.dx=round(w*16/2560);self.dy=round(h*72/1440)
  self.h=ptr(u.CreateWindowExW(EX,'STATIC','WT Diary HUD',0x8000000E,0,0,self.width,self.height,None,None,None,None))
  if not self.h.value:raise c.WinError(c.get_last_error())
  self.art=None;self.artpath=None;self.backbmp=None;self.art_error=False
  self.back=ptr(u.CreateWindowExW(EX,'STATIC','WT Diary Background',0x8000000E,0,0,self.width,self.height,None,None,None,None))
  self.bitmap=None;self.last=None
  if not self.back.value or not u.SetLayeredWindowAttributes(self.h,self.key,255,3) or u.GetWindowLongW(self.h,-20)&EX!=EX:
   self.close();raise OSError('HUD window styles unavailable')
 def paint(self,values):
  if values==self.last:return
  dc=ptr(g.CreateCompatibleDC(None))
  image=self.surface(dc)
  if not dc.value or not image.value:
   if dc.value:g.DeleteDC(dc)
   if image.value:g.DeleteObject(image)
   raise OSError('HUD canvas unavailable')
  old=ptr(g.SelectObject(dc,image))
  try:
   st=self.style;items=st['items'];n=len(items)
   def color(key):return int.from_bytes(bytes.fromhex(st[key][1:]),'little')
   def fill(left,right,inset,rgb,radius=0):
    rect=wt.RECT(left+inset,inset,right-inset,self.height-inset)
    brush=ptr(g.CreateSolidBrush(rgb))
    if radius>0:
     region=ptr(g.CreateRoundRectRgn(rect.left,rect.top,rect.right+1,rect.bottom+1,2*radius,2*radius))
     if region.value:
      g.FillRgn(dc,region,brush);g.DeleteObject(region)
    else:u.FillRect(dc,c.byref(rect),brush)
    g.DeleteObject(brush)
   radius=min(st['radius'],self.height//2)
   edge=st['edge']
   fill(0,self.width,0,self.key)
   fill(0,self.width,0,color('bg'),radius)
   path=st['picture']
   if self.artpath!=path:
    self.free_art();self.artpath=path;self.art_error=False
    if path:
     try:self.art=load_art(path)
     except Exception:self.art_error=True
   if self.art:
    from __main__ import gd,ok
    src,W,H=self.art;w,h=self.width,self.height
    scale=max(w/W,h/H);cw,ch=w/scale,h/scale
    gc=ptr();clip=ptr()
    try:
     if radius:
      clip=ptr(g.CreateRoundRectRgn(0,0,w+1,h+1,2*radius,2*radius))
      g.SelectClipRgn(dc,clip)
     ok(gd.GdipCreateFromHDC(dc,c.byref(gc)))
     if clip:ok(gd.GdipSetClipHrgn(gc,clip,0))
     ok(gd.GdipSetInterpolationMode(gc,6))
     ok(gd.GdipDrawImageRectRect(gc,src,*map(c.c_float,(0,0,w,h,(W-cw)/2,max(0,H-ch)*st["crop_y"],cw,ch)),2,None,None,None))
    except Exception:self.art_error=True
    finally:
     if gc:gd.GdipDeleteGraphics(gc)
     if clip:g.SelectClipRgn(dc,None);g.DeleteObject(clip)
   back=self.surface(dc)
   if not back.value:raise OSError()
   g.SelectObject(dc,back)
   previous=u.SendMessageW(self.back,0x172,0,image)
   if previous:g.DeleteObject(ptr(previous))
   self.backbmp=image;image=back
   u.SetLayeredWindowAttributes(self.back,self.key,round(255*(100-st['transparency'])/100),3)
   fill(0,self.width,0,self.key)
   if edge:
    fill(0,self.width,0,color('line'),radius)
    fill(0,self.width,edge,self.key,radius-edge)
   g.SetBkMode(dc,1)
   for labels,y,size in [(('K/D','K/B','Бои','Убийства','Смерти'),5,14),(values,24,25)]:
    font=ptr(g.CreateFontW(-round(size*self.scale),0,0,0,600,0,0,0,1,0,0,3,0,st['font']))
    prev=ptr(g.SelectObject(dc,font))
    for j,i in enumerate(items):
     text=labels[i]
     key='labels' if y==5 else 'kd' if i==0 else 'values'
     if not st.get(key):key='accent' if y!=5 and i<2 else 'fg'
     g.SetTextColor(dc,color(key))
     box=wt.RECT(round(j*self.width/n),round(y*self.scale),round((j+1)*self.width/n),round((y+size+10)*self.scale))
     u.DrawTextW(dc,str(text),-1,c.byref(box),1|4|32)
    g.SelectObject(dc,prev);g.DeleteObject(font)
  finally:
   g.SelectObject(dc,old);g.DeleteDC(dc)
  previous=u.SendMessageW(self.h,0x172,0,image)
  if previous:g.DeleteObject(ptr(previous))
  self.bitmap=image;self.mask(radius);self.last=values
 def free_art(self):
  if self.art:
   from __main__ import gd
   gd.GdipDisposeImage(self.art[0]);self.art=None
 def show(self,right,top):
  if not u.SetWindowPos(self.back,ptr(-1),right-self.width-self.dx,top+self.dy,self.width,self.height,0x50):
   self.hide();return
  if not u.SetWindowPos(self.h,ptr(-1),right-self.width-self.dx,top+self.dy,self.width,self.height,0x50):
   self.hide()
 def hide(self):
  if self.back.value:u.ShowWindow(self.back,0)
  if self.h.value and u.IsWindowVisible(self.h):u.ShowWindow(self.h,0)
 def close(self):
  self.free_art()
  if self.back.value:
   u.DestroyWindow(self.back);self.back=ptr()
   if self.backbmp:g.DeleteObject(self.backbmp);self.backbmp=None
  if self.h.value:
   self.hide();u.DestroyWindow(self.h);self.h=ptr()
   if self.bitmap:g.DeleteObject(self.bitmap);self.bitmap=None

import threading,json
class Monitor:
 def __init__(self,path):
  self.request=None;self.position=None;self.style=None;self.game_size=None
  self.path=path;self.snapshot="";self.outcome="";self.focus_info="";self.seen=0;self.attempts=0;self.last_issue=""
  self.detail="Пока нет измерений активного окна игры."
  self.choice=None;self.until=0;self.note="Ожидание ангара"
  self.stop=threading.Event()
  self.visible=False;self.payload=None
  self.thread=threading.Thread(target=self.run,name='WT Diary HUD',daemon=True)
 def run(self):
  from hud_check import geometry
  from time import strftime
  from hangar_match import window,load,profile
  from hangar_visual import detect
  from hangar_buttons import Controls
  panel=None;controls=None
  try:
   if hasattr(u,'SetThreadDpiAwarenessContext'):u.SetThreadDpiAwarenessContext(ptr(-4))
   reference=None;candidate=None;hits=0
   from hud_window import reason as focus_reason
   next_probe=0
   misses=0;gate=Gate();last=None;next_check=0;verified=None;count=0
   msg=wt.MSG()
   previous_direct=False
   while not self.stop.is_set():
    while u.PeekMessageW(c.byref(msg),None,0,0,1):
     u.TranslateMessage(c.byref(msg));u.DispatchMessageW(c.byref(msg))
    now=monotonic()
    state=window()
    if state:
     self.focus_info='Игра в фокусе'
     self.game_size=state[1:3];self.seen=now
    elif now>=next_probe and getattr(self,'probe',0)>now:
     next_probe=now+1
     self.focus_info=focus_reason()
     if self.focus_info.startswith(('Окно','Windows','Не удалось')):self.last_issue=self.focus_info
    data=self.payload
    direct=bool((self.style or {}).get('always') is True and self.request is None and not self.until and not getattr(self,'preview_only',False))
    if direct!=previous_direct:
     previous_direct=direct;verified=None;count=0;gate=Gate();next_check=0
     if controls:controls.close()
     if panel and self.visible:panel.hide();self.visible=False
     self.note='Ожидание игры' if direct else 'Ожидание ангара'

    if state!=last or now-next_check>.16 or not data or now-data[0]>.85 or data[1]!=date.today():
     verified=None;count=0;gate=Gate()
    if state!=last:
     next_check=0;misses=0
     if panel and self.visible:panel.hide();self.visible=False
     if controls:controls.close()
     candidate=None;hits=0
     if state:
      reference=load(self.path,state)
      file=profile(self.path,state).with_suffix('.offset.json')
      hint=None
      controls=Controls(file.with_suffix(".buttons.json"));controls.cancel=self.stop
      try:
       offset=json.loads(file.read_text('utf8'))
       if isinstance(offset,list) and len(offset)==3 and all(type(v)==int for v in offset) and abs(offset[0])<=8 and abs(offset[1])<=8 and 94<=offset[2]<=106:hint=tuple(offset)
      except (OSError,ValueError):pass
     elif self.note=='Ангар найден':self.note='Ожидание ангара'
    if self.until and now>=self.until:
     if controls:controls.close();controls.reset()
     self.until=0;self.note='Повторите настройку'
    if not data:self.note='Выберите игрока'
    last=state
    eligible=state and state[3]>0 and data and now-data[0]<=.85 and data[1]==date.today()
    if not eligible and controls:controls.close()
    checked=eligible and not direct and now>=next_check
    if state and not eligible:
     self.last_issue='Нет данных игрока' if not data else ('Не получен DPI' if not state[3] else 'Статистика не обновлялась более 850 мс')
    if checked:
     self.attempts+=1;self.last_issue=''
     was_slow=controls.slow and not self.until
     next_check=now+.125
     match=None
     controls.detail=f'{state[1]}×{state[2]} · DPI {state[3]}'
     if self.until or controls.ref:
      passed,reason=controls.evaluate(state,bool(self.until),self.choice)
      if passed:match=(0,0,100)
     else:
      match,reason=detect(state,reference,hint)
      controls.detail='GDI · автоматический режим · '+reason
      if reason=='Не видны флаги' or getattr(self,'probe',0)>now:
       _,test=controls.evaluate(state,False)
       controls.detail+='\nАвтопоиск · '+reason+' · без профиля кнопок'
       if not match and reason=='Не видны флаги':reason=test if test.startswith(('Пусто','Обе области','Нет сигнала')) else 'Настроить кнопки'
     self.detail=controls.detail
     budget=(1.25 if was_slow else .24) if controls.stream else .100
     if monotonic()-now>budget and not self.until:match=None;reason='Медленный отклик'
     if window()!=state:match=None;reason='Нет фокуса'
     if self.until:
      if self.stop.is_set() or window()!=state or monotonic()-now>budget or monotonic()>=self.until:
       controls.reset()
      elif controls.commit():
       self.until=0;reason='Кнопки настроены'
     if self.until and not controls.found and not controls.stream and reason=='Обе области пусты':self.detail+='\nПопробуйте выбрать «Да» для WGC.'
     misses=0 if match or self.until else misses+1
     controls.slow=misses>=3
     if controls.slow:next_check=now+1.
     if was_slow and match:
      next_check=monotonic();match=None;reason='Проверка ангара'
     if not self.until and match:
      hint=match;count+=1;verified=state;self.note='Ангар найден'
     else:
      verified=None;count=0;gate=Gate()
      self.note=reason
    proof=(state[0],'hangar') if eligible and verified==state else None
    if direct:
     self.note='Игра в фокусе' if eligible else ('Ожидание игры' if not state else 'Нет актуальных данных')
     self.detail='Статистика завершённых боёв за сегодня'
    allow=bool(eligible) if direct else gate.allow(True,proof,now) and count>=6
    ticket=self.request
    if direct and ticket is not None:allow=False
    if allow and ticket is not None and not ticket and not self.stop.is_set():
     if self.visible and panel:
      panel.hide();self.visible=False
     elif checked and window()==state:
      from hud_position import capture
      ticket.append(capture(state,controls))
     allow=False
    location=foreground() if allow and not getattr(self,"preview_only",False) else None
    if location and location[0]==state[0] and not self.stop.is_set():
     if panel and (panel.bounds!=state[1:3] or (self.style and self.style!=panel.style)):
      panel.close();panel=None;self.visible=False
     if not panel:panel=Panel(*state[1:3],self.style)
     panel.paint(data[2])
     if window()==state and not self.stop.is_set():
      target=(*location[2:],self.position)
      if not self.visible or self.corner!=target:
       from hud_position import offset
       w,h=panel.bounds
       x,y,a,b=offset(w,h,target[2],panel.style)
       self.corner=target;panel.show(target[0]-w+x+a+panel.dx,target[1]+y-panel.dy)
      self.visible=bool(u.IsWindowVisible(panel.h))
      if self.visible:self.detail+="\nWindows подтверждает видимость окна HUD." if "Windows подтверждает" not in self.detail else ""
      if not self.visible:self.note='Ошибка показа HUD'
     else:panel.hide();self.visible=False
    else:
     if panel:panel.hide()
     self.visible=False
    if (checked or (direct and eligible and now>=next_check)) and state==window():
     if direct:next_check=now+1;self.attempts+=1;self.last_issue=''
     try:
      stamp=strftime('%H:%M:%S')
      self.snapshot=f'\nИгра · {stamp} · {self.note}\n'+geometry(state[0],panel,self.position,self.style)+'\n'+self.detail
      if self.visible:self.outcome='Последний показ в игре по данным Windows · '+stamp
      elif not self.outcome:self.outcome='Показ панели в игре пока не подтверждён'
     except Exception:self.snapshot=self.note+'\n'+self.detail
    self.stop.wait(.025 if eligible else .15)
  except Exception as exc:
   self.note='Ошибка '+type(exc).__name__
  finally:
   if panel:panel.close()
   if controls:controls.close()
   self.visible=False
 def close(self):
  self.stop.set()
  self.thread.join(.15)

class Controller:
 def __init__(self,root,side,rail,home,metrics,font):
  self.root=root;self.metrics=metrics;self.monitor=None
  self.path=home/'hangar-hud.txt';self.timer=None
  try:on=self.path.read_text('utf-8').strip()=='1'
  except (OSError,UnicodeError):on=False
  self.enabled=tk.BooleanVar(value=on)
  from hud_check import show
  def check():
   if self.monitor:self.monitor.probe=monotonic()+60
   show(self)
  from hud_position import read,edit,settings
  self.posfile=home/'hud-position.json';self.position=read(self.posfile);self.style=settings(self.posfile)[0]
  from diary_ui import Action
  self.check=rail(Action(side,'Проверить HUD',check,font,side.density,'utility'),True,2)
  self.status=rail(tk.Label(side,bg=side['bg'],fg='#a6bdd5',font=(font,9)),True,0)
  from diary_switch import Switch,startup
  self.status.config(cursor="hand2",wraplength=round(164*side.density))
  self.status.bind("<Button-1>",self.calibrate)
  self.toggle=rail(Switch(side,'HUD в ангаре',self.enabled,self.change,font),True,1)
  self.startup=startup(side,rail,font)
  self.update()
 def calibrate(self,event=None):
  from tkinter import messagebox
  if not self.monitor or not self.enabled.get():return
  if not self.metrics():
   messagebox.showinfo('HUD','Сначала выберите игрока.',parent=self.root);return
  pick=messagebox.askyesnocancel('Диагностика и калибровка HUD',self.monitor.note+'\n'+self.monitor.detail+'\n\nОткройте главный ангар. После выбора вернитесь в игру на 5 секунд. Не входите в бой. Обе кнопки «Исследования» и «Наборы» должны быть видны.\n\nДа — Windows Graphics Capture (WGC), если GDI даёт пустые области. Windows получает кадры активного окна игры. Возможны рамка и конфликт с NVIDIA Replay. При конфликте выключите HUD.\n\nНет — обычный GDI. Отмена — оставить настройки.\n\nОбрабатываются нижние участки интерфейса. После успешной проверки сохраняются способ, координаты и признаки кнопок на этом ПК. Снимки не сохраняются.',parent=self.root)
  if pick is not None and self.monitor:
   self.stop();self.update();self.monitor.choice='WGC' if pick else 'GDI';self.monitor.until=monotonic()+20
 def change(self):
  self.stop();self.update()
  try:
   tmp=self.path.with_suffix('.tmp')
   tmp.write_text('1' if self.enabled.get() else '0',encoding='utf-8');tmp.replace(self.path)
  except OSError:self.status.config(text='Не удалось сохранить')
 def stop(self):
  if self.timer:self.root.after_cancel(self.timer);self.timer=None
  if self.monitor:self.monitor.close();self.monitor=None
 def update(self):
  self.timer=None
  if not self.enabled.get():
   self.stop();self.status.config(text='');return
  if not self.monitor:
   self.monitor=Monitor(self.path.with_name('hangar-signatures-v1.json'))
   self.monitor.position=self.position;self.monitor.style=self.style
   self.monitor.thread.start()
  try:
   day=date.today()
   values=self.metrics()
   self.monitor.payload=(monotonic(),day,values) if values else None
  except Exception:self.monitor.payload=None
  m=self.monitor
  status='HUD активен' if m.visible else (f'В ангар · {max(0,int(m.until-monotonic()))} с' if m.until else m.note)+'  ⓘ'
  if not m.thread.is_alive():status=m.note+'  ⓘ'
  if self.status['text']!=status:self.status.config(text=status)
  self.timer=self.root.after(250,self.update)
