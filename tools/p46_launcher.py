"""Only synthetic fixture diagnostics, surface errors on Checks API."""
import subprocess,sys
p=subprocess.run(sys.argv[1:],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace')
print(p.stdout,flush=True)
if p.returncode:
    print('::error title=P46-Fixture-Failure::'+p.stdout[-3000:].replace('%','%25').replace('\r','%0D').replace('\n','%0A'),flush=True)
sys.exit(p.returncode)
