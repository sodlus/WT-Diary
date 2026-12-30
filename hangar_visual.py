"""Only two narrow static UI bands. Temporary colour classes stay in memory."""
from hangar_anchors import sample,window
from hangar_match import BUILTIN,signatures
from functools import lru_cache

# Relative to a centred 1280x720 client, y measured from bottom.
regions=((100,138,159,38),(232,133,654,38))
def bounds(state):
 _,w,h,_=state
 k=min(w/1280,h/720)
 return [(round(w/2+(x-640)*k),h-round(y*k),round(a*k),round(b*k)) for x,y,a,b in regions]

def detect(state,reference,hint=None):
 if not state:return None,'Нет фокуса'
 if state[1:3]==(2560,1440):
  sig=signatures(state)
  if not sig:return None,'Нет сигнала игры'
  if [v for v,n in sig] in (BUILTIN,reference):return (0,0,100),'Ангар найден'
 boxes=bounds(state)
 def read(buf,w,h):
  x,y,a,b=regions[0 if w==boxes[0][2] else 1]
  src=memoryview(buf).cast('B')
  cols=[4*int((i+.5)*w/a) for i in range(a)]
  offsets=[4*w*int((j+.5)*h/b) for j in range(b)]
  @lru_cache(None)
  def color(i,j):
   if not (0<=i<a and 0<=j<b):return '-'
   pos=offsets[j]+cols[i]
   blue,g,r=src[pos],src[pos+1],src[pos+2]
   if r>90 and r>g*1.35 and r>blue*1.32:return 'R'
   if blue>85 and blue>r*1.37 and blue>g*1.07:return 'B'
   if r>120 and g>100 and blue<min(r,g)*.74:return 'Y'
   if g>63 and g>r*1.32 and g>blue*1.08:return 'G'
   if min(r,g,blue)>139 and max(r,g,blue)-min(r,g,blue)<65:return 'W'
   if max(r,g,blue)<90:return 'D'
   return '-'
  # Do not keep any references to the GDI buffer after the callback.
  if x==100:
   out=bytearray(a*b)
   for j,off in enumerate(offsets):
    for i,c in enumerate(cols):
     p=off+c
     out[j*a+i]=(src[p]*2+src[p+1]*5+src[p+2])//8
   src.release()
   return out
  def test(dx,dy,scale):
   def spot(x,y,target):
    i=round(640+(x-640)*scale/100+dx)-232;j=round(133-(720-y)*scale/100+dy)
    return sum(color(i+u,j+v) in target for u,v in ((0,0),(-1,0),(1,0),(0,1),(0,-1)))>=3
   if not spot(395,606,'R') or not spot(586,606,'R'):return False
   if not (spot(701,606,'B') and spot(710,606,'R')):return False
   if not (spot(637,606,'G') and spot(646,606,'R')):return False
   checks=(spot(513,604,'W') and spot(520,606,'R'),spot(313,606,'R') or spot(321,606,'R'),
           spot(773,603,'B') and spot(782,609,'B'),spot(841,606,'W') or spot(848,606,'W'),
           spot(441,604,'RB') or spot(446,606,'R'),spot(263,604,'RB') or spot(270,606,'RW'))
   return sum(checks)>=4
  matches=[]
  if hint and test(*hint):matches.append(hint)
  for scale in (100,99,101,98,102,97,103,96,104,95,105,94,106):
   for dy in (0,-2,2,-4,4,-6,6,-8,8):
    for dx in (0,-1,1,-2,2,-3,3,-4,4,-6,6,-8,8):
     if test(dx,dy,scale):matches.append((dx,dy,scale))
    if len(matches)>=6:break
   if len(matches)>=6:break
  color.cache_clear();src.release()
  return matches
 result=sample(boxes,state,read)
 if not result:return None,'Нет сигнала игры'
 text,flags=result
 if not flags:return None,'Не видны флаги'
 for dx,dy,scale in flags:
  for shift in (0,-2,2):
   j=round(138-118*scale/100+dy+shift)
   center=round(640-459*scale/100+dx)-100
   half=round(34*scale/100)
   if not (half+26<=center<159-half-26 and 6<=j<32):continue
   def ink(a,b):
    return [max(text[row*159+i] for row in range(j-5,j+5))-min(text[row*159+i] for row in range(j-5,j+5)) for i in range(a,b)]
   letters=ink(center-half,center+half)
   if not 19<=sum(v>=35 for v in letters)<=2*half:continue
   if any(sum(v>30 for v in letters[i:i+15])<3 for i in (0,17,34,len(letters)-15)):continue
   left=ink(center-half-26,center-half-2)
   right=ink(center+half+2,center+half+26)
   if min(sum(v>58 for v in part) for part in (left,right))<7:continue
   if sum(v<115 for row in range(j-5,j+5) for v in text[row*159+center-half:row*159+center+half])<half*11:continue
   return (dx,dy,scale),'Ангар найден'
 return None,'Не видна кнопка'
