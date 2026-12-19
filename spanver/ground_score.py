"""Local, frozen source-first multilingual classifier. No question or sample identity."""
from pathlib import Path
import json
import os
import math
from .claim_inference import tasks
from .support_windows import _HEADER

class Ground:
    def __init__(self,path):
        if os.name=='nt' and os.environ.get('ORT_DLL_PATH'):
            self._runtime=os.add_dll_directory(os.environ['ORT_DLL_PATH'])
        import onnxruntime as ort
        from tokenizers import Tokenizer
        path=Path(path)
        meta=json.loads((path/'config.json').read_text('utf8'))
        if meta['id2label']!={'0':'UNSUPPORTED','1':'SUPPORTED'}:
            raise ValueError('unexpected NLI labels')
        cfg=ort.SessionOptions()
        cfg.inter_op_num_threads=1
        cfg.intra_op_num_threads=2
        cfg.add_session_config_entry('session.intra_op.allow_spinning','0')
        self.net=ort.InferenceSession(str(path/'model_quantized.onnx'),cfg,providers=['CPUExecutionProvider'])
        self.tok=Tokenizer.from_file(str(path/'tokenizer.json'))
        self.tok.enable_truncation(max_length=512)
        self.tok.no_padding()

    def score(self,d,a):
        import numpy as np
        enc=self.tok.encode(d,a)
        xx=np.asarray([enc.ids],dtype=np.int64)
        logits=self.net.run(['logits'],dict(input_ids=xx,attention_mask=np.ones_like(xx)))[0][0]
        return 1/(1+math.exp(float(logits[1]-logits[0])))

    def claims(self,a,d):
        normalized=_HEADER.sub('',d).strip()
        for j,(l,r,context,s) in enumerate(tasks(a,d)):
            source=normalized if len(normalized)<1150 else context
            yield [l,r,self.score(source,s)]
