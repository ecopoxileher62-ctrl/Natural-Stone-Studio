from application.build_windows_trial import build
from pathlib import Path
import sys,subprocess,os
pkg=Path(sys.argv[1])
try:
    build(pkg.parent,Path(sys.base_prefix),Path("."))
except FileExistsError:
    print("existing package protected")
else:
    raise AssertionError()
env=dict(os.environ,QT_QPA_PLATFORM="windows",PYTHONPATH="",PATH=os.environ["SystemRoot"]+"/system32")
r=subprocess.run(["cmd.exe","/d","/c","启动软件_带控制台.bat","--workbench-check"],cwd=pkg,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=60)
print("batch exit",r.returncode, r.stdout[-300:],r.stderr[-300:])
assert r.returncode==0 and (pkg/"运行日志.txt").exists()
