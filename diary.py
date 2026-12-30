import tkinter as t, sqlite3,os,json,calendar
from tkinter import ttk,messagebox as msg,filedialog
from datetime import datetime,date,timedelta
from pathlib import Path
home=Path(os.environ['LOCALAPPDATA'])/'WTDiary'
home.mkdir(exist_ok=True)
db=sqlite3.connect(home/'diary.db')
db.execute('create table if not exists log(n text,k text,id text,stamp text,data text,primary key(n,k,id))')
db.execute('pragma synchronous=FULL')
backup_state=None
backup_error=''
def backup():
 global backup_state,backup_error
 today=date.today().isoformat()
 state=(today,db.total_changes,db.execute('pragma data_version').fetchone()[0])
 if backup_state==state:return
 try:
  if not db.execute('select 1 from log limit 1').fetchone():return
  import diary_backup
  diary_backup.save(db,home)
  backup_state=state;backup_error=''
 except Exception:
  backup_error='  •  Ошибка резервной копии'
def records(n,k):
 return [(s,i,*json.loads(z)) for s,i,z in db.execute('select stamp,id,data from log where n=? and k=? order by stamp,id',(n,k))]
def summary(rows,day,snap):
 r=[q for q in rows if q[0][:10]==str(day)]
 if not r:return None,{},'Нет записей за этот день'
 if wr:
  known=[x[1] for _,_,x,_ in r if x[1]!=None]
  total=[len(r),sum(known),sum(q[2][2] for q in r),sum(q[2][3] for q in r)]
  return total,{},'По местному времени сохранения повтора   •   При раннем выходе данные могут быть неполными'
def values(x):
 if x is None or not x[0]:return ['—']*6
 return [a if a!=None else "?" for a in x]+[f'{x[2]/a:.2f}' if a else '—' for a in (x[3] or 1,x[0])]
bg='#101419';panel='#20262c';fg='#f5f5f5';muted='#bcc1c8';mint='#ffb73b';blue='#97bce6'
import sys
start_hidden=__name__=='__main__' and '--tray' in sys.argv
root=t.Tk()
if start_hidden:root.withdraw()
root.title('WT Diary   /   Локальные повторы');root.configure(bg=bg);factor=max(1,min(1.5,root.winfo_fpixels('1i')/96,root.winfo_screenwidth()/1240,(root.winfo_screenheight()-80)/760))
root.tk.call('tk','scaling',factor*96/72)
root.geometry(f'{int(1240*factor)}x{int(760*factor)}');root.minsize(int(1080*factor),int(700*factor))
import ctypes as ct
try:root.iconbitmap(str(Path(__file__).with_name('WTDiary.ico')))
except t.TclError:pass
def title_theme(window=root):
 try:
  dwm=ct.WinDLL('dwmapi')
  hwnd=ct.c_void_p(int(window.wm_frame(),0))
  if not hwnd.value:return
  def apply(attr,value):
   color=ct.c_uint(value)
   return dwm.DwmSetWindowAttribute(hwnd,attr,ct.byref(color),4)
  if apply(20,1)!=0 and apply(19,1)!=0:return
  if apply(35,0x19100b)==0:apply(36,0xfff6ef)
 except (AttributeError,OSError,ValueError,t.TclError):pass
root.bind('<Map>',lambda e:root.after_idle(title_theme) if e.widget==root else None,add='+')
from tkinter.font import families,nametofont
navfont='Segoe UI Variable' if 'Segoe UI Variable' in families(root) else 'Segoe UI'
root.option_add('*Font',(navfont,10))
nametofont('TkDefaultFont').configure(family=navfont,size=10)
nametofont('TkHeadingFont').configure(family=navfont,size=9,weight='bold')
def row(p,fill='x',expand=False):
 f=t.Frame(p,bg=bg);f.pack(fill=fill,expand=expand,pady=4);return f
def label(p,s,color=fg,size=10):
 q=t.Label(p,text=s,bg=p['bg'],fg=color,font=(navfont,size,'bold' if size>=14 else 'normal'));q.pack(side='left',padx=6);return q
from diary_ui import Action
def button(p,s,f,hot=False):
 role='nav' if p==side and s in ('Сегодня','История','Редактор HUD') else 'mode' if p==globals().get('tabs') else 'date' if not s else 'last' if s=='Последний бой' else 'day' if 'День' in s else 'tool'
 if p==side and s in ('Папка Replays','Пауза'):role='utility'
 q=Action(p,s,f,navfont,factor,role)
 q.pack(side='left',padx=2)
 return q
def entry(p,s='',w=18):
 q=t.Entry(p,width=w,bg=panel,fg=fg,insertbackground=fg,relief='flat');q.insert(0,s);q.pack(side='left',ipady=6,padx=4);return q
px=lambda v:round(v*factor)
side=t.Canvas(root,bg='#11161c',width=px(204),bd=0,highlightthickness=0);side.pack(side='left',fill='y');side.pack_propagate(False)
workspace=t.Frame(root,bg=bg);workspace.pack(fill='both',expand=True)
main=t.Frame(workspace,bg=bg);main.pack(fill='both',expand=True,padx=px(20),pady=(0,10))
def gutters(e):
 if e.widget==workspace:
  gap=0
  if getattr(main,'gap',None)!=gap:main.gap=gap;main.pack_configure(padx=gap)
workspace.bind('<Configure>',gutters)
side.density=factor
dock='#181f27'
def dock_shape(e=None):
 side.delete('dock')
 x=px(8);y=top_switch.winfo_y()-px(8);r=side.winfo_width()-x;b=side.winfo_height()-px(8);k=px(15)
 if y<1:return
 side.create_polygon(x+k,y,r-k,y,r,y,r,y+k,r,b-k,r,b,r-k,b,x+k,b,x,b,x,b-k,x,y+k,x,y,fill=dock,outline='#414751',smooth=True,splinesteps=22,tags='dock')
def rail(q,bottom=False,gap=4):
 if bottom:
  q.pack_forget()
  q.configure(bg=dock)
  if isinstance(q,t.Label):
   q.configure(font=(navfont,-px(12)),padx=0,pady=0,bd=0,anchor='center',wraplength=px(164),takefocus=1)
   for key in ('<Return>','<space>'):q.bind(key,lambda e:q.event_generate('<Button-1>'))
  q.pack(side='bottom',fill='x',padx=px(18),pady=(0,px(15 if gap==12 else 4 if gap==9 else 0)))
  return q
 q.pack_forget();q.pack(side='bottom' if bottom else 'top',fill='x',padx=px(14),pady=gap);return q
badge=t.Canvas(side,height=px(126),bg=bg,highlightthickness=0);badge.pack(fill='x')
for j in range(126):
 a=j/125
 def c(k):return '#'+''.join('%02x'%round(v) for v in (18+(143-98*k)*(1-a),8+12*a,10+17*a))
 badge.create_line(0,px(j),px(204),px(j),fill=c(.24),width=3)
for text,y,size in [('★  WT  ★',33,32),('D I A R Y',77,23),('СТАТИСТИКА  WAR THUNDER',110,8)]:
 badge.create_text(px(102),px(y),text=text,fill='white',font=('Impact' if size>10 else navfont,size))

wrbtn=rail(button(side,'Пауза',lambda:stopwr()),True,12)
pulse=rail(label(side,'Автообновление',mint,9),True)

rail(button(side,'Папка Replays',lambda:pickfolder()),True,9)
playerbox=rail(t.Frame(side,bg=side['bg']),False,13)
portrait=t.Canvas(playerbox,width=px(42),height=px(44),bg='#242c32',highlightthickness=0);portrait.pack(side='left')
portrait.create_text(px(21),px(22),text='★',font=(navfont,20),fill=mint)
arrow=Action(playerbox,'',lambda:open_players(),navfont,factor,'arrow',panel,mint)
arrow.pack(side='right',fill='y')
nick=entry(playerbox);nick.config(font=(navfont,11,'bold'),justify='center',width=1)
nick.pack_configure(ipady=7,fill='x',expand=True)

sky=t.Canvas(workspace,bg=bg,height=px(124),highlightthickness=0);sky.pack(before=main,fill='x')
heading=sky.create_text(px(24),px(31),anchor='w',font=('Impact',24),fill=fg)
todaylabel=sky.create_text(px(196),px(31),anchor='w',fill='#f5f5f5',font=(navfont,12))

plane=[0,11,13,8,9,0,13,0,22,8,30,8,37,11,30,13,22,13,13,21,9,21,13,13,0,15,3,12]
tank=[0,11,5,8,8,8,11,3,21,3,24,6,37,6,37,8,24,8,31,11,32,14,27,19,5,19]
def wallpaper(k):
 if k in ('formation','heavy_cavalry','spectre_35'):return Path(__file__).parent/'wallpapers'/(k+'.jpg')
 if k=='all':
  combo=Path(__file__).parent/'wallpapers'/'anniversary.jpg'
  if combo.is_file():return combo
 for folder in (home/'personal-art',Path(__file__).parent/'wallpapers'):
  for name in ('uhd-'+k+'.jpg','wide-'+k+'.png'):
   path=folder/name
   if path.is_file():return path
art={k for k in ('all','planes','tanks') if wallpaper(k)}
from functools import lru_cache
import ctypes as ct,struct,zlib
# Windows GDI+ scales the visible region into a Tk surface.
gd=ct.WinDLL('gdiplus')
ptr=ct.c_void_p
token=ptr()
startup=(ct.c_size_t*4)(1)
if gd.GdiplusStartup(ct.byref(token),ct.byref(startup),None):art.clear()
def ok(status):
 if status:raise OSError(status)
@lru_cache(maxsize=6)
def original(kind):
 src=ptr()
 path=wallpaper(kind)
 ok(gd.GdipLoadImageFromFile(ct.c_wchar_p(str(path)),ct.byref(src)))
 w,h=ct.c_uint(),ct.c_uint()
 ok(gd.GdipGetImageWidth(src,ct.byref(w)))
 ok(gd.GdipGetImageHeight(src,ct.byref(h)))
 return src,w.value,h.value
def draw_scene(src,w,h,rect,quality=7):
 bitmap=ptr();graphics=ptr()
 try:
  pixels=ct.create_string_buffer(w*h*4)
  ok(gd.GdipCreateBitmapFromScan0(w,h,w*4,0x26200A,pixels,ct.byref(bitmap)))
  ok(gd.GdipGetImageGraphicsContext(bitmap,ct.byref(graphics)))
  ok(gd.GdipSetInterpolationMode(graphics,quality))
  coords=map(ct.c_float,(0,0,w,h,*rect))
  ok(gd.GdipDrawImageRectRect(graphics,src,*coords,2,None,None,None))
  ok(gd.GdipFlush(graphics,1))
  return pixels.raw
 finally:
  if graphics:gd.GdipDeleteGraphics(graphics)
  if bitmap:gd.GdipDisposeImage(bitmap)
