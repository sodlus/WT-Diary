"""Per-device static control fingerprints. No frames are retained."""
import json, time, math
from hangar_anchors import sample

def areas(state):
 _,w,h,_=state
 k=min(w/1280,h/720)
 return [(round(w/2+(x-640)*k),h-round(y*k),round(a*k),round(b*k)) for x,y,a,b in ((103,140,151,38),(105,37,106,32))]

def feature(buf,w,h,detail=None):
 # Compact histogram of vertical and horizontal contrast; no pixel values saved.
 src=memoryview(buf).cast('B')
 cols=[4*int((i+.5)*w/96) for i in range(96)]
 rows=[4*w*int((i+.5)*h/24) for i in range(24)]
 vals=[(src[r+x]+2*src[r+x+1]+src[r+x+2])//4 for r in rows for x in cols]
 src.release()
 lo,hi=min(vals),max(vals)
 if detail is not None:detail.append((lo,hi))
 if hi-lo<12:return 'blank'
 if hi-lo<90 or lo>75:
  vals=[round((v-lo)*90/(hi-lo)) for v in vals]
 best=None
 for y in range(24):
  strip=vals[y*96:(y+1)*96]
  transitions=sum(abs(a-b)>26 for a,b in zip(strip,strip[1:]))
  if best is None or transitions>best[0]:best=(transitions,y)
 count,mid=best
 if count<9 or not 3<=mid<=20:return None
 top=max(0,mid-5);bottom=min(24,mid+6)
 # Groups of horizontal edges and gaps across the label.
 vector=[]
 for x in range(0,96,3):
  value=0
  for y in range(top,bottom):
   for j in range(max(1,x),x+3):
    i=y*96+j
    value+=min(3,abs(vals[i]-vals[i-1])//20)
  vector.append(min(15,value//3))
 if sum(v>=3 for v in vector)<7 or sum(v==15 for v in vector)>22:return None
 if hi-lo<28 and sum(v>=45 for v in vals)<46:return None
 return vector

def distance(a,b):
 return sum(abs(x-y) for x,y in zip(a,b))/max(1,sum(max(x,y) for x,y in zip(a,b)))


def strips(state):
 _,w,h,_=state
 k=min(w/1280,h/720)
 x=max(0,round(w/2-710*k))
 return [(x,max(math.ceil(.8*h),h-round(y*k)),round(520*k),round(n*k)) for y,n in ((144,74),(58,57))]

def valid(boxes,state):
 return isinstance(boxes,list) and len(boxes)==2 and all(
  isinstance(b,(tuple,list)) and len(b)==4 and all(type(i)==int for i in b)
  and x<=b[0] and y<=b[1] and 0<b[2]<=w*.45 and 0<b[3]<=h*.75
  and b[0]+b[2]<=x+w and b[1]+b[3]<=y+h
  for b,(x,y,w,h) in zip(boxes,strips(state)))

def locate(state,read=None,stats=None):
 zones=strips(state)
 k=min(state[1]/1280,state[2]/720)
 def edges(buf,w,h):
  m=memoryview(buf).cast('B')
  rows=[]
  for y in range(round(h/k)):
   offset=4*w*min(h-1,int((y+.5)*k))
   line=[(m[i]+2*m[i+1]+m[i+2])//4 for i in (offset+4*min(w-1,int((x+.5)*k)) for x in range(520))]
   ordered=sorted(line)
   limit=max(10,min(24,(ordered[-12]-ordered[11])//3))
   pref=[0]
   for a,b in zip(line,line[1:]):pref.append(pref[-1]+(abs(a-b)>=limit))
   rows.append(pref)
  if stats is not None:stats.append(max(r[-1] for r in rows))
  m.release()
  return rows
 data=(read or sample)(zones,state,edges)
 if not data:return None
 best=0;result=None
 for width in (120,108,132,96,144,84,156,168):
  unit=width/120
  a,b,c,d,e=[round(i*unit) for i in (19,25,95,24,70)]
  for x in range(4,515-width,2):
   lower=max(((r[x+e]-r[x+d]+min(6,r[x+a]-r[x]),y) for y,r in enumerate(data[1]) if 12<=y<=45 and r[x+a]-r[x]>=3 and r[x+e]-r[x+d]>=9),default=None)
   if not lower:continue
   for y,r in enumerate(data[0]):
    if not 12<=y<=62:continue
    middle=r[x+c]-r[x+b]
    if middle<14:continue
    # Require both flanking marks as well as a separate lower icon and label.
    nearby=data[0][y-3:y+4]
    flank=min(max(t[x+a]-t[x] for t in nearby),max(t[x+width]-t[x+width-a] for t in nearby))
    if flank<2:continue
    score=middle+lower[0]+min(5,flank)-.09*abs(width-120)-.12*(abs(y-26)+abs(lower[1]-36))
    if score>best:
     boxes=[(zx+round((x-3)*k),zy+round((mid-11)*k),round((length+6)*k),round(22*k)) for (zx,zy,_,_),mid,length in zip(zones,(y,lower[1]),(width,e))]
     if valid(boxes,state):best=score;result=boxes
 return result

class Controls:
 def __init__(self,path):
  self.slow=False;self.cancel=None
  self.backend='GDI';self.stream=None;self.stats=[]
  self.path=path;self.saved=None;self.found=None;self.retry=0
  self.ref=None;self.candidate=None;self.hits=0
  try:
   value=json.loads(path.read_text('utf8'))
   if isinstance(value,dict):
    if value.get('backend')=='WGC':self.backend='WGC'
    self.saved=value['areas'];value=value['features']
   if isinstance(value,list) and len(value)==2 and all(isinstance(v,list) and len(v)==32 and all(type(i)==int and 0<=i<=15 for i in v) for v in value):self.ref=value
  except (OSError,ValueError,KeyError):pass
 def reset(self):
  self.hits=0;self.candidate=None
 def close(self):
  if self.stream:self.stream.close();self.stream=None
 def evaluate(self,state,learn,choice=None):
  mode=choice if learn and choice else self.backend
  if learn:self.slow=False
  if self.stream and self.stream.dead:
   if not self.stream.error.startswith('WGC · запуск не удался'):
    if time.monotonic()<getattr(self,'restart_after',0):return False,self.stream.error
    self.restart_after=time.monotonic()+1
    self.close();self.reset();self.found=None;self.retry=0
  if self.stream and self.stream.slow!=self.slow:self.close()
  if mode=='WGC' and not self.stream:
   from hangar_wgc import Stream
   self.stream=Stream(state,self.slow,self.cancel)
  if mode!='WGC':self.close()
  self.mode=mode
  read=self.stream.sample if self.stream else sample
  ranges=[]
  if not learn:self.found=None;self.retry=0
  if learn and self.found is None and time.monotonic()>=self.retry:
   self.retry=time.monotonic()+1
   self.stats=[]
   self.found=locate(state,read,self.stats)
   if self.found:
    self.detail=mode+' · обе кнопки найдены, проверяю совпадения'
    return False,'Проверка кнопок'
  boxes=self.found if learn else self.saved
  if boxes is not None and not valid(boxes,state):return False,'Повторите настройку'
  import ctypes
  ctypes.set_last_error(0)
  pair=read(boxes or areas(state),state,lambda buf,w,h:feature(buf,w,h,ranges))
  code=ctypes.get_last_error()
  self.detail=' · '.join((f'{state[1]}×{state[2]}',f'DPI {state[3]}'))
  self.detail=mode+' · '+self.detail
  if len(self.stats)==2:self.detail+='\nПоиск по двум полосам · максимум границ в строке '+str(self.stats)
  if not pair and not self.stream and code:self.detail+=f'\nGDI · Win32 {code} · '+ctypes.FormatError(code).strip()
  if self.stream and self.stream.control:
   self.detail+='\n'+('Запрошен режим без рамки. Решение принимает Windows.' if self.stream.border_requested else 'Рамка по настройкам Windows.')
  if not pair and self.stream:self.detail+='\n'+self.stream.error
  if pair and len(ranges)==2:
   for index,(label,(lo,hi),value) in enumerate(zip(('Исследования','Наборы'),ranges,pair)):
    desc='нет контраста' if value=='blank' else ('контуры есть' if value else 'контуры не найдены')
    if isinstance(value,list) and self.ref and not learn:
     desc='совпадает' if distance(value,self.ref[index])<=.22 else 'не совпадает'
    self.detail+=f'\n{label} — {lo}…{hi}, {desc}'
  else:self.detail+='\nWindows не вернула обе области окна.'
  if not pair or 'blank' in pair or not all(pair):
   if learn:self.found=None
   self.reset()
   if not pair:return False,'Нет сигнала игры'
   if pair.count('blank')==2:
    if len(self.stats)==2 and max(self.stats)>10:
     self.detail+='\nВ полосах есть контуры. Проверьте масштаб и видимость обеих кнопок.'
     return False,'Кнопки не найдены'
    if all(hi<=3 for lo,hi in ranges):self.detail+='\nОба участка чёрные. Причину по этим пикселям определить нельзя.'
    self.detail+='\nПроверьте ангар в оконном режиме без рамки. Если обе области остаются одноцветными, HUD будет скрыт.'
    return False,'Обе области пусты'
   if 'blank' in pair:
    self.detail+='\nПроверьте масштаб интерфейса и видимость обеих кнопок в главном ангаре.'
    return False,'Пусто · '+('Исследования' if pair[0]=='blank' else 'Наборы')
   return False,'Нет «Исследования»' if not pair[0] else 'Нет «Наборы»'
  if learn and not self.found:
   self.reset();return False,'Поиск двух кнопок'
  if distance(*pair)<.20:
   if learn:self.found=None
   self.reset();return False,'Кнопки не различимы'
  if learn:
   if not self.candidate or any(distance(a,b)>.19 for a,b in zip(pair,self.candidate)):
    self.candidate=pair;self.hits=1
   else:self.hits+=1
   return False,'Проверка кнопок'
  if not self.ref:return False,'Настроить кнопки'
  for a,b,title in zip(pair,self.ref,('Исследования','Наборы')):
   if distance(a,b)>.22:return False,'Нет «'+title+'»'
  return True,'Ангар найден'
 def commit(self):
  if self.hits<12:return False
  tmp=self.path.with_suffix('.tmp')
  tmp.write_text(json.dumps(dict(backend=self.mode,areas=self.found,features=self.candidate)),encoding='utf8')
  tmp.replace(self.path)
  self.backend=self.mode;self.saved=self.found;self.ref=self.candidate;self.reset()
  return True
