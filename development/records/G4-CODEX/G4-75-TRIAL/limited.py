"""Launch the check with administrator group disabled and privileges removed."""
import ctypes as c,sys,subprocess,os
from pathlib import Path
from ctypes.wintypes import HANDLE,DWORD
a=c.WinDLL("advapi32",use_last_error=True)
k=c.WinDLL("kernel32",use_last_error=True)
def check(result):
    if not result:
        raise c.WinError(c.get_last_error())
class Group(c.Structure):
    _fields_=[("sid",c.c_void_p),("flags",DWORD)]
class Info(c.Structure):
    _fields_=[("process",HANDLE),("thread",HANDLE),("pid",DWORD),("tid",DWORD)]
token,limited=HANDLE(),HANDLE()
check(a.OpenProcessToken(HANDLE(-1),0x000b,c.byref(token)))
sid=c.c_void_p()
check(a.ConvertStringSidToSidW("S-1-5-32-544",c.byref(sid)))
check(a.CreateRestrictedToken(token,1,1,c.byref(Group(sid,0)),0,None,0,None,c.byref(limited)))
start=c.create_string_buffer(104)
start[0]=104
pi=Info()
base=Path(__file__).resolve().parent
exe=Path(sys.argv[1])/"python/python.exe"
cmd=c.create_unicode_buffer(subprocess.list2cmdline([str(exe),"-B",str(base/"standard.py"),str(base/"standard.log")]))
os.environ.pop("PYTHONPATH",None)
os.environ["QT_QPA_PLATFORM"]="windows"
os.environ["PATH"]=os.environ["SystemRoot"]+"/system32"
check(a.CreateProcessAsUserW(limited,str(exe),cmd,None,None,False,0x08000000,None,str(base),start,c.byref(pi)))
assert k.WaitForSingleObject(HANDLE(pi.process),90000)==0
code=DWORD()
check(k.GetExitCodeProcess(HANDLE(pi.process),c.byref(code)))
print(code.value);sys.exit(code.value)


