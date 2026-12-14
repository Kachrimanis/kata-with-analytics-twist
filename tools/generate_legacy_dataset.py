#!/usr/bin/env python3
"""Generate data_legacy_clean/ using the original (pre-fix) engine.

Pre-loads gilded_rose_legacy.py into sys.modules as "gilded_rose" so that
generate_dataset.py's ``from gilded_rose import GildedRose, Item`` picks up
the legacy engine. generate_dataset.py itself is unchanged.
"""

import importlib.util
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)

# Load the legacy engine and register it as the "gilded_rose" module.
legacy_path = os.path.join(REPO, "python", "gilded_rose_legacy.py")
spec = importlib.util.spec_from_file_location("gilded_rose", legacy_path)
mod = importlib.util.module_from_spec(spec)
sys.modules["gilded_rose"] = mod
spec.loader.exec_module(mod)

# Set argv so generate_dataset.py writes to data_legacy_clean/.
sys.argv = [
    os.path.join(HERE, "generate_dataset.py"),
    "--out",
    os.path.join(REPO, "data_legacy_clean"),
]

runpy.run_path(sys.argv[0], run_name="__main__")
