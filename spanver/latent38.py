"""Live local inference for a fixed probe of the multilingual encoder."""
from .alignment38 import enhanced,Alignment
from .probe38 import embedded
from .readout38 import matrix
from .fact38 import Source
from .grounds38 import scores
from .support38 import attach,guard_scores

def loaded(home,graph,threads):
    return Alignment(home,enhanced(graph),threads)

def features(runtime,answer,document):
    context=Source(document)
    log,aligned,states=runtime.net.features(answer,context)
    m=matrix(answer,document,context,dict(top=log))
    m=embedded(log,aligned,states,m)
    z=scores(m)
    if runtime.guard is not None:
        attach(z,m,[guard_scores(runtime.guard,answer,context)])
    return context,m,z
