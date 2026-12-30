from pathlib import Path
import ctypes,os,re,winreg,time
import replay
def discover():
 paths=[Path(os.environ['LOCALAPPDATA'])/'WarThunder/Replays']
 steam=[]
 try:
  with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as key:
   steam.append(Path(winreg.QueryValueEx(key,'SteamPath')[0]))
 except OSError:pass
 for d in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
  drive=Path(d+':/')
  if ctypes.windll.kernel32.GetDriveTypeW(str(drive))!=3:continue
  for sub in ('WarThunder','War Thunder','Games/WarThunder','Games/War Thunder','Program Files/War Thunder','Program Files (x86)/WarThunder','Program Files (x86)/War Thunder'):
   paths.append(drive/sub/'Replays')
  steam.extend(drive/x for x in ('Steam','SteamLibrary','Program Files (x86)/Steam','Program Files/Steam'))
 for base in set(steam):
  try:
   v=(base/'steamapps/libraryfolders.vdf').read_text('utf8',errors='replace')
   steam.extend(Path(x.replace(chr(92)*2,chr(92))) for x in re.findall(r'"path"\s*"([^"]+)"',v) if re.match(r'^[A-Za-z]:',x))
  except OSError:pass
 for base in set(steam):
  common=base/'steamapps/common'
  names=['War Thunder','WarThunder']
  try:
   text=(base/'steamapps/appmanifest_236390.acf').read_text('utf8',errors='replace')
   names.extend(re.findall(r'"installdir"\s*"([\w .-]+)"',text))
  except OSError:pass
  paths.extend(common/name/'Replays' for name in names if name not in ('.','..'))
 return list(dict.fromkeys(p for p in paths if p.is_dir()))
def files(folder):
 return [p for p in folder.iterdir() if p.suffix.lower()=='.wrpl' and p.is_file()]
catalog={}
def inspect(folders,target=''):
 best=None;authors=set();high=(-1,-1,-1)
 for folder in folders:
  try:entries=files(folder)
  except OSError:continue
  local={}
  hits=0;latest=0
  for p in entries:
   try:
    st=p.stat()
    if time.time()-st.st_mtime<5:continue
    n,i,s,x,m=replay.parse_file(p)
    authors.add((n,m['uid']))
    local[n]=max(local.get(n,0),st.st_mtime)
    if not target or target.casefold()==n.casefold():
     hits+=1;latest=max(latest,st.st_mtime)
   except replay.ReplayError as exc:
    if exc.author:local.setdefault(exc.author,0)
   except (ValueError,KeyError,TypeError,IndexError,replay.struct.error,AttributeError,OSError,OverflowError):continue
  catalog[folder]=local
  score=(hits,latest,len(entries))
  if score>high:best=folder;high=score
 return best,authors
