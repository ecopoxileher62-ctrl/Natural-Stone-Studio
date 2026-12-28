from pathlib import Path
import sys,ctypes,runpy,os,traceback
base=Path(__file__).resolve().parent
with (base/"verify.log").open("w",encoding="utf8",buffering=1) as f:
    sys.stdout=sys.stderr=f
    try:
        assert not ctypes.windll.shell32.IsUserAnAdmin()
        print("non-admin ZIP PASS")
        os.environ["PATH"]=os.environ["SystemRoot"]+"/system32;"+os.environ["SystemRoot"]
        os.environ.pop("PYTHONPATH",None)
        os.environ["QT_QPA_PLATFORM"]="windows"
        sys.argv=[str(base/"check.py"),"verify"]
        runpy.run_path(sys.argv[0],run_name="__main__")
    except BaseException:
        traceback.print_exc()
        raise SystemExit(1)