def backdrop(kind,width,top,history_view,full_height=None):
 # Use one source-to-client transform for both layers, anchored in the workspace.
 src,sw,sh=original(kind)
 rail=px(204);w=width-rail
 footer=px(45) if history_view else 0
 usable=max(1,top-footer)
 scale=(sw-4)/w
 if kind=='all':
  scale=max(scale,.311*sh/usable)
  y=max(2,.804*sh-usable*scale)
 else:
  if kind=='planes':scale*=.87
  scale=min(scale,(sh-4)/top)
  y=max(2,min(sh-2-top*scale,sh*(.505 if kind=='planes' else .566)-top*scale/2))
 span=min(w,round((sw-4)/scale))
 left=(w-span)//2
 depth=full_height or top
 n=min(depth,max(1,int((sh-2-y)/scale)))
 sx=2 if kind=='planes' else (sw-span*scale)/2
 img=draw_scene(src,span,n,(sx,y,span*scale,n*scale),3 if full_height else 7)
 if span<w:
  # Fade the outermost pixels only on ultrawide layouts.
  img=bytearray(img)
  edge=min(span//4,px(90))
  for i in range(edge):
   alpha=i/edge
   for c,base in enumerate((25,16,11)):
    lut=bytes(round(base+(v-base)*alpha) for v in range(256))
    for x in (i,span-i-1):
     idx=4*x+c
     img[idx::span*4]=img[idx::span*4].translate(lut)
 if not full_height and span==w and n==top:return img
 out=bytearray(bytes((25,16,11,255))*(width if full_height else w)*depth)
 stride=4*(width if full_height else w)
 offset=4*(left+(rail if full_height else 0))
 fade=max(1,min(n-top,round(width*.13))) if full_height else 1
 for j in range(n):
  line=img[j*span*4:(j+1)*span*4]
  if j>=n-fade and full_height:
   v=(n-j)/fade
   line=line.translate(bytes(round(k*v+12*(1-v)) for k in range(256)))
  start=offset+j*stride
  out[start:start+span*4]=line
 return bytes(out)
def cover(kind,w,h,history_view=False):
 raw=backdrop(kind,w+px(204),h,history_view)
 dest=ct.create_string_buffer(raw)
 bitmap=ptr();graphics=ptr()
 def overlay(vertical,alphas):
  brush=ptr()
  start=(ct.c_int*2)(0,0);end=(ct.c_int*2)(0,h) if vertical else (ct.c_int*2)(w,0)
  count=len(alphas)
  colors=(ct.c_uint*count)(*[(round(a*255)<<24)|0x0b1019 for a in alphas])
  positions=(ct.c_float*count)(*[i/(count-1) for i in range(count)])
  ok(gd.GdipCreateLineBrushI(start,end,0,0,0,ct.byref(brush)))
  try:
   ok(gd.GdipSetLinePresetBlend(brush,colors,positions,count))
   ok(gd.GdipFillRectangleI(graphics,brush,0,0,w,h))
  finally:gd.GdipDeleteBrush(brush)
 try:
  ok(gd.GdipCreateBitmapFromScan0(w,h,w*4,0x26200A,dest,ct.byref(bitmap)))
  ok(gd.GdipGetImageGraphicsContext(bitmap,ct.byref(graphics)))
  overlay(False,[.55,.27,.04,.01,.02,.04])
  if kind=='all':
   overlay(False,[.45,.29,.08,0,0,0])
   fade=1-(px(46) if history_view else 0)/h
   overlay(True,[max(.42*max(0,1-i/10),.84*min(1,max(0,(i/40-fade+.048)/.048))) for i in range(41)])
  else:overlay(True,[.50,.25,.09,.02,.01,.02,.08,.26,.58,.84] if history_view else [.5,.18,.01,.01,.04,.65])

  ok(gd.GdipFlush(graphics,1))
  raw=dest.raw[:w*h*4]
  rgb=bytearray(w*h*3)
  for i in range(3):rgb[i::3]=raw[2-i::4]
  return f'P6 {w} {h} 255\n'.encode()+rgb,raw
 finally:
  if graphics:gd.GdipDeleteGraphics(graphics)
  if bitmap:gd.GdipDisposeImage(bitmap)
from concurrent.futures import ThreadPoolExecutor
from collections import OrderedDict
pool=ThreadPoolExecutor(max_workers=1)
images=OrderedDict()
generation=0
pending=None
def blend_frame(old,new,w,h,opacity):
 # Both buffers are already cropped, shaded and sized by cover().
 dst=ct.create_string_buffer(old)
 src=bytearray(new);src[3::4]=bytes([opacity])*(w*h)
 buf=(ct.c_ubyte*len(src)).from_buffer(src)
 a=ptr();b=ptr();g=ptr()
 try:
  ok(gd.GdipCreateBitmapFromScan0(w,h,w*4,0x26200A,dst,ct.byref(a)))
  ok(gd.GdipCreateBitmapFromScan0(w,h,w*4,0x26200A,buf,ct.byref(b)))
  ok(gd.GdipGetImageGraphicsContext(a,ct.byref(g)))
  ok(gd.GdipDrawImageRectI(g,b,0,0,w,h))
  ok(gd.GdipFlush(g,1))
  raw=dst.raw[:w*h*4]
  rgb=bytearray(w*h*3)
  for i in range(3):rgb[i::3]=raw[2-i::4]
  return f'P6 {w} {h} 255\n'.encode()+rgb
 finally:
  if g:gd.GdipDeleteGraphics(g)
  if b:gd.GdipDisposeImage(b)
  if a:gd.GdipDisposeImage(a)
def preview_buffer(raw,sw,sh,w,h):
 src=ptr();data=ct.create_string_buffer(raw)
 ok(gd.GdipCreateBitmapFromScan0(sw,sh,sw*4,0x26200A,data,ct.byref(src)))
 try:
  zoom=max(w/sw,h/sh)
  frame=draw_scene(src,w,h,((sw-w/zoom)/2,(sh-h/zoom)/2,w/zoom,h/zoom),3)
  rgb=bytearray(w*h*3)
  for i in range(3):rgb[i::3]=frame[2-i::4]
  return f'P6 {w} {h} 255\n'.encode()+rgb
 finally:gd.GdipDisposeImage(src)
def preview():
 key=getattr(sky,'current',None)
 size=sky.winfo_width(),sky.winfo_height()
 if key not in images or key[0]!=selected or key[1:]==size or min(size)<10:return
 if getattr(sky,'busy',False):return
 sky.busy=True
 ticket=generation
 job=pool.submit(preview_buffer,images[key][1],*key[1:],size[0]+120,size[1]+8)
 def ready():
  if not job.done():root.after(9,ready);return
  sky.busy=False
  if ticket!=generation or key!=sky.current or key[0]!=selected:return
  try:
   photo=t.PhotoImage(data=job.result(),format='PPM')
   sky.itemconfigure('land',image=photo);sky.photo=photo
   sky.coords('land',(sky.winfo_width()-photo.width())//2,(sky.winfo_height()-photo.height())//2);sync_header_art()
  except (OSError,t.TclError,ValueError):pass
  if size!=(sky.winfo_width(),sky.winfo_height()):pace('preview',preview)
 root.after(9,ready)
def display(key,photo):
 sky.photo=photo;sky.current=key
 sky.delete('land')
 sky.create_image(0,0,image=photo,anchor='nw',tags='land')
 sky.tag_lower('land');sync_header_art()
def install(key,pair):
 target=key[0],root.winfo_width(),root.winfo_height(),key[2]
 if min(target[1:])>1 and target not in layers:
  refresh_ground()
  version=generation
  def ready():
   if version!=generation or target!=ground_key():return
   if target in layers or getattr(root,'failed_layer',None)==target:
    sky.check=None;transition(key,pair,target)
   else:sky.check=root.after(12,ready)
  ready();return
 transition(key,pair,target)
def transition(key,pair,target):
 origin=getattr(root,'layer_size',None)
 def commit():
  sky.check=None;display(key,photo)
  if target in layers:paint_layer(target,layers[target][0])
 def frames(opacity):
  header=blend_frame(before,new,*key[1:],opacity)
  return header,blend_frame(low,high,*dims,opacity)
 images[key]=pair;images.move_to_end(key)
 while len(images)>4:images.popitem(last=False)
 old=getattr(sky,'current',None)
 photo,new=pair
 if old not in images or old==key or old[1:]!=key[1:]:
  commit();return
 if origin not in layers or target not in layers or origin[1:]!=target[1:] or origin==target:
  commit();return
 low,dims=layers[origin][1:]
 high=layers[target][1]
 before=images[old][1]
 version=generation
 start=perf_counter()
 def step(job=None):
  global pending
  if version!=generation:return
  if key[1:]!=(sky.winfo_width(),sky.winfo_height()):return
  age=(perf_counter()-start)*1000
  if age>=166:
   commit();return
  if job is not None:
   if not job.done():sky.check=root.after(8,step,job);return
   try:
    header,base=job.result()
    temp=t.PhotoImage(data=header,format='PPM')
    paint_layer(None,t.PhotoImage(data=base,format='PPM').zoom(3))
    sky.itemconfigure('land',image=temp);sky.photo=temp;sync_header_art()
   except (OSError,t.TclError,ValueError):
    commit();return
   sky.check=root.after(14,step);return
  u=min(1,(age+25)/166)
  if u>=1:sky.check=root.after(max(1,int(166-age)),step);return
  pending=pool.submit(frames,round(255*u*u*(3-2*u)))
  sky.check=root.after(8,step,pending)
 sky.check=root.after(18,step)
def finish(key,job,version):
 if generation!=version:return
 if not job.done():
  sky.check=root.after(15,finish,key,job,version);return
 sky.check=None
 if key!=(selected,sky.winfo_width(),sky.winfo_height()):return
 try:
  ppm,raw=job.result()
  install(key,(t.PhotoImage(data=ppm,format='PPM'),raw))
 except (OSError,t.TclError,ValueError):fallback(key[1])
def scene(e=None):
 global generation,pending
 w,h=sky.winfo_width(),sky.winfo_height()
 if w<2 or h<2:return
 key=selected,w,h
 generation+=1
 if getattr(sky,'check',None):root.after_cancel(sky.check);sky.check=None
 if pending:pending.cancel()
 if key in images:install(key,images[key]);return
 if selected not in art:fallback(w);return
 pending=pool.submit(cover,*key,archive)
 sky.check=root.after(15,finish,key,pending,generation)
def fallback(w):
 sky.delete('land')
 for j,color in enumerate(('#182939','#122131','#0f1927')):
  pts=[(w*.23,px(84))]+[(w*(.25+i*.03),px(70+j*6-((i*17+j*13)%31)*min(1,i/7))) for i in range(26)]+[(w,px(84))]
  sky.create_polygon(pts,fill=color,tags='land')
 for i in range(3):
  x=w*.56-i*px(47);y=px(7+i*10)
  sky.create_polygon([(x+px(a*.73),y+px((b-a*.21)*.73)) for a,b in zip(plane[::2],plane[1::2])],fill='#345265',tags='land')
 sky.tag_lower('land');sync_header_art()
def header_height():
 h=root.winfo_height()
 if archive:return max(px(166),min(round(h*.33),h-px(525),round((root.winfo_width()-px(204))*.18)+px(46)))
 return max(px(149 if archive else 176),min(round(h*(.26 if archive else .38)),h-px(534 if archive else 420)))


timers={}
def pace(key,fn,*args):
 if key in timers:return
 def run():
  timers.pop(key,None);fn(*args)
 timers[key]=root.after(40,run)
def defer(key,ms,fn,*args):
 if key in timers:root.after_cancel(timers.pop(key))
 def run():
  timers.pop(key,None);fn(*args)
 timers[key]=root.after(ms,run)
def refit():
 sky.pending=None
 if sky.winfo_height()!=header_height():
  sky.config(height=header_height());return
 scene()
def schedule_header(e):
 if e.widget not in (sky,main):return
 if e.widget==main:
  if getattr(root,'lastsize',None)==(e.width,e.height):return
  root.lastsize=(e.width,e.height)
 if e.widget==sky and hasattr(sky,'photo') and sky.type('land')=='image':
  if e.width>sky.photo.width()+40 or e.height>sky.photo.height()+20:pace('preview',preview)
  sky.coords('land',(e.width-sky.photo.width())//2,(e.height-sky.photo.height())//2);sync_header_art()
 if getattr(sky,'pending',None):root.after_cancel(sky.pending)
 sky.pending=root.after(15 if not hasattr(sky,'photo') or e.widget==sky and e.height==header_height() and e.height!=sky.photo.height() else 105,refit)
main.bind('<Configure>',lambda e:schedule_header(e) if e.widget==main else None)
sky.bind('<Configure>',schedule_header)
sky.bind('<Configure>',lambda e:defer('layer',200,refresh_ground),add='+')
tabs=t.Canvas(sky,bg=sky['bg'],width=1,height=1,highlightthickness=0,bd=0);tabs.place(x=px(20),y=px(55))

def player():
 n=nick.get().strip()
 if not n:msg.showinfo('Игрок','Введите ник игрока')
 return n
day=date.today();snap=False
from time import perf_counter
jobs={}
def cancel(key):
 if key in jobs:root.after_cancel(jobs.pop(key)[0])
def animate(key,ms,draw):
 cancel(key)
 start=perf_counter()
 def frame():
  u=min(1,(perf_counter()-start)*1000/ms)
  draw(1-(1-u)**3)
  if u<1:jobs[key]=(root.after(16,frame),draw)
  else:jobs.pop(key,None)
 frame()
def mix(a,b,u):
 return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-u)+int(b[i:i+2],16)*u):02x}' for i in (1,3,5))
