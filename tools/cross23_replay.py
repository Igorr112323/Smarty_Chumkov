"""Rebuild the reports and all predictions from frozen input-only views. Run with asserts."""
from importlib import import_module
from tools.cross23_meter import measure
import sys

def main():
    if not __debug__:raise RuntimeError('Assertions must be enabled')
    for name in sys.argv[1:] or ['local','join','focus','place','consensus','cost','guard','jury','snap']:
        if name not in ('local','join','focus','place','consensus','cost','guard','jury','snap'):raise ValueError(name)
        mod=import_module('tools.cross23_'+name)
        def run(tag,m,bags):
            # Do not write temporary decision tables into the model input directory.
            if name=='local':return mod.produce(tag,m,bags)
            state=mod.collect(tag,m,bags)
            return lambda cfg:mod.predict(state,cfg)
        print('family',name,flush=True)
        measure(name,run)
if __name__=='__main__':main()
