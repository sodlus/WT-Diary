import ctypes as c, tkinter as tk, time, sys
from ctypes import wintypes as wt
from hangar_hud import Panel,u,ptr
u.MonitorFromWindow.restype=ptr
u.GetAncestor.restype=ptr
class Info(c.Structure):
 _fields_=[('size',wt.DWORD),('rect',wt.RECT),('work',wt.RECT),('flags',wt.DWORD)]

def geometry(hwnd,panel=None,position=None,style=None):
 h=ptr(hwnd);m=ptr(u.MonitorFromWindow(h,2));i=Info();i.size=c.sizeof(i)
 r=wt.RECT();p=wt.POINT()
 if not (u.GetMonitorInfoW(m,c.byref(i)) and u.GetClientRect(h,c.byref(r)) and u.ClientToScreen(h,c.byref(p))):return 'Координаты недоступны'
 a=i.rect;dpi=u.GetDpiForWindow(h)
 s=f'Экран {a.right-a.left}×{a.bottom-a.top} ({a.left}, {a.top}) · {dpi} DPI / {round(dpi/0.96)}%\nОкно {r.right}×{r.bottom} ({p.x}, {p.y})'
 if panel and u.IsWindowVisible(panel.h):
  q=wt.RECT()
  if not u.GetWindowRect(panel.h,c.byref(q)):return s+'\nНет координат HUD'
  l,t,x,y=q.left,q.top,q.right,q.bottom
  label='HUD Windows'
 else:
  from hud_position import offset
  dx,dy,a1,b1=offset(r.right,r.bottom,position,style)
  l=p.x+dx;t=p.y+dy;x=l+a1;y=t+b1
  label='План HUD'
 inside=a.left<=l<x<=a.right and a.top<=t<y<=a.bottom and p.x<=l<x<=p.x+r.right and p.y<=t<y<=p.y+r.bottom
 return s+f'\n{label} ({l}, {t}) · {x-l}×{y-t} · '+('в границах' if inside else 'выходит за границы')

def report(owner,preview):
 m=owner.monitor
 lines=['WT Diary · HUD  /  Windows '+str(sys.getwindowsversion().build),preview,'Режим · '+('Всегда при открытой игре' if owner.style['always'] else 'Только в ангаре')]
 if not m:lines.append('HUD отключён. Включите его в боковом меню для проверки игры.')
 else:
  lines.append('Состояние · '+m.note)
  if not m.thread.is_alive():lines.append('Поток HUD остановлен')
  if not m.payload:lines.append('Нет данных игрока. Проверьте выбранный ник.')
  lines.append('Окно · '+(m.focus_info or 'Проверяю наличие игры…'))
  lines.append(('Фокус игры не зафиксирован' if not m.seen else f'Игра была активна {int(time.monotonic()-m.seen)} с назад')+f' · проверок {m.attempts}')
  if m.last_issue:lines.append('Последняя помеха · '+m.last_issue)
  lines.append(m.snapshot or 'Нет замера. Оставьте это окно открытым, перейдите в главный ангар на 10 секунд и вернитесь через Alt+Tab.')
  if m.outcome:lines.append(m.outcome)
 return '\n'.join(lines)

