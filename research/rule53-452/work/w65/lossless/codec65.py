"""Fixed portable profile for generic JSON byte streams."""
if __package__:
    from .write65 import pack
    from .decode65 import decode
else:
    from write65 import pack
    from decode65 import decode

PROFILE = (2,3,2,2)


def encode(raw_bytes):
    return pack(raw_bytes, PROFILE)
