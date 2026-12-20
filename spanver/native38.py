"""Recover a native CPU graph in memory from the compressed parameters.
The transformer uses single precision arithmetic after expansion.
"""
import io
import struct
import zlib
from .fact38 import checksum
from .floating38 import unpack,Engine
from pathlib import Path

EMBEDDING='b27122439556ca836eef0a134e3bc28de4654988c979e13657f2261c65c0a7cc'
SIZE=1116115064

def native(params,layout):
    import numpy as np
    src=unpack(params)
    f=io.BytesIO(zlib.decompress(Path(layout).read_bytes()))
    out=io.BytesIO()
    while True:
        chunk,offset,size=struct.unpack('<III',f.read(12))
        out.write(f.read(chunk))
        if size==0:break
        if offset+size>len(src):raise ValueError('layout offset')
        for i in range(offset,offset+size,2**22):
            x=np.frombuffer(src,offset=i,count=min(offset+size-i,2**22)//2,dtype='<f2')
            out.write(x.astype('<f4').tobytes())
    if out.tell()!=SIZE or f.read(1):raise ValueError('bad native graph')
    return out.getvalue()


class Native(Engine):
    def __init__(self,root,raw,threads=4):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        from .fact38 import ASSETS
        tok=Path(root)/'tokenizer.json'
        if checksum(tok)!=ASSETS['tokenizer.json']:raise ValueError("Corrupt vocabulary")
        self.np=np
        self.tok=Tokenizer.from_file(str(tok))
        self.tok.no_padding()
        self.tok.no_truncation()
        self.bos=self.tok.token_to_id('[CLS]')
        self.sep=self.tok.token_to_id('[SEP]')
        cfg=ort.SessionOptions()
        cfg.intra_op_num_threads=threads
        cfg.inter_op_num_threads=1
        cfg.add_session_config_entry('session.intra_op.allow_spinning','0')
        cfg.log_severity_level=3
        self.net=ort.InferenceSession(raw,sess_options=cfg,providers=['CPUExecutionProvider'])
        self.calls=0
