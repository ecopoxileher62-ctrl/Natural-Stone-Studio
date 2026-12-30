from pathlib import Path
import os,sys,subprocess,shutil,tempfile,hashlib,json
root=Path(sys.argv[1])
env={**os.environ,"PYTHONPATH":"","QT_QPA_PLATFORM":"windows","PATH":os.environ["SystemRoot"]+"/system32;"+os.environ["SystemRoot"]}
with tempfile.TemporaryDirectory() as directory:
    env["LOCALAPPDATA"]=directory
    vbs=["cscript.exe","//nologo",str(root/"启动软件.vbs"),"--check"]
    bat=["cmd.exe","/d","/c","启动软件_带控制台.bat","--workbench-check"]
    for cmd in (vbs,bat):
        subprocess.run(cmd,cwd=root,env=env,check=True,timeout=90,stdin=subprocess.DEVNULL)
        print(cmd[0],"PASS")
    log=Path(directory)/"Natural Stone Studio"/"startup.log"
    assert log.exists()
    stub=Path(directory)/"incomplete"
    stub.mkdir()
    shutil.copyfile(root/"启动软件.vbs",stub/"启动软件.vbs")
    assert subprocess.run(["cscript.exe","//nologo",str(stub/"启动软件.vbs"),"--check"],cwd=stub,env=env,timeout=20).returncode!=0
    print("incomplete extraction rejected")
    subprocess.run(vbs,cwd=root,env=env,check=True,timeout=90)
    print("full extraction restart PASS")
    files=json.loads((root/"PACKAGE-MANIFEST.json").read_bytes())["files"]
    for item in files:
        path=root/item["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest()==item["sha256"],path
    print("verified",len(files))
