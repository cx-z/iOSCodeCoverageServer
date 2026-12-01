"""Bounded JaCoCo framing checks; class/probe semantics belong to the analyzer."""
import struct
from ioscoverage.storage.common import CoverageStoreError


def validate_exec(stream):
    """Rejects truncated or unknown blocks without running Java on the request thread."""
    def read(size):
        result = stream.read(size)
        if len(result) != size:
            raise ValueError()
        return result
    def utf():
        size = struct.unpack(">H", read(2))[0]
        read(size)
    try:
        if read(5) != bytes.fromhex("01c0c01007"):
            raise ValueError()
        sessions = 0
        while True:
            block = stream.read(1)
            if not block:
                break
            if block == b"\x01":
                if read(4) != bytes.fromhex("c0c01007"):
                    raise ValueError()
            elif block == b"\x10":
                utf(); read(16); sessions += 1
            elif block == b"\x11":
                read(8); utf(); count = 0
                for shift in range(0, 35, 7):
                    value = read(1)[0]
                    count |= (value & 127) << shift
                    if value < 128:
                        break
                else:
                    raise ValueError()
                if count > 10000000:
                    raise ValueError()
                remaining = (count + 7) // 8
                while remaining:
                    size = min(remaining, 65536); read(size); remaining -= size
            else:
                raise ValueError()
        if not sessions:
            raise ValueError()
    except (ValueError, struct.error):
        raise CoverageStoreError("invalid_jacoco_exec", "JaCoCo execution framing is invalid or truncated")
