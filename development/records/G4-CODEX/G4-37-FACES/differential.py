from pathlib import Path
p=Path(__file__).with_name('families.py')
s=p.read_text(encoding='utf-8-sig')
s=s.replace('    row=counts[family]', '''    expected=not runtime._owner_violations(*args)
    assert result==expected,(family,args[2],result,expected)
    row=counts[family]''')
exec(s)
assert sum(row[0] for row in counts.values())==2795
print('2795 owner checks exact vs complete diagnostics')
