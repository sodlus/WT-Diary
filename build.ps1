$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    $argsBuild = @("--onefile","--windowed","--name","WT Diary","--icon","WTDiary.ico","--add-data","WTDiary.ico:.", "--log-level","ERROR")
    $notice = python -c "import importlib.metadata as m; d=m.distribution('windows-capture'); print(next(str(d.locate_file(f)) for f in d.files if f.name in ('LICENCE','LICENSE')))"
    if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $notice)) { throw "Missing windows-capture license" }
    python -m PyInstaller @argsBuild --add-data "${notice}:windows-capture" diary.py
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
} finally { Pop-Location }