def shade(q,base=None,over=None):
 if base:q.base=base
 if over!=None:q.motion('hover',over)
 else:q.paint()
def reveal():
 def move(u):
  for q in nums:q.appear=round(px(6)*(1-u));lift_num(q)
  sky.coords(heading,px(24)+round(px(10)*(1-u)),px(31))
  sky.coords(todaylabel,px(187)+round(px(6)*(1-u)),px(31))

 animate('cards',170,move)
def slide(delta):
 if not archive or not delta:return
 step=min(1,max(-1,delta))*graph.winfo_width()/15
 last=[0]
 def move(u):
  shift=round(step*(1-u))
  graph.move('!landscape',shift-last[0],0)
  last[0]=shift
 animate('dates',160,move)
archive=False
def switch(a):
 global archive
 if "hud" in globals() and getattr(hud,"editor",None):hud.editor.leave()
 archive=a
 defer('layer',190,refresh_ground)
 for i,q in enumerate(tabbuttons):q.active=i==a;shade(q,'#463929' if i==a else side['bg']);q.config(fg=mint if i==a else muted,image=q.icons[i==a])
 if a:
  sky.config(height=header_height());nav.place(x=px(20),rely=1,y=-px(3),anchor='sw')
  legend.pack(after=cards,fill='x',pady=0)
  graph.pack(after=legend,fill='x')
 else:
  sky.config(height=header_height());nav.place_forget();legend.pack_forget();graph.pack_forget()
  choose(date.today(),False)
 if a:render()
 reveal()
tabbuttons=[rail(button(side,name,lambda i=i:switch(i))) for i,name in enumerate(['Сегодня','История'])]
def open_hud():
 from hud_position import edit
 edit(hud)
editor_nav=rail(button(side,'Редактор HUD',open_hud))
def nav_icon(i,color):
 pic=t.PhotoImage(width=px(21),height=px(21))
 def rect(x,y,w,h):
  pic.put(color,to=(px(x),px(y),px(x+w),px(y+h)))
 if i==2:
  for y,x in ((4,6),(10,13),(16,8)):
   rect(1,y,19,2);rect(x,y-2,4,6)
 elif not i:
  for x,y,h in [(1,2,9),(12,2,5),(1,14,5),(12,10,9)]:rect(x,y,7,h)
 else:
  for x,y,w,h in [(1,4,19,2),(1,9,19,2),(1,18,19,2),(1,4,2,15),(18,4,2,15),(5,1,2,6),(14,1,2,6),(5,13,3,3)]:rect(x,y,w,h)
 return pic
for i,q in enumerate(tabbuttons+[editor_nav]):
 q.icons=(nav_icon(i,muted),nav_icon(i,mint))
 q.pack_configure(padx=0,pady=0)
 q.config(text=q['text'].upper(),image=q.icons[0],font=('Bahnschrift',11,'bold'))
selected='all'
modes={'all':'Все','tanks':'Танки','planes':'Авиация'}
def filter_mode(kind):
 global selected
 if selected==kind:return
 selected=kind;scene()
 render();reveal()
filters={'all':button(tabs,'Все',lambda:filter_mode('all'))}
# Decorative silhouettes for mode buttons only
abrams=[(1,13,9,13,10,12,5,11,4,7,11,7,12,5,16,5,16,3,18,3,18,6,23,6,28,9,43,9,43,11,27,11,22,13,29,13,36,16,35,18,2,18),
 (2,19,35,19,30,23,7,23)]
gripen=[(2,11,7,10,6,2,3,2,3,1,10,1,10,2,9,2,23,9,26,9,23,5,25,5,31,10,36,11,43,13,36,15,31,16,25,21,23,21,26,17,23,17,9,24,10,24,10,25,3,25,3,24,6,24,7,16,2,15)]
def glyph(shapes,color):
 icon=t.PhotoImage(width=px(44),height=px(26))
 for shape in shapes:
  for y in range(icon.height()):
   v=(y+.5)/factor
   hits=[]
   for i in range(0,len(shape),2):
    a,b=shape[i:i+2];c,d=shape[(i+2)%len(shape):(i+2)%len(shape)+2]
    if min(b,d)<=v<max(b,d):hits.append(px(a+(c-a)*(v-b)/(d-b)))
   hits.sort()
   for a,b in zip(hits[::2],hits[1::2]):
    if a<b:icon.put(color,to=(a,y,b,y+1))
 return icon
for key,shape in [('tanks',abrams),('planes',gripen)]:
 q=button(tabs,modes[key],lambda k=key:filter_mode(k))
 q.icons=(glyph(shape,'#d3d7db'),glyph(shape,'#ffbc47'))
 q.hint=modes[key]
 q.config(image=q.icons[0],takefocus=True,highlightcolor=mint)
 filters[key]=q
metric_icon=filters['tanks'].icons[1].subsample(2)
nav=t.Canvas(sky,bg=sky['bg'],width=1,height=1,highlightthickness=0,bd=0)
def header_art(widget):
 if sky.type('land')!='image':
  widget.delete('header_art');return
 x,y=sky.coords('land')
 group=widget if widget in (nav,tabs) else widget.master
 x-=group.winfo_x();y-=group.winfo_y()
 if widget!=group:
  x-=widget.winfo_x();y-=widget.winfo_y()
 if widget.find_withtag('header_art'):
  widget.coords('header_art',x,y);widget.itemconfigure('header_art',image=sky.photo)
 else:
  widget.create_image(x,y,image=sky.photo,anchor='nw',tags='header_art')
  widget.tag_lower('header_art')
def sync_header_art(e=None):
 for group in (nav,tabs):
  if group.winfo_ismapped():
   for widget in [group,*group.winfo_children()]:header_art(widget)
for group in (nav,tabs):
 group.bind('<Configure>',sync_header_art)
 group.bind('<Map>',sync_header_art)
for control in filters.values():control.underlay=header_art

def choose(d,mode=None):
 global day,snap
 oldday=day;day=min(d,date.today())
 if mode!=None:snap=mode
 render();slide((day-oldday).days)
def calendar_ui():
 w=t.Toplevel(root);w.title('Выберите день');w.configure(bg=bg,padx=px(16),pady=px(14))
 w.transient(root)
 try:w.iconbitmap(str(Path(__file__).with_name('WTDiary.ico')))
 except t.TclError:pass
 w.bind('<Map>',lambda e:w.after_idle(title_theme,w) if e.widget==w else None)
 w.bind('<Escape>',lambda e:w.destroy())
 available={s[:10] for s,*_ in rows}
 months='Январь Февраль Март Апрель Май Июнь Июль Август Сентябрь Октябрь Ноябрь Декабрь'.split()
 def draw(d):
  for q in w.winfo_children():q.destroy()
  start=d.replace(day=1)
  def cell(col,line,caption,action,fill=panel,color=fg,enabled=True):
   q=Action(w,caption,action,navfont,factor,'cell',fill,color)
   q.config(state='normal' if enabled else 'disabled')
   q.grid(row=line,column=col,sticky='nsew',padx=2,pady=2)
   return q
  cell(0,0,'‹',lambda:draw(start-timedelta(days=1)))
  cell(6,0,'›',lambda:draw(start+timedelta(days=32)))
  t.Label(w,text=f'{months[d.month-1]} {d.year}',font=(navfont,14,'bold'),bg=bg,fg=fg).grid(row=0,column=1,columnspan=5)
  for col,title in enumerate('Пн Вт Ср Чт Пт Сб Вс'.split()):
   w.columnconfigure(col,minsize=px(51),weight=1,uniform='days')
   t.Label(w,text=title,font=(navfont,10),bg=bg,fg=muted).grid(row=1,column=col,pady=px(9))
  for line,week in enumerate(calendar.monthcalendar(d.year,d.month),2):
   for col,i in enumerate(week):
    if not i:continue
    target=d.replace(day=i)
    played=str(target) in available
    fill,color=(mint,bg) if target==day else ('#193840',mint) if played else (panel,fg)
    cell(col,line,str(i),lambda v=target:(choose(v),w.destroy()),fill,color,target<=date.today())
  t.Label(w,text='●  Дни с боями',bg=bg,fg=mint,font=(navfont,10)).grid(row=8,column=0,columnspan=7,sticky='w',pady=(px(10),0))
 draw(day)
 w.update_idletasks()
 w.geometry(f'+{max(0,root.winfo_rootx()+(root.winfo_width()-w.winfo_reqwidth())//2)}+{max(0,root.winfo_rooty()+(root.winfo_height()-w.winfo_reqheight())//2)}')
 w.grab_set();w.focus_set()
