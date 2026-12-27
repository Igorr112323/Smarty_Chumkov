"""Independent representation check after noticing differing native matrix hashes."""
from parity63 import *
def main():
    fn=functions()
    g,v,t,data=registry()
    q=fn.generate(t)[0]
    assert digest(q)==read(RUN/'audit/comparison.json')['differences']['available']['old']['sha256']
    x,y,w,groups=train_matrix(fn,t+q,{})
    def raw(dtype):
        return hashlib.sha256(x.astype('<f8',copy=False).tobytes()+
                     y.astype(dtype,copy=False).tobytes()+w.astype('<f8',copy=False).tobytes()).hexdigest()
    result=dict(utc=now(),features=x.shape,targets=len(y),types=list(map(str,(x.dtype,y.dtype,w.dtype))),
                y_int32=raw('<i4'),y_int64=raw('<i8'),np=np.__version__,
                x=hashlib.sha256(x.tobytes()).hexdigest(),w=hashlib.sha256(w.tobytes()).hexdigest())
    print(result,flush=True)
    lock(RUN/'parity/matrix_standardized.json',result)
if __name__=='__main__':main()
