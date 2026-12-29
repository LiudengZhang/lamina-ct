"""Reuse a bounded ZYX window during one local repair on a read-only scan."""

import numpy as np


class Window:
    """Cache one spatial box, never materializing the scan as a whole.

    The first phase pass samples long normals. Its bounding box typically
    contains the next passes and the editor's local CT sections. Reads that
    escape it replace the box, or bypass caching if they exceed the budget.
    """

    def __init__(self, array, max_bytes=128 * 1024**2):
        self.array = array
        self.shape = array.shape
        self.dtype = array.dtype
        self.max_bytes = max_bytes
        self._window = None
        self.hits = 0
        self.reads = 0
        self.bytes_read = 0

    def __getitem__(self, key):
        if (
            not isinstance(key, tuple)
            or len(key) != 3
            or not all(isinstance(s, slice) and s.step in (None, 1) for s in key)
        ):
            raise TypeError("Expected three contiguous ZYX slices")
        pairs = [s.indices(n)[:2] for s, n in zip(key, self.shape, strict=True)]
        lo, hi = np.array(pairs, dtype=np.int64).T
        if np.any(hi <= lo):
            return self.array[key]
        if (
            self._window is not None
            and (lo >= self._lo).all()
            and (hi <= self._hi).all()
        ):
            self.hits += 1
            return self._window[tuple(map(slice, lo - self._lo, hi - self._lo))]
        self.reads += 1
        self._window = None
        block = self.array[key]
        self.bytes_read += block.nbytes
        if block.nbytes <= self.max_bytes:
            self._lo, self._hi = lo, hi
            self._window = block
        return block