def show(owner):
 if getattr(owner,'diag',None) and owner.diag.winfo_exists():
  owner.diag.lift();owner.diag.focus_set();return
 d=owner.diag=tk.Toplevel(owner.root);d.title('WT Diary · Проверка HUD');d.transient(owner.root)
 bg='#11161c';fg='#f4f3f1';accent='#ffb73b'
 d.configure(bg=bg,padx=16,pady=12)
 try:
  from pathlib import Path
  d.iconbitmap(str(Path(__file__).with_name('WTDiary.ico')))
 except tk.TclError:pass
 tk.Frame(d,bg=accent,height=2).pack(fill='x',pady=(0,9))
 font=('Bahnschrift',10)
 tk.Label(d,text='ПРОВЕРКА HUD',bg=bg,fg=fg,font=('Impact',17)).pack(anchor='w')
 slot=tk.Frame(d,bg='#21262c',height=74,width=420);slot.pack(fill='x',pady=8);slot.pack_propagate(False)
 tk.Label(slot,text='Здесь появится тестовая панель',font=font,bg='#21262c',fg='#c2c6ca').pack(expand=True)
 tk.Label(d,text='Включите HUD, откройте ангар на 10 секунд и вернитесь сюда.\nТест панели не подтверждает её видимость поверх игры.',font=font,bg=bg,fg='#c2c6ca',justify='left').pack(anchor='w')
 modes=tk.Frame(d,bg=bg);modes.pack(fill='x',pady=4)
 def select(always):
  import json
  from tkinter import messagebox
  if always==owner.style['always']:return
  style=dict(owner.style,always=always)
  try:
   tmp=owner.posfile.with_suffix('.tmp')
   tmp.write_text(json.dumps(dict(pos=owner.position,style=style)),encoding='utf8')
   tmp.replace(owner.posfile)
  except OSError:
   messagebox.showerror('HUD','Не удалось сохранить режим.',parent=d);return
  owner.style=style
  if owner.monitor:
   owner.stop();owner.update()
  paint_mode()
 def paint_mode():
  for i,q in enumerate(modes.winfo_children()):
   active=bool(i)==owner.style['always']
   q.config(bg=accent if active else '#30353b',fg=bg if active else fg)
 for value,name in enumerate(('Только в ангаре','Всегда при открытой игре')):
  tk.Button(modes,text=name,command=lambda v=bool(value):select(v),activebackground=accent,activeforeground=bg,relief='flat',bd=0,font=font,cursor='hand2',pady=4).pack(side='left',fill='x',expand=True,padx=2)
 paint_mode()
 bar=tk.Frame(d,bg=bg);bar.pack(side='bottom',fill='x',pady=(8,0))
 box=tk.Text(d,width=67,height=16,font=font,bg='#181d22',fg=fg,relief='flat',wrap='word',padx=9,pady=8)
 scroll=tk.Canvas(d,width=10,highlightthickness=0,bg='#181d22',cursor='hand2')
 scroll.pack(side='right',fill='y')
 def thumb(first,last):
  h=scroll.winfo_height()
  scroll.delete('all')
  if float(last)-float(first)<.999:
   scroll.create_rectangle(2,float(first)*h,8,float(last)*h,fill='#ad8950',outline='')
 def seek(e):
  a,b=box.yview()
  box.yview_moveto(e.y/max(1,scroll.winfo_height())-(b-a)/2)
 scroll.bind('<Button-1>',seek);scroll.bind('<B1-Motion>',seek)
 scroll.bind('<Configure>',lambda e:thumb(*box.yview()))
 box.config(yscrollcommand=thumb);box.pack(fill='both',expand=True)
 d.pending=True;d.preview=None;d.result='Тест ещё не запущен';d.last=''
 def hide():
  if d.preview:d.preview.close();d.preview=None
 def preview():
  hide()
  if u.GetForegroundWindow()!=hwnd:d.result='Активируйте окно проверки и повторите тест';return
  try:
   d.pending=False
   panel=d.preview=Panel(2160,1215,owner.style);panel.paint(owner.metrics() or ('—',)*5)
   panel.show(slot.winfo_rootx()+(slot.winfo_width()+panel.width)//2+panel.dx,slot.winfo_rooty()+(slot.winfo_height()-panel.height)//2-panel.dy)
   d.result=('Тест · окно показано Windows' if u.IsWindowVisible(panel.h) else 'Тест · окно скрыто')+'\n'+geometry(hwnd,panel)
   d.until=time.monotonic()+5
  except Exception as e:hide();d.result='Ошибка теста · '+type(e).__name__
 def refresh():
  if d.pending and u.GetForegroundWindow()==hwnd:preview()
  if d.preview and (time.monotonic()>=d.until or u.GetForegroundWindow()!=hwnd):hide()
  if owner.monitor:owner.monitor.probe=time.monotonic()+3
  s=report(owner,d.result)
  if s!=d.last:
   d.last=s;box.config(state='normal');box.delete('1.0','end');box.insert('1.0',s);box.config(state='disabled')
  d.after(80 if d.preview else 400,refresh)
 def copy():
  try:
   d.clipboard_clear();d.clipboard_append(report(owner,d.result));button.config(text='Скопировано')
  except tk.TclError:button.config(text='Повторите')
  d.after(1800,lambda:button.config(text='Скопировать отчёт'))
 def action(text,fn,color):
  q=tk.Button(bar,text=text,command=fn,bg=color,fg=bg if color==accent else fg,activebackground='#ffc85a',font=font,cursor='hand2',relief='flat',padx=10,pady=6)
  q.pack(side='left',padx=(0,7));return q
 button=action('Скопировать отчёт',copy,accent)
 action('Тест панели',preview,'#30353b')
 if owner.monitor:action('Калибровка',lambda:(d.destroy(),owner.calibrate()),'#30353b')
 d.bind('<Destroy>',lambda e:hide() if e.widget==d else None)
 d.bind('<Escape>',lambda e:d.destroy())
 d.update_idletasks();hwnd=u.GetAncestor(ptr(d.winfo_id()),2)
 c.windll.dwmapi.DwmSetWindowAttribute(ptr(hwnd),20,c.byref(c.c_int(1)),4)
 d.geometry(f'{min(d.winfo_reqwidth(),d.winfo_screenwidth()-48)}x{min(d.winfo_reqheight(),d.winfo_screenheight()-100)}')
 d.lift();d.focus_set();d.after(150,refresh);d.bind('<FocusOut>',lambda e:hide() if u.GetForegroundWindow()!=hwnd else None)
