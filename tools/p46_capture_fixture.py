"""Capture *public synthetic fixture* tables, never protected data."""
import json, runpy, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from tools import p43_held_features as component
assert len(sys.argv)==3 and sys.argv[1] in ('p43','p44')
kind,target=sys.argv[1],Path(sys.argv[2]); original=component.reconstruct; captured=[]
def intercept(*args,**kwargs):
    result=original(*args,**kwargs);captured.append(result[0]);return result
component.reconstruct=intercept
runpy.run_path(str(ROOT/('tools/p43_fixture_model.py' if kind=='p43' else 'tools/p44_three_arm_fixture.py')),run_name='__main__')
assert len(captured)==1 and set(captured[0])=={'public-example-1'}
target.parent.mkdir(parents=True,exist_ok=True)
target.write_text(json.dumps(captured[0],ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n')
