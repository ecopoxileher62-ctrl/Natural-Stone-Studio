"""Natural Stone Studio application-layer prototype (APP-01).

Isolated application prototype only. It consumes the frozen G1 Engine Port v1.0
contract and never imports or replaces Codex G2/G3 core geometry code.
"""

import sys

# The console code page of a Chinese Windows installation is GBK. The
# application prints Chinese and unit symbols, so the console streams are
# switched to UTF-8 with replacement instead of letting an unencodable
# character abort the process.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError, OSError):
        pass

__all__ = ["__version__"]
__version__ = "0.1.0-app01-prototype"
