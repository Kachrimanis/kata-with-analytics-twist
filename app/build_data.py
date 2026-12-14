"""Build the data folders when they are missing (first run on the cloud)."""

import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(REPO, "tools")


def build_all():
    py = sys.executable

    # 1. data_corrected/ - current engine
    if not os.path.isdir(os.path.join(REPO, "data_corrected")):
        subprocess.run(
            [py, os.path.join(TOOLS, "generate_dataset.py"),
             "--out", os.path.join(REPO, "data_corrected")],
            cwd=REPO, check=True,
        )

    # 2. data_cleaned/ - clean the raw data/ folder
    if not os.path.isdir(os.path.join(REPO, "data_cleaned")):
        subprocess.run(
            [py, os.path.join(TOOLS, "clean_data.py")],
            cwd=REPO, check=True,
        )

    # 3. data_legacy_clean/ - original (buggy) engine
    if not os.path.isdir(os.path.join(REPO, "data_legacy_clean")):
        subprocess.run(
            [py, os.path.join(TOOLS, "generate_legacy_dataset.py")],
            cwd=REPO, check=True,
        )
