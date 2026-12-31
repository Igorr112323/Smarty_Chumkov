"""Read-only replay of the already chosen profile and its integrity checks."""
import os
import sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from proof65 import verify
from study65 import read, js, H, json

if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without optimization')
    summary=json.loads(read('complete.json','11037d9c09b22928f90ffa90207ab4de08885278ed22ee1145b8d8658d8083b1'))
    read('final-lock.json',summary['lock'])
    tag=str(sys.version_info.minor)
    saved=read('proof-'+tag+'.json',summary['cp3'+tag])
    result=js(verify())+b'\n'
    if result!=saved:
        raise ValueError('Expected the same proof')
    print('Verified',sys.version.split()[0],H(result))
