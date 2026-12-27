from summary import read,root,audit_joints
import extended,ezdxf
for c in extended.cases:
    assert c[-1].exists(), c
for name in ('small','standard','large'):
    audit_joints(read(root.parent/'G4-28-CONTROLS'/name/'1/layout.json'))
a,b=(ezdxf.readfile(root/f) for f in ('original.dxf','B43.dxf'))
assert a.units==b.units==4
assert len(a.modelspace())==len(b.modelspace())==1
x,y=a.modelspace()[0],b.modelspace()[0]
assert x.closed and y.closed and list(x.get_points())==list(y.get_points())
print('Input and prior layouts checked')
