"""Ponto de entrada para ``python -m buscador``."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
