"""
Root conftest.py — ensures the project root is on sys.path so that
`from phase1_data_ingestion.models import Review` works when pytest is
invoked from any working directory.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