prevday=button(nav,'←  День',lambda:choose(day-timedelta(days=1)))
datebtn=button(nav,'',calendar_ui)
nextday=button(nav,'День  →',lambda:choose(day+timedelta(days=1)))
button(nav,'Сегодня',lambda:choose(date.today()))
button(nav,'Последний бой',lambda:choose(date.fromisoformat(rows[-1][0][:10])) if rows else None)
noterow=t.Frame(main)
note=label(noterow,'',muted,9)
cards=row(main);names=['Бои','Победы','Убийства','Смерти','K/D','K/B'];nums=[]
order=[0,2,3,4,5];cards.pack_configure(pady=0)
gold='#f4cd86'
best=None
def surface(f,top,bottom,stroke):
 w,h=f.winfo_width(),f.winfo_height()
 r=px(14)
 if w<=2*r:return
 for y in range(1,h-1,4):
  d=min(r,max(0,r-y,y-h+r+2))
  x=r-(r*r-d*d)**.5+1
  f.create_line(x,y+1,w-x,y+1,width=4,fill=mix(top,bottom,y/h))
 f.edge=f.create_polygon(1,r,1,1,r,1,w-r,1,w-1,1,w-1,r,w-1,h-r,w-1,h-1,w-r,h-1,r,h-1,1,h-1,1,h-r,fill='',outline=stroke,smooth=True,splinesteps=16)
 f.stroke=stroke
def copytext(f,x,y,s,size,color,weight='normal',anchor='w',tag='copy'):
 return f.create_text(x,y,text=s,font=(navfont,size,weight),fill=color,anchor=anchor,tags=('copy',tag))
# One composited image shared by the dashboard canvases. No Tk calls in the worker.
def wallpaper_layer(kind,w,h,top,history_view=False):
 raw=backdrop(kind,w,top,history_view,h)
 lower={'all':'formation','tanks':'heavy_cavalry','planes':'spectre_35'}[kind]
 if h>top and wallpaper(lower).is_file():
  src,sw,sh=original(lower)
  height=h-top
  scale=min((sw-4)/w,(sh-4)/h)
  x=(sw-w*scale)*.5;y=(sh-h*scale)*.55
  # Shift the formation below the header without moving the foreground panorama.
  shift=min(top,px(120),round(height*.17)) if kind=='planes' else 0
  pad=max(0,shift-int((y-2)/scale))
  sheet=bytes((25,16,11,255))*(w*pad)+draw_scene(src,w,h-pad,(x,y-(shift-pad)*scale,w*scale,(h-pad)*scale),3)
  start=top*w*4
  skyart=sheet[start:]
  fade=min(height,px(120),max(1,round(height*.23)))
  data=bytearray(sheet[:start])
  rail=px(204)*4
  raw=bytearray(raw)
  for row in range(fade):
   k=start+row*w*4
   # Continue the backdrop behind the sidebar without a horizontal seam.
   raw[k:k+rail]=sheet[k:k+rail]
  for j in range(fade):
   a=j/fade;a=a*a*(3-2*a)
   k=j*w*4
   u=raw[start+k:start+k+4*w].translate(bytes(int(v*(1-a)) for v in range(256)))
   v=skyart[k:k+4*w].translate(bytes(int(v*a) for v in range(256)))
   data.extend((int.from_bytes(u,'little')+int.from_bytes(v,'little')).to_bytes(w*4,'little'))
  data.extend(skyart[fade*w*4:])
  raw=data
 rgb=bytearray(w*h*3)
 for i,base in enumerate((9,13,18)):
  table=bytes(round(base+.165*n) for n in range(256))
  rgb[i::3]=raw[2-i::4].translate(table)
 # Reduced intermediate frames only. Keep the exact final image.
 dw,dh=(w+2)//3,(h+2)//3
 reduced=bytearray(b'\xff')*(dw*dh*4)
 for i in range(3):
  reduced[2-i::4]=b''.join(rgb[row*w*3+i:(row+1)*w*3:9] for row in range(0,h,3))
 return f'P6 {w} {h} 255\n'.encode()+rgb,bytes(reduced),(dw,dh)
layers=OrderedDict()
def ground_key():
 return selected,root.winfo_width(),root.winfo_height(),sky.winfo_height()
def paint_layer(key,photo):
 root.layer=photo
 if key:root.layer_size=key
 for c in (side,body,history,award,trend,legend,graph,*nums):ground(c)
def ground(c):
 im=getattr(root,'layer',None)
 if not im:return
 c.delete('landscape')
 c.create_image(root.winfo_rootx()-c.winfo_rootx(),root.winfo_rooty()-c.winfo_rooty(),anchor='nw',image=im,tags='landscape')
 c.tag_lower('landscape')
def refresh_ground():
 key=ground_key()
 if selected not in art or min(key[1:])<2:return
 if key in layers:
  if getattr(sky,'current',None)==(selected,sky.winfo_width(),key[3]) and not getattr(sky,'check',None):
   paint_layer(key,layers[key][0])
  return
 if getattr(root,'loading',None)==key:return
 if getattr(root,'layer_job',None):root.layer_job.cancel()
 root.loading=key;root.failed_layer=None
 job=root.layer_job=pool.submit(wallpaper_layer,*key,archive)
 def deliver():
  if job is not root.layer_job:return
  if not job.done():root.after(12,deliver);return
  root.loading=None
  if key!=ground_key():return
  try:
   ppm,small,dims=job.result()
   layers[key]=(t.PhotoImage(data=ppm,format='ppm'),small,dims)
   while len(layers)>3:layers.popitem(last=False)
   refresh_ground()
  except (OSError,t.TclError,ValueError):root.failed_layer=key
 deliver()
def queue_ground(e):
 if e.widget==root and getattr(root,'layer_target',None)!=(e.width,e.height):
  root.layer_target=(e.width,e.height);defer('layer',190,refresh_ground)
root.bind('<Configure>',queue_ground,add='+');root.after(250,refresh_ground)
def lift_num(f):
 if hasattr(f,'num'):f.coords(f.num,f.pad,f.winfo_height()*.62-getattr(f,'bounce',0)+getattr(f,'appear',0)-px(3)*getattr(f,'level',0))
def paint_num(f):
 w,h=f.winfo_width(),f.winfo_height()
 if w<40:return
 f.delete('all');ground(f)
 hero=f.idx in (4,5)
 f.config(bg='#191f25')
 f.stroke='#31373d';f.edge=f.create_rectangle(0,0,w-1,h-1,outline=f.stroke)
 p=f.pad=round(w*.32)
 if f.idx==5:f.create_image(w*.16,h*.54,image=metric_icon)
 elif f.idx==4:
  for j in range(3):f.create_rectangle(w*.10+j*px(8),h*.65-px(9+j*7),w*.10+j*px(8)+px(5),h*.65,fill=mint,outline='')
 else:f.create_text(w*.16,h*.54,text={0:'⚔',2:'⊕',3:'☠'}[f.idx],font=('Segoe UI Symbol',min(24,int(w/factor*.13))),fill=mint if f.idx in (2,4,5) else '#a7abad')
 f.create_text(p,h*.24,text=names[f.idx].upper(),anchor='w',font=('Bahnschrift',11,'bold'),fill=fg)
 size=min(36,int(h/factor*.34))
 f.num=f.create_text(p,h*.62,text=f.value,anchor='w',font=('Impact',size),fill=fg,tags='value')

 while f.bbox(f.num)[2]>w-6 and size>14:
  size-=1;f.itemconfigure(f.num,font=(navfont,size,'bold'))
 lift_num(f)
for col,idx in enumerate(order):
 cards.columnconfigure(col,weight=1,uniform='stats')
 f=t.Canvas(cards,bg=bg,width=10,height=px(113),highlightthickness=0)
 f.grid(row=0,column=col,sticky='ew',padx=0)
 f.idx=idx;f.value='—';nums.append(f)
 f.bind('<Configure>',lambda e:defer(e.widget,80,paint_num,e.widget))
lower=t.Frame(main,bg=bg);lower.pack(fill='both',expand=True)
right=t.Frame(lower,bg=bg,highlightthickness=1,highlightbackground='#353b42')
right.place(relx=.61,relwidth=.39,relheight=1)
award=t.Canvas(right,highlightthickness=0,bg=bg)
award.place(relwidth=1,relheight=.56)
trend=t.Canvas(right,highlightthickness=0,bg='#161b21')
trend.place(rely=.56,relheight=.44,relwidth=1)

def fit_cards(e):
 h=min(px(116),max(px(80),round(root.winfo_height()*.115)))

 for f in nums:f.config(height=h)
cards.bind('<Configure>',lambda e:defer('cardfit',125,fit_cards,e))
def best_index(data,d):
 return min((j for j,(stamp,_,y,_) in enumerate(data) if stamp[:10]==str(d) and type(y[2])==int and type(y[3])==int),key=lambda j:(-data[j][2][2],data[j][2][3],data[j][0],data[j][1]),default=None)
@lru_cache(maxsize=6)
def detail_art(kind,w,h):
 src=ptr()
 try:
  ok(gd.GdipLoadImageFromFile(ct.c_wchar_p(str(wallpaper('planes' if kind=='planes' else 'tanks'))),ct.byref(src)))
  sw,sh=ct.c_uint(),ct.c_uint()
  ok(gd.GdipGetImageWidth(src,ct.byref(sw)));ok(gd.GdipGetImageHeight(src,ct.byref(sh)))
  sw,sh=sw.value,sh.value
  rw=min(sw*.65,sh*.84*w/h);rh=rw*h/w
  x=sw*(.465 if kind=='planes' else .486)-rw/2
  y=min(sh-rh,max(0,sh*(.506 if kind=='planes' else .593)-rh/2))
  raw=draw_scene(src,w,h,(x,y,rw,rh))
  rgb=bytearray(w*h*3)
  for i in range(3):rgb[i::3]=raw[2-i::4]
  return t.PhotoImage(data=f'P6 {w} {h} 255\n'.encode()+rgb,format='ppm')
 finally:
  if src:gd.GdipDisposeImage(src)
