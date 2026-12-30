import sqlite3,os,zipfile,tempfile,re
from contextlib import closing
from datetime import date
TAG=b'WT Diary verified backup v1'
def checked(raw):
 with closing(sqlite3.connect(':memory:')) as check:
  check.deserialize(raw)
  if check.execute('pragma quick_check').fetchone()!=('ok',):raise sqlite3.DatabaseError('backup check')
  return set(check.execute('select n,k,id from log'))
def read(file):
 with zipfile.ZipFile(file) as z:
  if z.comment!=TAG or z.namelist()!=['diary.db']:raise ValueError('unknown archive')
  return z.read('diary.db')
def save(db,home,day=None):
 day=day or date.today()
 folder=home/'Backups'
 folder.mkdir(exist_ok=True)
 if folder.is_symlink() or folder.resolve().parent!=home.resolve():raise OSError('unexpected folder')
 dest=folder/f'WTDiary-{day.isoformat()}.zip'
 with closing(sqlite3.connect(':memory:')) as snap:
  db.backup(snap)
  raw=snap.serialize()
  total=snap.execute('select count(*) from log').fetchone()[0]
 if not total:return
 try:
  with tempfile.NamedTemporaryFile(dir=folder,delete=False,suffix='.tmp') as tmp:
   path=tmp.name
   with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
    z.comment=TAG
    z.writestr('diary.db',raw)
   tmp.flush();os.fsync(tmp.fileno())
  restored=read(path)
  if restored!=raw:raise OSError('verification failed')
  ids=checked(restored)
  if len(ids)!=total:raise OSError('count mismatch')
  if dest.exists():
   if dest.is_symlink() or not checked(read(dest))<=ids:raise OSError('previous history protected')
  os.replace(path,dest)
 finally:
  if 'path' in locals() and os.path.exists(path):os.unlink(path)
 archives=sorted((f for f in folder.iterdir() if re.fullmatch(r'WTDiary-[0-9]{4}-[0-9]{2}-[0-9]{2}\.zip',f.name) and f.name<=dest.name and not f.is_symlink()),reverse=True)
 for old in archives[7:]:
  try:
   if checked(read(old))<=ids:old.unlink()
  except (ValueError,sqlite3.Error,zipfile.BadZipFile,OSError):continue
