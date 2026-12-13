"""Test-only adapter; never installed as a top-level fetcher module."""
import sys
from gtdataloader.compat import fetcher as _implementation

if __name__ == "__main__":
    _implementation.main()
else:
    sys.modules[__name__] = _implementation
