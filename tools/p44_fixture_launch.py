"""Expose failure diagnostics for the public synthetic integration fixture only."""
import json, subprocess, sys
p=subprocess.run([sys.executable,'-B','tools/p44_three_arm_fixture.py'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace')
print(p.stdout,flush=True)
if p.returncode:
    text=p.stdout[-3000:].replace('%','%25').replace('\r','%0D').replace('\n','%0A')
    print('::error title=P44-Fixture-Failure::'+text,flush=True)
sys.exit(p.returncode)
