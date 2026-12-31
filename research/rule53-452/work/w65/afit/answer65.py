"""Exact inference for the answer head of ref61, portable IEEE-754 version."""
import struct
def load(buffer):
    flag,n,count,ntree=struct.unpack_from('<4sHHH',buffer,0)
    if flag!=b'R65A' or not (n>0 and count and ntree==192):raise ValueError('invalid header')
    leaves=tuple(struct.iter_unpack('<ddd',buffer[10:10+24*count]))
    trees=[]
    pos=10+24*count
    for _ in range(ntree):
        m=struct.unpack_from('<H',buffer,pos)[0];pos+=2
        tree=[]
        for j in range(m):
            feature,index=struct.unpack_from('<BH',buffer,pos);pos+=3
            if feature==255:
                tree.append((-1,leaves[index],0.))
            else:
                if not (feature<n and j+1<index<m):raise ValueError('invalid children')
                tree.append((feature,index,struct.unpack_from('<d',buffer,pos)[0]))
                pos+=8
        trees.append(tuple(tree))
    if pos!=len(buffer):raise ValueError('trailing data')
    return struct.Struct('<%df'%n),tuple(trees)
def estimate(weights,vector):
    fmt,trees=weights
    x=fmt.unpack(fmt.pack(*vector))
    a=b=c=0.
    for t in trees:
        node=0
        while True:
            col,index,cut=t[node]
            if col<0:break
            node=node+1 if x[col]<=cut else index
        a+=index[0];b+=index[1];c+=index[2]
    m=len(trees)
    return a/m,b/m,c/m
