import asyncio
import os
import sys
from pathlib import Path

os.environ.setdefault(
    "JWT_SECRET", "test-secret-key-for-unit-tests-0123456789abcdef"
)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
