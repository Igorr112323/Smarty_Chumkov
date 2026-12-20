"""Offline frozen inference entry point, independent of training and evaluation."""
from __future__ import annotations
from functools import lru_cache
import hashlib,json,os,pkgutil
from pathlib import Path
import threading
import zlib
import numpy as np
from .fact38 import Source,checksum
from .grounds38 import scores,activate,pick
from .readout38 import matrix,apply
from .support38 import guard_engine,guard_scores,attach
from .module import predict_type


def resource(name):
    return pkgutil.get_data('spanver',name)


class Verifier:
    def __init__(self,home,spec=None,models=None):
        self.home=Path(home)
        data=spec or json.loads(resource('release38.json'))
        self.config=data['settings']
        self.label=data['id']
        if os.name=='nt' and os.environ.get('SPANVER_MSVC'):
            self.runtime=os.add_dll_directory(os.environ['SPANVER_MSVC'])
        for filename,key in data['assets'].items():
            if Path(filename).name!=filename or checksum(self.home/filename)!=key:
                raise ValueError('Некорректный файл параметров модели')
        self.models={}
        for label,digest in data['heads'].items():
            block=models[label]if models is not None else resource('heads38/'+label+'.z')
            if hashlib.sha256(block).hexdigest()!=digest:raise ValueError('Не совпадает контрольная сумма модели')
            self.models[label]=json.loads(zlib.decompress(block))
        self.net=None
        self.guard=None
        if self.config['encoder']=='native':
            from .native38 import Native,native
            graph=native(self.home/'embedding8.data',self.home/'native.layout')
            if hashlib.sha256(graph).hexdigest()!=data['expanded']:raise ValueError('Ошибка целостности графа')
            self.net=Native(self.home,graph,self.config['threads'])
            del graph
        elif self.config['encoder']=='embed8':
            from .floating38 import Engine,unpack
            self.net=Engine(self.home,unpack(self.home/'embedding8.data'),self.config['threads'])
        elif self.config['encoder']=='signed':
            from .fact38 import Entailment
            self.net=Entailment(self.home,self.config['threads'])
        else:raise ValueError('Неизвестный вариант кодировщика')
        if self.config.get('guard'):
            self.guard=guard_engine(self.home,self.config['threads'])
        self.lock=threading.RLock()

    def features(self,a,d):
        src=Source(d)
        views={'top':self.net.run(a,src,kind='top',limit=224)}
        mat=matrix(a,d,src,views)
        values={s:apply(mat,self.models[s])for s in self.config.get('experts',[])}
        channels=scores(mat,values)
        if self.guard is not None:
            q=guard_scores(self.guard,a,src,mode=self.config.get('context','bridge'),limit=self.config.get('context_limit',320))
            attach(channels,mat,[q])
        return src,mat,channels

    def decide(self,a,d):
        src,mat,channels=self.features(a,d)
        cfg=self.config
        rule=cfg['policy']
        cut=rule['threshold']
        if cfg['mode']=='anchors':
            from .anchors38 import infer
            strength,boxes=infer(mat,channels,rule)
            return [(l,h,float(strength[0]))for l,h in boxes[0]]
        if cfg['mode']=='pooled':
            from .pool38 import infer
            strength,boxes,_=infer(mat,channels,rule)
            return [(l,h,float(strength[0]))for l,h in boxes[0]]
        if cfg['mode']=='region':
            from .regions38 import confidence,estimate,proposals
            values=[]
            for name in cfg['regions']:
                b,i,p=estimate(a,d,src,mat,channels,self.models['region-'+name])
                if values and not (np.array_equal(b,ref_b) and np.array_equal(i,ref_i)):
                    raise ValueError('Несовместимые множества кандидатов')
                ref_b,ref_i=b,i
                values.append(p)
            out=np.average(values,axis=0,weights=cfg.get('blend'))
            risk,boxes=proposals(b,i,out,rule['utility'],rule['policy'])
            t=float(confidence(risk,channels,mat,rule['gate'])[0])
            return [(l,h,t)for l,h in boxes[0]] if t>=cut else []
        if cfg['mode']=='independent':
            s,b=pick(mat,channels,rule['kind'],rule['strategy'])
            return [(int(l),int(h),float(t)) for (l,h),t in zip(b,s) if t>=cut]
        raise ValueError('Неизвестное правило выбора фрагментов')

    def predict(self,answer,document):
        """Use only the two strings. Inclusive Unicode offsets. No shared example state."""
        if not isinstance(answer,str)or not isinstance(document,str)or not answer.strip()or not document.strip():
            raise ValueError('Требуются непустой ответ и документ')
        if max(len(answer),len(document))>2000000 or '\0'in answer+document:raise ValueError('Недопустимый ввод')
        if len(answer)>20000 or len(document)>200000:
            from .evidence34 import long_spans
            result=long_spans(answer,document)
            if not all(type(t['start'])is int and type(t['end'])is int and 0<=t['start']<=t['end']<len(answer)
                       and 0.<=t['risk']<=1. and 0.<=t['confidence']<=1. for t in result):
                raise ValueError('Ошибка локализации потоковой обработки')
            return result
        with self.lock:
            regions=self.decide(answer,document)
        spans=[]
        for l,r,t in regions:
            if not 0<=l<=r<len(answer)or not np.isfinite(t):raise ValueError('Ошибка локализации')
            q=round(max(0.,min(1.,t)),6)
            spans.append(dict(start=int(l),end=int(r),risk=q,confidence=q,type=predict_type(answer[l:r+1],1.-q)))
        return spans


@lru_cache(maxsize=1)
def engine(home):
    return Verifier(home)


def verify_frozen(answer,document,home):
    from .answer_risk import attach as finish
    from .share_calibration import estimate
    runtime=engine(str(Path(home).resolve()))
    spans=runtime.predict(answer,document)
    share,meta=estimate(answer,document)
    return finish(dict(spans=spans,ai_share=share,meta=dict(answer_len=len(answer),doc_len=len(document),
        n_spans=len(spans),backend='model',method=runtime.label,**meta)))