def paint_award(e=None):
 global best
 best=best_index(rows,day)
 f=award;w,h=f.winfo_width(),f.winfo_height()
 if w<40:return
 f.delete('all');ground(f)
 if hasattr(f,'edge'):del f.edge
 f.create_text(px(14),px(16),text='ЛУЧШИЙ БОЙ',anchor='w',fill=fg,font=('Impact',15))
 draw_trend()
 if best is None:
  copytext(f,px(14),h*.6,'Нет боёв за этот день',10,muted);return
 st,_,stats,m=rows[best]
 split=int(w*(.49 if w>px(450) else .42))
 if h<px(95) or w<px(245):return
 if h>px(135) and w>px(320) and m.get('mission') in ('tanks','planes'):
  try:
   f.detail=detail_art(m.get('mission'),split-px(12),h-px(66))
   f.create_image(px(12),px(33),anchor='nw',image=f.detail)
  except (OSError,ValueError,t.TclError):pass
 f.stroke='#33383c'
 f.edge=f.create_rectangle(px(12),px(33),split,h-px(6),outline=f.stroke)
 copytext(f,(split+px(12))/2,h-px(19) if h>px(135) and w>px(320) else h*.61,'K/D   '+values(stats)[4],12,gold,'bold','center')
 for k,(label0,v) in enumerate([('Время',st[11:19]),('Режим',modes.get(m.get('mission'),'Другой')),('Набор',lineup(m)),('Убийства',stats[2]),('Смерти',stats[3])]):
  y=px(31)+(h-px(38))*(k+.5)/5
  large=w>px(520) and h>px(230)
  f.create_line(split+px(9),y+(h-px(38))/10,w-px(10),y+(h-px(38))/10,fill='#282f35')
  copytext(f,split+px(9),y,label0,12 if large else 9,muted)
  val=copytext(f,w-px(9),y,v,12 if large else 10,fg,'bold','e')
  if f.bbox(val)[0]<split+px(66):
   f.itemconfig(val,font=(navfont,8))
   if f.bbox(val)[0]<split+px(54) and k==2:f.itemconfig(val,text=lineup(m).replace('БР неизвестен','—').replace('Нация неизвестна','—'))
def draw_trend(e=None):
 f=trend;f.delete('all');ground(f);w,h=f.winfo_width(),f.winfo_height()
 if w<60 or h<45:return
 f.create_text(px(14),px(16),text='ДИНАМИКА K/D',font=('Bahnschrift',11,'bold'),fill=fg,anchor='w')
 kills=deaths=0;v=[]
 for stamp,_,stats,m in rows:
  if stamp[:10]!=str(day):continue
  kills+=stats[2];deaths+=stats[3];v.append(kills/max(1,deaths))
 if not v:return
 l,r=px(42),w-px(54);base=h-px(12);a=base-px(35);hi=max(1,max(v))
 for j in range(3):
  y=base-a*j/2;f.create_line(l,y,r,y,fill='#33393e');copytext(f,l-4,y,f'{hi*j/2:.1f}',8,muted,anchor='e')
 pts=[(l+(r-l)*i/max(1,len(v)-1),base-a*z/hi) for i,z in enumerate(v)]
 if len(v)>1:f.create_line(*pts,fill=mint,width=2)
 for x,y in pts:f.create_oval(x-3,y-3,x+3,y+3,fill=mint,outline='')
 f.create_text(w-px(5),h*.55,text=f'{v[-1]:.2f}',font=('Impact',11 if v[-1]>=100 else 13),fill=mint,anchor='e')
trend.bind('<Configure>',lambda e:defer('trendfit',85,draw_trend))

award.bind('<Configure>',lambda e:defer(award,95,paint_award))
def tile_hover(f,on):
 start=getattr(f,'level',0)
 def draw(u):
  f.level=start+(int(on)-start)*u
  if hasattr(f,'edge'):f.itemconfigure(f.edge,outline=mix(f.stroke,gold if f==award else mint,f.level*.85))
  if f!=award:lift_num(f)
 animate(('tile',f),145,draw)
for f in [*nums,award]:
 f.bind('<Enter>',lambda e:tile_hover(e.widget,True),add='+')
 f.bind('<Leave>',lambda e:tile_hover(e.widget,False),add='+')
legend=t.Canvas(main,height=px(30),bg=bg,highlightthickness=0)
offset=px(10)
for caption,ink in [('15 ДНЕЙ',muted),('● Бои',blue),('● Убийства',mint),('—  нет данных     ·     K/D при наведении',muted)]:
 item=legend.create_text(offset,px(15),anchor='w',text=caption,font=(navfont,10),fill=ink)
 offset=legend.bbox(item)[2]+px(14)
legend.bind('<Configure>',lambda e:ground(legend))
graph=t.Canvas(main,height=126,bg=bg,highlightthickness=0);graph.pack(fill='x',padx=4)
surface_color='#13191f'
body=t.Canvas(lower,bg=bg,highlightthickness=0,height=1)
body.place(relwidth=.61,relheight=1)


history=t.Canvas(body,bg=surface_color,highlightthickness=0,takefocus=True)
viewport=history
scroll=t.Canvas(body,bg=surface_color,highlightthickness=0,width=px(10))
rowpx=px(49)
position=target=0
viewkey=None
viewids={}
entries=[]
visible={}
hot=None
keyboard=None
font=nametofont('TkDefaultFont')
icons={k:q.icons[0].subsample(2) for k,q in filters.items() if k!='all'}
def roundbox(c,l,y,r,b,rad,fill,line='',**kw):
 return c.create_polygon(l,y+rad,l,y,l+rad,y,r-rad,y,r,y,r,y+rad,r,b-rad,r,b,r-rad,b,l+rad,b,l,b,l,b-rad,smooth=True,splinesteps=12,fill=fill,outline=line,**kw)
def feedlayout():
 global centers,feedwidth,rowpx
 w,h=body.winfo_width(),body.winfo_height()
 if w<100 or h<100:return
 old=rowpx;oldcenters=globals().get('centers',[]);oldwidth=globals().get('feedwidth',0)
 rowpx=px(54 if w>px(900) else 47)
 top=px(69)
 height=h-top-px(10)
 feedwidth=w-px(34)
 spread=max(0,feedwidth-px(556))
 centers=[px(32)+round(.07*spread),px(72)+round(.17*spread),px(112)+round(.24*spread),px(142)+round(.24*spread),feedwidth-px(161)-round(.35*spread),feedwidth-px(94)-round(.19*spread),feedwidth-px(33)-round(.06*spread)]

 body.delete('all');ground(body)
 body.create_rectangle(0,0,w,h,fill='',outline='#343a40')
 body.create_text(px(14),px(21),text='ПОСЛЕДНИЕ БОИ',font=('Impact',15),fill=fg,anchor='w')
 body.create_rectangle(px(8),px(39),w-px(8),px(66),fill='#242a30',outline='')

 body.create_text(w-px(21),px(22),anchor='e',text='',tags='hint',fill=mint,font=(navfont,10))
 feedhint()
 for i,name in enumerate(['Время','Тип','Нация  /  БР  /  Набор','','Убийства','Смерти','K/D']):
  copytext(body,centers[i]+px(10),px(53),name,9,muted,'bold','w' if i in (1,2,3) else 'center')

 body.create_line(px(18),top-1,w-px(18),top-1,fill='#28394c')
 history.place(x=px(10),y=top,width=feedwidth,height=height)
 scroll.place(x=w-px(17),y=top,width=px(10),height=height)
 history.height=height
 history.after_idle(lambda:ground(history))
 if old==rowpx and len(oldcenters)==7 and visible and ((oldcenters[2]-oldcenters[1]>px(106))==(centers[2]-centers[1]>px(106))):
  for j,center in enumerate(centers):history.move('cell'+str(j),center-oldcenters[j],0)
  for tag in ('flag',):history.move(tag,centers[2]-oldcenters[2],0)
  if oldwidth!=feedwidth:
   for i,(rect,tag) in visible.items():
    pts=history.coords(rect)
    for k in range(0,len(pts),2):
     if pts[k]>oldwidth/2:pts[k]+=feedwidth-oldwidth
    history.coords(rect,*pts)
    history.itemconfigure(tag+'set',text=compact(rows[entries[i]][3]))
    line=history.coords(tag+'line')
    if line:history.coords(tag+'line',line[0],line[1],feedwidth-px(10),line[3])
 else:clearfeed()
 scroll_to(round(position*rowpx/old))
def feedhint():
 body.itemconfig('hint',text=f'Без смертей   {sum(rows[j][2][3]==0 for j in entries)}' if entries else '')
def limit():
 return max(0,rowpx*len(entries)-getattr(history,'height',1))
def clearfeed():
 global hot
 hot=None
 for i in visible:cancel(('fade',i))
 visible.clear();history.delete('all');ground(history)
def tintrow(i,on):
 if i not in visible:return
 item=visible[i][0]
 start=history.itemcget(item,'fill') or surface_color
 end='#423623' if on else surface_color
 def paint(u):
  history.itemconfig(item,fill='' if not on and u>=1 else mix(start,end,u))
 animate(('fade',i),130,paint)
def highlight(i):
 global hot
 if hot==i:return
 tintrow(hot,False);hot=i;tintrow(i,True)
def under(y):
 if not hasattr(history,"height"):return None
 i=(y+position)//rowpx
 return i if 0<=y<history.height and i<len(entries) else None
day_kd='—'
kd_colors={
 -1:('#41242e','#884453','#ffa7ad'),
  0:('#40351e','#88713a','#ffda75'),
  1:('#17392e','#32775b','#84efb7'),
 None:('#243042','#42536a','#bdcadd')}
def badge_style(value,reference):
 # Both strings are the same two-decimal values used by the dashboard.
 try:a,b=float(value),float(reference)
 except (TypeError,ValueError):return kd_colors[None]
 return kd_colors[(a>b)-(a<b)]
def drawrow(i,y):
 j=entries[i];stamp,_,stats,m=rows[j]
 tag=f'match{i}'
 c=history
 mid=y+rowpx//2
 rect=roundbox(c,1,y+2,feedwidth-2,y+rowpx-2,px(10),'',tags=tag)
 c.create_line(px(10),y+rowpx-1,feedwidth-px(10),y+rowpx-1,fill='#203146',tags=(tag,tag+'line'))
 def txt(n,v,col=fg,size=10,bold=False,dx=0):
  return c.create_text(centers[n]+px(dx),mid,text=v,fill=col,font=(navfont,size,'bold' if bold else 'normal'),anchor='w' if n in (1,2,3) else 'center',tags=(tag,'cell'+str(n)))
 txt(0,stamp[11:19],'#b2c5db')
 kind=m.get('mission')
 if kind in icons:
  c.create_image(centers[1],mid,image=icons[kind],anchor='w',tags=(tag,'cell1'))
  txt(1,modes[kind] if centers[2]-centers[1]>px(106) else '',muted,9,False,26)
 if kind not in icons:txt(1,'—')
 key=(m.get('country') or '').removeprefix('country_')
 c.create_image(centers[2],mid,image=flags.get(key,flags[None]),anchor='w',tags=(tag,'flag'))
 country_label=txt(2,lineup(m),dx=30,bold=True)
 c.move(country_label,0,-px(10))
 if c.bbox(country_label)[2]>centers[4]-px(28):c.itemconfigure(country_label,font=(navfont,8))
 name=txt(3,compact(m),'#a9b5bf',9)
 c.move(name,0,px(10));c.addtag_withtag(tag+'set',name)
 txt(4,stats[2],fg,12,True)

 txt(5,stats[3],'#c2d1e2',11)
 kd=values(stats)[4] if stats[2]!=None and stats[3]!=None else '—'
 fill,stroke,ink=badge_style(kd,day_kd)
 roundbox(c,centers[6]-px(29),mid-px(14),centers[6]+px(29),mid+px(14),px(9),fill,stroke,tags=(tag,'cell6'))
 txt(6,kd,ink,10,True)
 visible[i]=(rect,tag)
