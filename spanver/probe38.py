"""Feature adapter for supervised probes of a frozen multilingual encoder.

The only context used to normalize a claim is its own answer. Train-only
normalization constants are part of the serialized regression weights.
"""
import numpy as np

def expand(m,features):
    out=dict(m)
    owner=m['I']
    for table,key in [('X','names'),('U','unit_names')]:
        arr=features[table].astype('f4')
        dense=features[table+'d'].reshape(len(arr),-1).astype('f4')
        if arr.shape[1]!=216 or dense.shape[1]!=3*768:raise ValueError('unexpected shape')
        names=list(m[key]);blocks=[m[table],arr,dense]
        names.extend('S%d'%i for i in range(arr.shape[1]))
        names.extend('V%d'%i for i in range(dense.shape[1]))
        if table=='U':
            # Differences against the mean of all units and against
            # the answer, considering only representations of this pair.
            counts=np.bincount(owner)
            means=np.zeros((len(counts),arr.shape[1]),dtype=np.float64)
            np.add.at(means,owner,arr)
            centered=arr-(means/counts[:,None])[owner]
            for label,value in [('I',centered),('D',arr-features['X'][owner])]:
                names.extend(label+str(i)for i in range(arr.shape[1]))
                blocks.append(value.astype('f4'))
        out[key]=np.asarray(names)
        out[table]=np.concatenate(blocks,axis=1)
    return out


def embedded(log,aligned,vectors,m):
    from .alignment38 import expand as matched
    arr,dense=matched(log,np.column_stack([aligned,np.asarray(log,dtype='f4')[:,2:]]),vectors,m)
    return expand(m,dict(X=arr[:1],U=arr[1:],Xd=dense[:1],Ud=dense[1:]))


def soft_views(z,raw):
    """Expose learned probabilities to the pre-existing decision layer."""
    for channel,values in zip(z,raw):
        for i,k in enumerate(('risk','shape','coverage','distinct','local')):
            channel['probe_'+k]=values[:,i]
    return z


def conclude(m,z,models,weights):
    from .explain38 import hypotheses,combined,predict
    outputs={name:predict(m,z,params)for name,params in models.items()}
    merged=combined(outputs,weights)
    soft_views(z,merged['mix'])
    hypotheses(m,z,merged)
    return merged
