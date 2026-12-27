from pathlib import Path
import os,sys,shutil,cProfile,pstats,json
root=Path(__file__).resolve().parent
if __name__=='__main__':
    import planar_worker,curve_trial,shared_seam_runtime as runtime,planar_joint
    folder=root/sys.argv[1]
    folder.mkdir()
    for name in ['request.json','source.dxf']:
        shutil.copyfile(root.parent/'G4-31-EXIT/faster/C1800/1'/name,folder/name)
    os.environ['NSS_FIXED_SEED_TEST']='1'
    def profile(fn,tag):
        def wrap(*args,**kwargs):
            prof=cProfile.Profile()
            if tag=='coordinate':
                (folder/'input.json').write_text(json.dumps(args[:6]),encoding='utf8')
                old=kwargs['progress']
                def progress(msg):
                    old(msg)
                    if '（32/' in msg:
                        prof.disable()
                        dump('sample')
                        prof.enable()
                kwargs['progress']=progress
            def dump(name):
                with (folder/(name+'.txt')).open('w') as f:
                    stats=pstats.Stats(prof,stream=f).strip_dirs()
                    stats.sort_stats('cumulative').print_stats(60)
                    stats.sort_stats('tottime').print_stats(40)
            result=prof.runcall(fn,*args,**kwargs)
            dump(tag)
            return result
        return wrap
    runtime.coordinate=profile(runtime.coordinate,'coordinate')
    planar_joint.repair_narrow_seams=profile(planar_joint.repair_narrow_seams,'repair')
    planar_worker.generate(folder)