def reposition(y):
 global position
 old=position;position=min(limit(),max(0,round(y)))
 if not hasattr(history,'height'):return
 h=history.height
 if old!=position:history.move('!landscape',0,old-position)
 start=position//rowpx;stop=min(len(entries),(position+h+rowpx-1)//rowpx)
 for i in tuple(visible):
  if i<start or i>=stop:
   cancel(('fade',i));history.delete(visible.pop(i)[1])
 for i in range(start,stop):
  if i not in visible:drawrow(i,i*rowpx-position)
 scroll.delete('all')
 if limit():
  scroll.thumb=max(px(24),round(h*h/(limit()+h)))
  scroll.top=round(position*(h-scroll.thumb)/limit())
  scroll.create_line(px(5),scroll.top+3,px(5),scroll.top+scroll.thumb-3,width=px(5),fill='#48627a',capstyle='round')
def scroll_to(y,smooth=False):
 global target
 cancel('scroll')
 target=max(0,min(round(y),limit()))
 start=position
 def move(u):
  reposition(start+(target-start)*u)
  if hasattr(history,'height') and keyboard==None:
   x=history.winfo_pointerx()-history.winfo_rootx()
   v=history.winfo_pointery()-history.winfo_rooty()
   highlight(under(v) if 0<=x<feedwidth else None)
 if smooth and start!=target:animate('scroll',200,move)
 else:move(1)
def wheel(e):
 global keyboard
 keyboard=None;hidetip()
 scroll_to(target-e.delta/120*3*rowpx,True)
 return 'break'
def drag(e):
 if limit():scroll_to((e.y-scroll.thumb/2)*limit()/max(1,history.height-scroll.thumb))
