import struct
def decode(b):
 pos=1
 def take(n):
  nonlocal pos
  pos+=n
  if pos>len(b):raise ValueError
  return b[pos-n:pos]
 def num():
  v=0
  for j in range(5):
   x=take(1)[0];v|=(x&127)<<(7*j)
   if x<128:return v
  raise ValueError
 if b[0]!=1:raise ValueError
 count=num();names=take(num()).split(b'\0')
 nb=num();np=num();data=take(num())
 params=[]
 for j in range(np):
  k,x=struct.unpack('<II',take(8));t=k>>24;k=names[k&0xffffff].decode()
  if t==1:x=(names[x&0x7fffffff] if x>>31 else data[x:].split(b'\0',1)[0]).decode(errors='replace')
  elif t==12:x=struct.unpack_from('<Q',data,x)[0]
  params.append((k,x))
 blocks=[];i=0
 for j in range(nb):
  name=num();n=num();c=num();start=num() if c else 0
  blocks.append((names[name-1].decode() if name else '',dict(params[i:i+n]),range(start,start+c)))
  i+=n
 return blocks
from datetime import datetime
import time
def mission_type(head):
 path=head[136:264].split(b'\0')[0].lower()
 for kind in (b'tanks',b'planes'):
  if path.startswith(b'gamedata/missions/cta/'+kind+b'/'):return kind.decode()
 return 'other'
class ReplayError(ValueError):
 def __init__(self,reason,author=None):
  super().__init__(reason)
  self.reason=reason;self.author=author

def custom_room(head):
 # Client ReplayHeader.gameMode. Do not infer from player count or chapter.
 return (len(head)>=1234 and head[:8]==bytes.fromhex('e5ac0010378c0100')
         and struct.unpack_from('<I',head,964)[0]==12)

def parse_file(path):
 import re
 with path.open('rb') as f:
  head=f.read(1234)
  if len(head)!=1234:raise ReplayError('Неполный заголовок')
  if head[:4]!=bytes.fromhex('e5ac0010'):raise ReplayError('Неизвестный формат WRPL')
  off=struct.unpack_from('<I',head,684)[0]
  size=path.stat().st_size
  if not off or off>=size:raise ReplayError('Нет блока итогов')
  if off<1234 or size-off>2000000:raise ReplayError('Необычный размер блока итогов')
  f.seek(off)
  try:blocks=decode(f.read(2000000));root=blocks[0][1]
  except (ValueError,IndexError,struct.error,OverflowError):raise ReplayError('Формат итогов не поддерживается')
 uid=str(root.get('authorUserId',''));n=root.get('author')
 if not isinstance(n,str) or not n.strip() or not uid.isdecimal() or not int(uid):raise ReplayError('Нет автора или ID')
 n=n.strip()
 own=[x for k,x,c in blocks if k=='player' and str(x.get('userId'))==uid]
 if len(own)!=1:raise ReplayError('Нет однозначной записи автора по ID',n)
 x=own[0]
 sid=int.from_bytes(head[732:740],'little')
 if not sid:raise ReplayError('Нет ID боя',n)
 match=re.fullmatch(r'#?([0-9]{4}[.\-][0-9]{2}[.\-][0-9]{2})[ _]([0-9]{2}[.\-][0-9]{2}[.\-][0-9]{2})(?: [(][0-9]+[)])?',path.stem)
 if not match:raise ReplayError('Нет даты и времени в имени файла',n)
 try:stamp=datetime.strptime(' '.join(match.groups()).replace('-','.'),'%Y.%m.%d %H.%M.%S')
 except ValueError:raise ReplayError('Некорректная дата в имени',n)
 try:start=datetime.fromtimestamp(struct.unpack_from('<I',head,908)[0])
 except (OSError,ValueError,OverflowError):raise ReplayError('Некорректная дата начала',n)
 if not 0<=(stamp-start).total_seconds()<86400:raise ReplayError('Время файла и начала боя расходится',n)
 lineup=[];country=None;ranks={};mode=head[968:1096].split(b'\0')[0].decode('ascii','replace')
 for k,y,c in blocks:
  if k=='__int_'+uid:
   country=y.get('country')
   if not isinstance(country,str):country=None
   for j in c:
    if blocks[j][0]=='crafts':lineup=list(blocks[j][1].values())
    if blocks[j][0]=='crafts_info':
     for idx in blocks[j][2]:
      unit=blocks[idx][1];name=unit.get('name');rank=unit.get('mrank')
      if isinstance(name,str) and type(rank)==int and 0<=rank<=60:
       ranks[name]=rank if name not in ranks or ranks[name]==rank else None
   if not ranks or None in ranks.values() or set(ranks)!=set(lineup) or max(ranks.values())!=y.get('mrank'):ranks={}
 stats=[x.get(key) for key in ('kills','groundKills','navalKills','deaths')]
 if any(type(z)!=int or not 0<=z<10000 for z in stats):raise ReplayError('Нет полных счётчиков убийств и смертей',n)
 win={'success':1,'fail':0}.get(root.get('status'))
 return n,format(sid,'x'),stamp.strftime('%Y-%m-%d %H:%M:%S'),[1,win,sum(stats[:3]),stats[3]],dict(start=str(start),crafts=lineup,stats=stats,uid=uid,country=country,ranks=ranks,mode=mode,mission=mission_type(head),custom=custom_room(head))
