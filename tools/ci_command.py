"""Capture a short CI delivery command's exit status as public JSON evidence.

Never hides failures or shells a string. Only use with non-secret delivery
commands (e.g. release publication), not authentication or protected datasets.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools.protocol_common import provenance, write_json


def main(argv=None):
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('command',nargs=argparse.REMAINDER)
    a=p.parse_args(argv);command=a.command[1:] if a.command[:1]==['--'] else a.command
    if not command:p.error('command required')
    result=subprocess.run(command,capture_output=True,text=True)
    print(result.stdout,end='');print(result.stderr,end='',file=sys.stderr)
    write_json(a.output,{'provenance':provenance(),'command_name':command[0],'returncode':result.returncode,
                        'stdout_tail':result.stdout[-4000:],'stderr_tail':result.stderr[-4000:],'all_pass':result.returncode==0})
    if result.returncode:
        message=(result.stderr or result.stdout or 'command failed')[-3000:]
        print('::error::'+message.replace('%','%25').replace('\r','%0D').replace('\n','%0A'))
    return result.returncode


if __name__=='__main__':raise SystemExit(main())
