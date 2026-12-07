# --------------------------------------------------------------------------------
# The tools clone the host commands run from
# --------------------------------------------------------------------------------
# Only a host checkout has the compose.yml and the bin/ these commands use, so
# this lives in sbx/ and not in the core the image shares.
# --------------------------------------------------------------------------------

from pathlib import Path


REPO_DIR = Path(__file__).resolve().parent.parent
