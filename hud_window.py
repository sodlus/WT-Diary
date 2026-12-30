"""Find the game by Windows process-list metadata only. Never open a process."""
import ctypes as c,time,re,threading
from ctypes import wintypes as wt
from hangar_hud import u,ptr
k=c.WinDLL('kernel32',use_last_error=True)
k.CreateToolhelp32Snapshot.restype=ptr
class Entry(c.Structure):
 _fields_=[('size',wt.DWORD),('usage',wt.DWORD),('pid',wt.DWORD),('heap',c.c_size_t),('mod',wt.DWORD),('threads',wt.DWORD),('parent',wt.DWORD),('priority',wt.LONG),('flags',wt.DWORD),('name',wt.WCHAR*260)]
cache=threading.local()
def games():
 now=time.monotonic()
 if now<getattr(cache,'until',0):return cache.ids
 snap=ptr(k.CreateToolhelp32Snapshot(2,0))
 if snap.value in (None,ptr(-1).value):return None
 ids=set()
 try:
  e=Entry();e.size=c.sizeof(e)
  ok=k.Process32FirstW(snap,c.byref(e))
  if not ok:return None
  while ok:
   if e.name.lower()=='aces.exe':ids.add(e.pid)
   ok=k.Process32NextW(snap,c.byref(e))
 finally:k.CloseHandle(snap)
 cache.ids=ids;cache.until=now+1
 return ids
def pid(h):
 v=wt.DWORD();u.GetWindowThreadProcessId(h,c.byref(v));return v.value
def identify(h):
 name=c.create_unicode_buffer(256)
 dagor=bool(u.GetClassNameW(h,name,256)) and name.value.lower().startswith('dagorwclass')
 if not dagor and pid(h) not in (games() or ()):return False
 name.value='';u.GetWindowTextW(h,name,256)
 title=name.value.strip()
 if dagor and re.fullmatch(r'War Thunder \(DirectX (?:11|12), 64bit\)',title):return True
 return pid(h) in (games() or ()) and (dagor or bool(re.match(r'^War\s*Thunder\b',title,re.I)))
def reason():
 ids=games()
 if ids is None:return 'Список приложений Windows недоступен'
 if not ids:return 'Клиент aces.exe не найден. Запустите игру на этом ПК.'
 results=[]
 @c.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM)
 def inspect(hwnd,_):
  h=ptr(hwnd)
  if pid(h) not in ids or not u.IsWindowVisible(h):return True
  if u.IsIconic(h):results.append((2,'Игра свёрнута'))
  elif not identify(h):results.append((1,'Окно aces.exe не опознано'))
  elif hwnd!=u.GetForegroundWindow():results.append((3,'Игра открыта в фоне. Перейдите в ангар через Alt+Tab.'))
  else:
   r=wt.RECT()
   if not u.GetClientRect(h,c.byref(r)):msg='Не удалось получить размер окна игры'
   elif r.right<1024 or r.bottom<640:msg=f'Окно {r.right}×{r.bottom} меньше 1024×640'
   elif not u.GetDpiForWindow(h):msg='Windows не вернула DPI игры'
   else:msg='Игра в фокусе'
   results.append((4,msg))
  return True
 u.EnumWindows(inspect,0)
 return max(results,default=(0,'aces.exe найден, видимого окна пока нет'))[1]
