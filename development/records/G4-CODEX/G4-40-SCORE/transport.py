import curve_trial
import parallel_seams as s
from multiprocessing.shared_memory import SharedMemory
block=SharedMemory(create=True,size=s._SLOT_SIZE*2)
try:
    large=bytes(s._SLOT_SIZE+1)
    data=[[None,("a",b"abcdefgh",{1:True}),("b",large,{})],None,None]
    empty=(None,None,None)
    def stub(replay):
        assert tuple(replay)==empty or replay==data
        return 1,2,data
    s.trial=stub
    slot=(block.name,0)
    _,_,stored=s._shared_trial(slot,empty)
    assert stored[0][1][1]==(0,8) and stored[0][2][1]==large
    s._shared_trial((block.name,1),empty)
    assert s._shared_trial(slot,stored)[2]==stored
    assert s._shared_trial((block.name+'missing',0),stored)[2]==data
    print("Shared slot, replay, overflow and missing arena fallback passed")
finally:
    block.close()
    block.unlink()
