"""Restore the compact floating point encoder without networking or disk writes."""
import io
from pathlib import Path
import struct
from .fact38 import Entailment,checksum,ASSETS


def unpack(p):
    import numpy as np
    with Path(p).open('rb')as f:
        a,b=struct.unpack('<QQ',f.read(16))
        n,t=divmod(b-a,768*2)
        if not (0<a<b<558802560 and 248000<n<255000 and t==0):
            raise ValueError('malformed array dimensions')
        buf=io.BytesIO()
        buf.write(f.read(a))
        tail=f.read(558802560-b)
        for index in range(0,n,2048):
            count=min(n-index,2048)
            sc=np.frombuffer(f.read(4*count),dtype='<f4')
            q=np.frombuffer(f.read(768*count),dtype='i1').reshape(count,768)
            buf.write((q*sc[:,None]).astype('<f2').tobytes())
        buf.write(tail)
        if buf.tell()!=558802560 or f.read(1):
            raise ValueError('truncated or overlong encoder')
        return buf.getvalue()


class Engine(Entailment):
    def __init__(self,root,raw,threads=4):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        tokpath=Path(root)/'tokenizer.json'
        if checksum(tokpath)!=ASSETS['tokenizer.json']:raise ValueError("Corrupt vocabulary")
        self.np=np
        self.tok=Tokenizer.from_file(str(tokpath))
        self.tok.no_padding()
        self.tok.no_truncation()
        self.bos=self.tok.token_to_id('[CLS]')
        self.sep=self.tok.token_to_id('[SEP]')
        options=ort.SessionOptions()
        options.intra_op_num_threads=threads
        options.inter_op_num_threads=1
        options.add_session_config_entry('session.intra_op.allow_spinning','0')
        options.log_severity_level=3
        # The extended LayerNorm rewrite is invalid for this graph on ORT 1.23.2.
        options.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
        self.net=ort.InferenceSession(raw,sess_options=options,providers=['CPUExecutionProvider'])
        self.calls=0