def keyrow(step):
 global keyboard
 if not entries:return
 keyboard=max(0,min(len(entries)-1,position//rowpx if keyboard==None else keyboard+step))
 scroll_to(max((keyboard+1)*rowpx-history.height,min(position,keyboard*rowpx)),True)
 highlight(keyboard)
def track(e=None):
 global keyboard
 keyboard=None
 highlight(under(e.y) if e else None)
for part in (body,history,scroll):part.bind('<MouseWheel>',wheel)
for ev in ('<Button-1>','<B1-Motion>'):scroll.bind(ev,drag)
history.bind('<FocusIn>',lambda e:keyrow(0))
history.bind('<FocusOut>',lambda e:track())
for key,step in [('Up',-1),('Down',1),('Prior',-4),('Next',4)]:history.bind('<'+key+'>',lambda e,n=step:keyrow(n))
body.bind('<Configure>',lambda e:defer('feed',95,feedlayout))
empty=t.Frame(history,bg=surface_color)
signal=t.Canvas(empty,bg=surface_color,width=px(76),height=px(42),highlightthickness=0)
signal.pack(pady=(0,px(4)))
for radius,color in [(20,'#1c3845'),(14,'#27515b')]:
 signal.create_oval(*map(px,[38-radius,21-radius,38+radius,21+radius]),outline=color,width=2)
for off in (0,6):
 signal.create_line(*map(px,[27,14+off,38,20+off,49,14+off]),width=px(3),fill=mint,joinstyle='round')
for left in (4,62):signal.create_line(*map(px,[left,21,left+10,21]),fill='#427378',width=2)
for widget in (empty,signal):widget.bind('<MouseWheel>',wheel)
emptytitle=t.Label(empty,bg=surface_color,fg=fg,font=(navfont,15,'bold'));emptytitle.pack()
emptytext=t.Label(empty,bg=surface_color,fg=muted,font=(navfont,10),wraplength=px(410));emptytext.pack(pady=6)
nations=dict(japan='Япония',britain='Великобритания',ussr='СССР',israel='Израиль',germany='Германия',sweden='Швеция',usa='США',china='Китай',france='Франция',italy='Италия')
def flag_icon(country):
 w,h=px(24),px(16)
 pic=t.PhotoImage(width=w,height=h)
 white,red,blue,gold='#f5f8fc','#d22c41','#214786','#ffce45'
 def paint(x,y):
  if country=='germany':return ('#20232b',red,gold)[int(y*3)]
  if country in ('france','italy'):return (blue if country=='france' else '#19915c',white,red)[int(x*3)]
  if country=='japan':return red if (x-.5)**2*2.25+(y-.5)**2<.09 else white
  if country=='sweden':return gold if abs(x-.38)<.065 or abs(y-.5)<.095 else '#146596'
  if country=='britain':
   d=min(abs(x-y),abs(1-x-y))
   if abs(x-.5)<.066 or abs(y-.5)<.10:return red
   if abs(x-.5)<.11 or abs(y-.5)<.17:return white
   return red if d<.046 else white if d<.12 else blue
  if country=='usa':
   if x<.45 and y<.54:return white if int(x*24)%2 and int(y*16)%2 else blue
   return red if int(y*13)%2==0 else white
  if country=='israel':
   if .105<y<.22 or .78<y<.895:return blue
   a,b=abs(x-.5)*1.5,abs(y-.5)
   return blue if (a<.197 and abs(b-.11)<.028) or (b<.24 and min(abs(1.73*a+b-.22),abs(1.73*a-b-.22))<.046) else white
  if country in ('china','ussr'):
   if country=='china':
    if any((x-u)**2*2.25+(y-v)**2<.0025 for u,v in [(.31,.07),(.405,.195),(.405,.32),(.31,.445)]):return gold
   else:
    if .15<y<.45 and abs(x-y*.63-.035)<.04 or .12<x<.25 and .14<y<.23:return gold
    if .016<((x-.205)*1.5)**2+(y-.30)**2<.040 and y>.23 and x>.15:return gold
    return '#ca2435'
   a,b=abs(x-.16)*1.5,y-.245
   return gold if (a<.16 and -.065<b<.065-a*.65 or -.18<b<.13 and abs(a-(b+.18)*.36)<.044) else '#df302f'
  return '#c2d1e2' if abs(x-.5)<.21 and abs(y-.5)<.07 else '#354459'
 pic.put(tuple(tuple(paint((x+.5)/w,(y+.5)/h) for x in range(w)) for y in range(h)))
 for x in (0,w-1):
  for y in (0,h-1):pic.transparency_set(x,y,True)
 return pic
flags={key:flag_icon(key) for key in [*nations,None]}
def br(rank):
 return f"{1+rank//3}.{(0,3,7)[rank%3]}"
def lineup(m):
 country=nations.get((m.get('country') or '').removeprefix('country_'),'Нация неизвестна')
 ranks=m.get('ranks') or {}
 if not ranks or set(ranks)!=set(m.get('crafts',[])):return country+' · БР неизвестен'
 lo,hi=min(ranks.values()),max(ranks.values())
 return country+' · '+br(lo)+('–'+br(hi) if hi!=lo else '')
foot=t.Frame(main)
info=label(foot,'',muted)
wr=True
import replay,time
db.execute('create table if not exists wrprofiles(n text primary key,folder text,uid text)')
db.execute('create table if not exists confirmed(n text,id text,result integer,primary key(n,id))')
import diary_scan
def player_folders():
 found=diary_scan.discover()
 for path, in db.execute('select distinct folder from wrprofiles where folder is not null'):
  if path and Path(path).is_dir() and Path(path) not in found:found.append(Path(path))
 return found
folders=player_folders()
defaultfolder,authors=diary_scan.inspect(folders)
report='Проверяем локальные файлы .wrpl…'
pulse.config(cursor='hand2')
pulse.bind('<Button-1>',lambda e:msg.showinfo('Проверка повторов',report,parent=root))
def player_names():
 choices={}
 for name, in db.execute("select distinct n from log where k='wrpl'"):
  choices[name.casefold()]=name
 for group in diary_scan.catalog.values():
  for name in group:choices.setdefault(name.casefold(),name)
 for name in names_seen.values():choices.setdefault(name.casefold(),name)
 return sorted(choices.values(),key=str.casefold)
def initial_player():
 names=player_names()
 if len(names)==1:return names[0]
 valid={n.casefold() for n,u in authors}
 return max((n for n in names if n.casefold() in valid),key=lambda n:max((group.get(n,0) for group in diary_scan.catalog.values()),default=0),default='')
def select_player(name):
 nickvar.set(name)
 nick.xview_moveto(0)
 poll()
def open_players(event=None):
 global folders,authors
 folders=list(dict.fromkeys(folders+player_folders()))
 _,authors=diary_scan.inspect(folders)
 if getattr(arrow,'menu',None) and arrow.menu.winfo_exists():arrow.menu.destroy();return 'break'
 menu=arrow.menu=t.Toplevel(root);menu.withdraw();menu.overrideredirect(True);menu.transient(root)
 menu.configure(bg='#252a30',highlightbackground='#77603e',highlightthickness=1)
 names=player_names()
 def commit(fn):
  menu.destroy();fn()
 choices=[(name,lambda n=name:select_player(n)) for name in names]
 choices.append(('Выбрать папку Replays…',pickfolder))
 chosen=next((i for i,v in enumerate(names) if v.casefold()==nickvar.get().strip().casefold()),0)
 box=t.Listbox(menu,bd=0,highlightthickness=0,bg='#1a1f24',fg=fg,activestyle='none',exportselection=False,selectbackground='#554024',selectforeground=mint,font=('Bahnschrift',11),height=min(10,len(choices)),width=28,cursor='hand2')
 for i,(name,fn) in enumerate(choices):
  box.insert('end',('  ✓  ' if i<len(names) and name.casefold()==nickvar.get().strip().casefold() else '      ')+name)
 if len(choices)>10:
  sb=ttk.Scrollbar(menu,command=box.yview);sb.pack(side='right',fill='y');box.config(yscrollcommand=sb.set)
 box.pack(padx=4,pady=5);box.selection_set(chosen);box.activate(chosen);box.see(chosen)
 def highlight_choice(e):
  i=box.nearest(e.y);box.selection_clear(0,'end');box.selection_set(i);box.activate(i)
 box.bind('<Motion>',highlight_choice)
 box.bind('<ButtonRelease-1>',lambda e:commit(choices[box.nearest(e.y)][1]) if 0<=e.y<box.winfo_height() else None)
 box.bind('<Return>',lambda e:commit(choices[box.curselection()[0]][1]) if box.curselection() else None)
 menu.bind('<Escape>',lambda e:menu.destroy())
 menu.bind('<FocusOut>',lambda e:menu.after_idle(lambda:menu.destroy() if menu.winfo_exists() and menu.focus_get() not in (menu,box) else None))
 menu.geometry(f'+{playerbox.winfo_rootx()}+{playerbox.winfo_rooty()+playerbox.winfo_height()}')
 menu.deiconify();menu.lift();box.focus_set()
 return 'break'
nick.bind('<Down>',open_players)
selected_scan=None
from collections import Counter
reasons={};names_seen={}
matched={};rooms=set();other=set();denied=set()
def profile(n):
 row=db.execute('select folder,uid from wrprofiles where n=?',(n,)).fetchone()
 if row:return Path(row[0]),row[1]
 old=db.execute("select data from log where n=? and k='wrpl' limit 1",(n,)).fetchone()
 return defaultfolder,json.loads(old[0])[1]['uid'] if old else None
def pickfolder():
 global defaultfolder,authors,folders
 n=nickvar.get().strip()
 path=filedialog.askdirectory(title='Выберите папку Replays',initialdir=str(profile(n)[0] or Path.home()),mustexist=True)
 if not path:return
 folder=Path(path)
 if (folder/'Replays').is_dir():folder=folder/'Replays'
 path=str(folder)
 if folder not in folders:folders.append(folder)
 _,local_authors=diary_scan.inspect([folder])
 local_names={name for name,uid in local_authors}
 if len(local_names)==1 and n.casefold() not in {v.casefold() for v in player_names() if v not in local_names}:
  n=next(iter(local_names));nickvar.set(n)
 if not n:
  folders=list(dict.fromkeys([folder]+folders));defaultfolder,authors=diary_scan.inspect([folder])
  n=initial_player()
  if not n:
   resetwr();poll();return
  nickvar.set(n)
 with db:db.execute('insert or replace into wrprofiles values(?,?,?)',(n,path,profile(n)[1]))
 resetwr();poll()
def resetwr(*args):
 global selected_scan,report
 selected_scan=None;reasons.clear();names_seen.clear();matched.clear();rooms.clear();other.clear();denied.clear();report="Проверяем повторы…"
 seenfiles.clear();finished.clear();errors.clear();conflicts.clear()
 path,_=profile(nickvar.get().strip())
 info.config(text=('Папка • '+str(path) if path else 'Выберите папку Replays') if running else 'WRPL • пауза')
conflicts=set()
seenfiles={};finished={};errors=set()
running=True
def poll():
 global selected_scan,report,defaultfolder,authors,folders
 if not running:return
 target=nickvar.get().strip()
 try:
  if selected_scan!=target:
   if not target:
    report='Выберите игрока в списке слева.' if authors else 'Выберите папку Replays с завершёнными клиентскими повторами.'
    pulse.config(text='Выберите игрока' if authors else 'Проверьте Replays',fg='#ffc67b')
    return
   aliases=[r[0] for r in db.execute("select n from wrprofiles union select n from log where k='wrpl'") if r[0].casefold()==target.casefold()]
   if len(aliases)==1 and aliases[0]!=target:
    target=aliases[0];nickvar.set(target)
   folder,uid=profile(target)
   if not folder or not folder.is_dir():
    folders=player_folders()
   if not db.execute('select 1 from wrprofiles where n=?',(target,)).fetchone() or not folder or not folder.is_dir():
    folder,authors=diary_scan.inspect(folders,target)
    defaultfolder=folder
   else:
    _,authors=diary_scan.inspect([folder],target)
   ids={u for name,u in authors if name.casefold()==target.casefold()}
   if not uid and len(ids)>1:
    report='Найдено несколько ID для этого ника. Выберите папку с повторами одного игрока.'
    pulse.config(text='Несколько ID',fg='#ffc67b');return
   if not folder:
    report='Папка не найдена. Нажмите «Папка Replays» и выберите каталог игры или Replays.'
    pulse.config(text='Выберите Replays',fg='#ffc67b');return
   selected_scan=target
   poll.folder=folder
  folder=poll.folder
  uid=profile(target)[1]
  changed=False;added=set()
  entries=set(diary_scan.files(folder))
  for items in (matched,finished,seenfiles,reasons,names_seen):
   for gone in items.keys()-entries:items.pop(gone)
  for items in (rooms,other,errors,conflicts,denied):items.intersection_update(entries)
  for p in entries:
   try:
    stat=p.stat();key=(stat.st_size,stat.st_mtime_ns)
    if finished.get(p)==key:continue
    reasons.pop(p,None);names_seen.pop(p,None);matched.pop(p,None)
    for items in (rooms,other,errors,conflicts,denied):items.discard(p)
    finished.pop(p,None)
    if time.time()-stat.st_mtime<5 or (p in seenfiles and seenfiles[p]!=key):
     seenfiles[p]=key;continue
    n,i,s,x,m=replay.parse_file(p)
    names_seen[p]=n
    if n.casefold()!=target.casefold():
     other.add(p);finished[p]=key;continue
    n=target
    if p.stat().st_mtime_ns!=key[1]:continue
    if uid and uid!=m['uid']:
     conflicts.add(p);finished[p]=key;continue
    if not uid:
     uid=m['uid']
     with db:db.execute('insert or replace into wrprofiles values(?,?,?)',(n,str(folder),uid))
    with db:
     prev=db.execute("select stamp,data from log where n=? and k='wrpl' and id=?",(n,i)).fetchone()
     if m.get('custom'):
      if prev and json.loads(prev[1])[1].get('uid')==m['uid']:
       db.execute("update or ignore log set k='wrpl_custom' where n=? and k='wrpl' and id=?",(n,i))
       changed=True
      rooms.add(p);finished[p]=key;continue
     if db.execute("select 1 from log where n=? and k='wrpl_custom' and id=?",(n,i)).fetchone():
      rooms.add(p);finished[p]=key;continue
     if prev and s==prev[0]:
      prior,meta=json.loads(prev[1])
      if meta.get('uid')==m['uid'] and meta.get('crafts')==m['crafts'] and ('ranks' not in meta or 'mission' not in meta):
       meta.update({key:m[key] for key in ('ranks','country','mode','mission')})
       db.execute("update log set data=? where n=? and k='wrpl' and id=?",(json.dumps([prior,meta]),n,i))
       changed=True
     if not prev or (s>=prev[0] and json.loads(prev[1])[0][1] is None and x[1]!=None):
      db.execute("insert or replace into log values(?,'wrpl',?,?,?)",(n,i,s,json.dumps([x,m],ensure_ascii=False,separators=(',',':'))))
      changed=True
    if not prev:added.add(i)
    matched[p]=i;errors.discard(p);finished[p]=key
   except (ValueError,KeyError,TypeError,IndexError,replay.struct.error,AttributeError,OverflowError) as exc:
    reasons[p]=getattr(exc,'reason','Неизвестная структура данных')
    if getattr(exc,'author',None):names_seen[p]=exc.author
    errors.add(p);finished[p]=key
   except OSError:
    denied.add(p);matched.pop(p,None);finished.pop(p,None);continue
  if changed:
   before=[q.value for q in nums]
   render()
   if added.intersection(viewids):pulse_new(before)
  count=db.execute("select count(*) from log where k='wrpl' and n=?",(target,)).fetchone()[0]
  unique=len(set(matched.values()))
  pending=len(entries-set(finished)-denied)
  dates=db.execute("select min(stamp),max(stamp) from log where n=? and k='wrpl'",(target,)).fetchone()
  period=f'{dates[0][:10]} — {dates[1][:10]}' if dates[0] else 'нет записей'
  report=f'{folder}\n\nФайлов .wrpl — {len(entries)}\nУчтено уникальных боёв — {unique}\nПовторы одного боя — {len(matched)-unique}\nПользовательские бои (пропущены) — {len(rooms)}\nДругой ник — {len(other)}\nДругой ID — {len(conflicts)}\nНе удалось разобрать — {len(errors)}\nНет доступа — {len(denied)}\nОжидают завершения — {pending}\n\nВ истории игрока — {count}\n{period}'
  if names_seen and (other or errors):
   report+='\n\nНики авторов в файлах (включая пропущенные)'
   for name,total in Counter(names_seen.values()).most_common(5):report+=f'\n{name[:48]} — {total}'
  if errors:
   report+='\n\nПричины пропуска'
   for reason,total in Counter(reasons.values()).most_common():
    report+=f'\n{reason} — {total}'
   if reasons:report+='\nПример файла — '+next(iter(reasons)).name[:70]
  if other:report+='\nВыберите своего игрока стрелкой рядом с ником.'
  if not entries and not uid:selected_scan=None
  if not entries:report+='\nПроверьте папку Replays и сохранение повторов в игре.'
  labeltext=f'●  Авто · {unique}/{len(entries)}' if unique else ('Нет .wrpl' if not entries else 'Проверьте ник' if other else 'Идёт запись' if pending else 'Ошибка импорта')
  pulse.config(text=labeltext+'  ⓘ',fg=mint if unique and unique==len(entries) else '#ffc67b')
 except (OSError,sqlite3.Error) as exc:
  selected_scan=None;report=f'Не удалось открыть папку или базу. {exc}'
  pulse.config(text='Нет доступа  ⓘ',fg='#ffa39b')
def stopwr():
 global running
 running=not running
 wrbtn.config(text='Пауза' if running else 'Продолжить')
 if not running:pulse.config(text='●  Пауза',fg='#ffc67b')
 else:poll()
 render()
def compact(m):
 items=[str(v).replace('_',' ').strip().upper() for v in m.get('crafts',[])]
 if not items:return '—'
 space=centers[4]-centers[3]-px(49)
 for count in range(min(len(items),2),0,-1):
  name=', '.join(items[:count])
  tail=f'  +{len(items)-count}' if count<len(items) else ''
  if font.measure(name+tail)<=space:return name+tail
 while name and font.measure(name+'…'+tail)>space:name=name[:-1]
 return name+'…'+tail
def tick():
 if not archive and day!=date.today():choose(date.today(),False)
 try:
  poll();backup()
  if backup_error:pulse.config(text=backup_error,fg='#ffc67b')
 finally:root.after(3000,tick)
def pulse_new(before):
 changed=[f for f,v in zip(nums,before) if f.value!=v]
 if not changed:return
 def frame(u):
  v=4*u*(1-u)
  for f in changed:
   if not hasattr(f,'num'):continue
   f.bounce=round(px(4)*v)
   f.itemconfigure(f.num,fill=mix(fg,'#c5ffe8' if f.idx in (4,5) else mint,v))
   lift_num(f)
 animate('new_match',210,frame)
def render(*args):
 if 'new_match' in jobs:
  jobs['new_match'][1](1);cancel('new_match')
 global viewkey,viewids,entries,keyboard
 global rows
 global wr
 n=nickvar.get().strip()
 for key,q in filters.items():
  if key!='all':q.config(image=q.icons[key==selected])
  q.active=key==selected
  shade(q,'#473925' if key==selected else panel);q.config(fg=fg if key==selected else muted)
 key_now=(n,day,selected,archive)
 prior=list(viewids)
 anchor=prior[position//rowpx] if key_now==viewkey and position and position//rowpx<len(prior) else None
 offset=position%rowpx
 rows=[row for row in records(n,'wrpl') if selected=='all' or row[3].get('mission')==selected]
 if wr:
  corrections=dict(db.execute('select id,result from confirmed where n=?',(n,)))
  for _,i,y,m in rows:
   if y[1]==None and i in corrections:
    y[1]=corrections[i];m['report']=True
 datebtn.config(text=day.strftime('%d.%m.%Y  ▾'))
 global day_kd
 x,c,s=summary(rows,day,snap)
 day_kd=values(x)[4]
 note.config(text=s if n else 'Выберите игрока в боковом меню')
 sky.itemconfigure(heading,text='ИСТОРИЯ' if archive else 'СЕГОДНЯ')
 sky.itemconfigure(todaylabel,text='│   '+str(day.day)+' '+'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()[day.month-1]+' '+str(day.year))


 for q,i in zip(nums,order):
  if q.value!=values(x)[i]:q.value=values(x)[i];paint_num(q)
 sets=[m['crafts'] for st,_,_,m in rows if st[:10]==str(day)]
 matches=[y for st,_,y,_ in rows if st[:10]==str(day)]
 paint_award()
 keyboard=None
 cancel('dates')
 clearfeed()
 entries=[j for j in reversed(range(len(rows))) if rows[j][0][:10]==str(day)]
 viewkey=key_now
 viewids={rows[j][1]:i for i,j in enumerate(entries)}
 feedhint()
 scroll_to(viewids[anchor]*rowpx+offset if anchor in viewids else 0)
 if not sets:
  if not n:title,message='Выберите игрока','Нажмите стрелку рядом с ником или выберите папку повторов'
  elif day!=date.today():
   title='Нет сохранённых боёв' if selected=='all' else 'Нет боёв в режиме «'+modes[selected]+'»'
   message='Выберите другую дату или режим'
  elif not running:title,message='Автообновление на паузе','Возобновите проверку повторов в боковом меню'
  elif not profile(n)[0] or not profile(n)[0].is_dir():title,message='Папка повторов недоступна','Выберите папку Replays в боковом меню'
  elif selected!='all':title,message='Сегодня нет боёв в режиме «'+modes[selected]+'»','Выберите «Все» или сыграйте бой в этом режиме'
  else:title,message='Сегодня пока нет боёв','Сыграй первый бой — статистика появится автоматически'
  emptytitle.config(text=title);emptytext.config(text=message)
  empty.place(relx=.5,rely=.5,anchor='center');empty.lift()
 else:empty.place_forget()
 nextday.config(state='normal' if day<date.today() else 'disabled',disabledforeground=muted)
 if archive:draw_graph()
def draw_graph():
 cancel('dates')
 cancel('datesHover');graph.active_cell=None
 graph.delete('all');ground(graph);width=graph.winfo_width()/15
 roundbox(graph,1,1,graph.winfo_width()-1,125,14,'','#3a4147')
 for y in (22,57,92):graph.create_line(10,y,graph.winfo_width()-10,y,fill='#29394c',dash=(3,5))
 days=[day+timedelta(days=i) for i in range(-7,8)]
 if getattr(graph,'source',None) is not rows or getattr(graph,'date',None)!=(day,snap):
  graph.source=rows;graph.date=day,snap;graph.data=[summary(rows,d,snap)[0] for d in days]
 data=graph.data
 scale=70/max([1]+[max(y[0],y[2]) for y in data if y])
 for i,(d,y) in enumerate(zip(days,data)):
  a=width*(i+.5)
  def txt(x,h,z,col):graph.create_text(x,h,text=z,fill=col,font=(navfont,9))
  if d==day:
   roundbox(graph,a-width*.48,3,a+width*.48,123,9,'#173139','#33605f')
   graph.create_line(a-width*.42+10,111,a+width*.42-10,111,width=22,capstyle='round',fill='#21494f')
   graph.create_line(a-width*.29,2,a+width*.29,2,width=2,capstyle='round',fill=mint)
  if d>date.today():txt(a,110,d.strftime('%d.%m'),'#526379');continue
  txt(a,110,d.strftime('%d.%m'),mint if d==day else fg if d==date.today() else muted)
  if y is None:txt(a,60,'—',muted)
  else:
   for j,col in enumerate((blue,mint)):
    v=y[j*2];u=a+12*(2*j-1);b=92-scale*v
    if v:
     radius=min(5,(92-b)/2)
     graph.create_rectangle(u-7,b+radius,u+7,92,fill=col,outline='')
     graph.create_line(u-7+radius,b+radius,u+7-radius,b+radius,fill=col,width=radius*2,capstyle='round')
    txt(u,b-10,v,col)
kd_rule='K/D = сумма убийств / сумма смертей.\nЕсли смертей нет, K/D равен числу убийств.'
tip=t.Label(root,bg='#202328',fg='#ffca68',highlightthickness=1,highlightbackground='#976b2f',padx=12,pady=7,justify='left',font=('Bahnschrift',10))
def graphday(x):
 return day+timedelta(days=min(14,max(0,int(x*15/max(1,graph.winfo_width()))))-7)
def graphtext(x):
 d=graphday(x)
 if d>date.today():return d.strftime('%d.%m.%Y')+'  ·  Будущая дата'


 total=summary(rows,d,False)[0]
 return d.strftime('%d.%m.%Y')+'    ·    K/D   '+values(total)[4]+('\n'+kd_rule if total and not total[3] else '')
def hidetip(event=None):
 tip.place_forget()
def hover(event):
 w=event.widget
 if w==history and not hasattr(history,'height'):return hidetip()
 if w==history and centers[3]-px(5)<=event.x<centers[4]-px(48):
  index=under(event.y)
  if index==None:return hidetip()
  item=entries[index]
  tip.config(text='Набор  ·  '+', '.join(rows[int(item)][3].get('crafts',[])) if rows[int(item)][3].get('crafts') else 'Набор неизвестен',wraplength=px(430))
 elif w==history and (abs(event.x-centers[6])>px(30) or under(event.y)==None):return hidetip()
 else:tip.configure(wraplength=0,text=graphtext(event.x) if w==graph else kd_rule)
 x=min(root.winfo_width()-tip.winfo_reqwidth()-6,event.x_root-root.winfo_rootx()+12)
 y=event.y_root-root.winfo_rooty()+18
 if y+tip.winfo_reqheight()>root.winfo_height():y-=tip.winfo_reqheight()+30
 tip.place(x=max(0,x),y=y);tip.lift()
kdcard=nums[order.index(4)]
for widget in [graph,history,kdcard,*kdcard.winfo_children()]:
 widget.bind('<Motion>',hover)
 widget.bind('<Leave>',hidetip)
 widget.bind('<ButtonPress-1>',hidetip,add='+')
history.bind('<Motion>',track,add='+')
history.bind('<Leave>',lambda e:track(),add='+')
def modehint(q):
 tip.config(text=q.hint)
 tip.place(x=min(root.winfo_width()-tip.winfo_reqwidth()//2-5,q.winfo_rootx()-root.winfo_rootx()+q.winfo_width()//2),y=q.winfo_rooty()-root.winfo_rooty()+q.winfo_height()+3,anchor='n')
 tip.lift()
for q in list(filters.values())[1:]:
 for event in ('<Enter>','<FocusIn>'):q.bind(event,lambda e:modehint(e.widget),add="+")
 for event in ('<Leave>','<FocusOut>','<Button-1>'):q.bind(event,hidetip,add="+")

nickvar=t.StringVar();nick.config(textvariable=nickvar);nickvar.trace_add('write',render)
nick.bind('<<Paste>>',lambda e:root.after_idle(render))
graph.bind('<Configure>',lambda e:defer('chart',95,draw_graph))
graph.config(cursor='hand2')
def selectgraph(e):
 graph.focus_set()
 d=graphday(e.x)
 if d<=date.today():choose(d)
def stepgraph(delta):
 hidetip()
 choose(day+timedelta(days=delta))
 return 'break'
graph.config(takefocus=True)
graph.bind('<Button-1>',selectgraph)
graph.bind('<Left>',lambda e:stepgraph(-1))
graph.bind('<Right>',lambda e:stepgraph(1))
graph.bind('<Shift-MouseWheel>',lambda e:stepgraph(-1 if e.delta>0 else 1))

from tkinter.font import families
navfont='Segoe UI Variable' if 'Segoe UI Variable' in families(root) else 'Segoe UI'
for b in nav.winfo_children():
 b.underlay=header_art
 b.config(font=(navfont,10,'bold'),pady=6,padx=11)
def date_hover(e):
 i=int(e.x*15/max(1,graph.winfo_width()))
 if getattr(graph,'active_cell',None)==i:return
 graph.active_cell=i
 graph.delete('rim')
 def draw(u):
  graph.delete('rim')
  if i!=None:
   w=graph.winfo_width()/15
   roundbox(graph,i*w+3,3,(i+1)*w-3,123,9,'',mix(panel,mint,u*.65),tags='rim')
 animate('datesHover',130,draw)
graph.bind('<Motion>',date_hover,add='+')
graph.bind('<Leave>',lambda e:(cancel('datesHover'),graph.delete('rim'),setattr(graph,'active_cell',None)),add='+')
datebtn.config(text=day.strftime('%d.%m.%Y  ▾'))
pref=home/'player.txt'
def remember():
 pref.write_text(nickvar.get().strip(),encoding='utf8')
import hangar_hud
def hud_metrics():
 n=nickvar.get().strip()
 if not n:return None
 start=date.today().isoformat()
 cachekey=n,start,db.total_changes
 if getattr(hud_metrics,'key',None)!=cachekey:
  scores=[json.loads(z)[0] for z, in db.execute("select data from log where n=? and k='wrpl' and stamp>=? and stamp<?",(n,start,(date.today()+timedelta(days=1)).isoformat())) if z]
  total=[len(scores),None,sum(q[2] for q in scores),sum(q[3] for q in scores)]
  stats=values(total)
  hud_metrics.result=tuple(stats[i] for i in (4,5,0,2,3))
  hud_metrics.key=cachekey
 return hud_metrics.result
hud=hangar_hud.Controller(root,side,rail,home,hud_metrics,navfont)
hud.place_button=editor_nav
top_switch=hud.startup
top_switch.bind('<Configure>',dock_shape,add='+')
side.bind('<Configure>',lambda e:root.after_idle(dock_shape),add='+')
from diary_tray import Tray
tray=Tray(root)
if start_hidden:tray.hide()
tray_button=rail(button(side,'Свернуть в трей',tray.hide),False,5)
def exit_diary():
 try:
  if getattr(hud,"editor",None):hud.editor.dispose()
  tray.close()
  hud.stop()
  backup()
  remember()
 finally:
  db.close()
  root.destroy()
root.protocol('WM_DELETE_WINDOW',exit_diary)
existing=db.execute("select n from log where k='wrpl' order by stamp desc limit 1").fetchone()
nickvar.trace_add('write',resetwr)
saved=pref.read_text(encoding='utf8').strip() if pref.exists() else ''
known={n.casefold():n for n in player_names()}
nickvar.set(known.get(saved.casefold()) or (existing[0] if existing else initial_player()) or saved)
nickvar.trace_add('write',lambda *args:remember() if __name__=='__main__' else None)
wr=True
switch(False)
nick.focus_set()
render()
if __name__=='__main__':tick();root.mainloop()
