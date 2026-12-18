#!/usr/bin/env python3
"""Manual update entry point: fetch real data + predict + self-learn.
The real pipeline lives in engine.py so GitHub Actions runs one file."""
import os, subprocess, sys
BASE = os.path.dirname(os.path.abspath(__file__))
if __name__ == "__main__":
    raise SystemExit(subprocess.call(
        [sys.executable, os.path.join(BASE, "engine.py"), "--fetch", "--learn"]))
