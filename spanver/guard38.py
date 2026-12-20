"""Local multilingual source-grounding model. Never contact the model hub at runtime."""
from pathlib import Path
import io,struct,zlib,math
from .fact38 import checksum

TOKENIZER='6b99d3bf966298a637beb18cdd0ff760c73cc6e77bf5d354fd1ce14dd164f0ff'


def expand(archive):
    import numpy as np
    out=io.BytesIO()
    with Path(archive).open('rb') as f:
        while True:
            leading,count,width=struct.unpack('<III',f.read(12))
            out.write(f.read(leading))
            if count==0:break
            if width:
                for index in range(0,count,1024):
                    rows=min(1024,count-index)
                    scale=np.frombuffer(f.read(4*rows),dtype='<f4')
                    q=np.frombuffer(f.read(rows*width),dtype='i1').reshape(rows,width)
                    out.write((q*scale[:,None]).astype('<f4').tobytes())
            else:
                for index in range(0,count,2**20):
                    size=min(2**20,count-index)
                    out.write(np.frombuffer(f.read(2*size),dtype='<f2').astype('<f4').tobytes())
        if f.read(1):raise ValueError('extra data')
    return out.getvalue()


class Guard:
    def __init__(self,home,raw,threads=3):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.np=np
        tokenizer=zlib.decompress((Path(home)/'guard.tok').read_bytes())
        import hashlib
        if hashlib.sha256(tokenizer).hexdigest()!=TOKENIZER:raise ValueError('tokenizer digest')
        self.tok=Tokenizer.from_buffer(tokenizer)
        self.tok.no_truncation()
        self.tok.no_padding()
        opt=ort.SessionOptions()
        opt.intra_op_num_threads=threads
        opt.inter_op_num_threads=1
        opt.add_session_config_entry('session.intra_op.allow_spinning','0')
        opt.log_severity_level=3
        self.net=ort.InferenceSession(raw,sess_options=opt,providers=['CPUExecutionProvider'])
        self.keys={x.name for x in self.net.get_inputs()}
        self.calls=0
        self.limit=0

    def predict(self,premise,hypothesis,limit=512):
        if self.limit!=limit:
            self.tok.enable_truncation(max_length=limit,strategy='longest_first')
            self.limit=limit
        t=self.tok.encode(premise,hypothesis)
        m={'input_ids':t.ids,'attention_mask':t.attention_mask,'token_type_ids':t.type_ids}
        f={k:self.np.array([m[k]],dtype=self.np.int64) for k in self.keys}
        self.calls+=1
        y=self.net.run(None,f)[0][0]
        if len(y)!=2 or not self.np.isfinite(y).all():raise ValueError('grounding logits')
        return [round(float(z),6)for z in y]
