"""Public XP interface. The implementation is assembled into product.py."""
def infer64(doc,answer,model):
    from .product import _linked_plugin64
    return _linked_plugin64().infer64(doc,answer,model)
def infer_channels64(doc,answer,model):
    from .product import _linked_plugin64
    return _linked_plugin64().infer_channels64(doc,answer,model)
