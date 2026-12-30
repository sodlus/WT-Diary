from hangar_anchors import window,sample
from hashlib import sha256
import time
BOXES=[(294,1193,136,20)]+[(left,1202,30,20) for left in (520,621,772,875,1024,1154,1268,1395,1540,1675)]
def mark(buf,w,h):
 bits=bytearray()
 for j in range(0,len(buf),4):
  b,g,r=buf[j],buf[j+1],buf[j+2]
  if w==136:bits.append(int(min(r,g,b)>=175))
  else:bits.append(1 if r>130 and r>b*1.5 and r>g*1.5 else 2 if b>100 and b>r*1.5 else 3 if r>145 and g>120 and b<95 else 0)
 return sha256(bits).hexdigest(),sum(bool(z) for z in bits)
BUILTIN=['f95550df77d8b704200a69bd4446c7bdf5933b35800bdeee6ed75b70170796c4', 'a7dec748de7691253825072032cb2a253a318dbcaeaaedb8647f527fa584db72', '7eb3e8f78ce3e07dc38652d8135528b823b2f86a2a3230bd68265a94338fa568', 'a78bd7bba2325200dc4ed505fc44248c385c2dbe3252deb6813bda01ca92bf3f', '983576415cb4de363ecf6bb7ad5462e26f08995180a302dfba1b9d60b9897096', '68ce1d8e6173a234ede2d2f9103193326a6ae372b7f650090d831664161e7bc7', '36c6c1a372e5d6e4f2b633451915b101af6449a53544e3e23dab7785fc082241', 'af1625e2394ed213d377b9956478c7e0d26eda6a414fabf2af9d2ce5f0e885ec', 'cef2b112753b42dd514fffe07827ee1a94a5c7c783b5cc0e432c0a888e52b1f9', '48d39635bc2b2c4f8053d0abb9dd46dec8378d444d34ca32d544f90e610c1752', '21f020cd9e71ab0f05e61401012a4516aee8b84334361a931e9982d33d0d6f60']
def boxes(state):
 _,w,h,_=state
 scale=min(w/2560,h/1440)
 left=(w-2560*scale)/2
 return [(round(left+x*scale),h-round(y*scale),round(width*scale),round(20*scale)) for x,y,width in ((294,247,136),(520,238,1185))]
def signatures(state):
 if not state:return None
 areas=boxes(state)
 def extract(buf,w,h):
  dest=136 if w==areas[0][2] else 1185
  if (w,h)!=(dest,20):
   import struct
   view=memoryview(buf).cast('B').cast('I')
   cols=[int((j+.5)*w/dest) for j in range(dest)]
   row=struct.Struct('<'+str(dest)+'I')
   buf=b''.join(row.pack(*(view[base+x] for x in cols)) for base in (int((j+.5)*h/20)*w for j in range(20)))
   w,h=dest,20
  if w==136:return mark(buf,w,h)
  parts=[]
  view=memoryview(buf).cast('B')
  for left,_,width,height in BOXES[1:]:
   offset=4*(left-520)
   block=bytearray().join(view[offset+y*w*4:offset+y*w*4+120] for y in range(height))
   parts.append(mark(block,width,height))
  return parts
 values=sample(areas,state,extract)
 if not values:return None
 return [values[0]]+values[1]

def plausible(found):
 if not found or len(found)!=11:return False
 counts=[n for _,n in found]
 expected=[285,412,357,600,404,132,600,200,400,584,204]
 return (100<=counts[0]<=700 and min(counts[1:])>=36 and
         sum(abs(x-y)<=155 for x,y in zip(counts[1:],expected[1:]))>=8 and
         len(set(key for key,n in found[1:]))>=5)
def profile(path,state):
 _,w,h,dpi=state
 return path.with_name(f'hangar-{w}x{h}-{dpi}.json')
def load(path,state):
 import json
 for file in (profile(path,state),path if state[1:]==(2560,1440,96) else None):
  if not file:continue
  try:
   sig=json.loads(file.read_text('utf8'))
   if isinstance(sig,list) and len(sig)==11 and all(isinstance(z,str) and len(z)==64 for z in sig):return sig
  except (OSError,ValueError):pass
 return BUILTIN
