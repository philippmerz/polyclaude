#!/usr/bin/env python3
"""Daemon entry for the LOG-ONLY touch-strangle paper trader (never places orders).
Revived by daemon_keepalive.sh. Real code: research/2026-12-16-quant/touch_strangle/paper_strangle.py
Stop: scripts/daemonctl.sh stop paper_strangle.py"""
import runpy, sys
from pathlib import Path
target = Path(__file__).resolve().parents[1] / "research/2026-12-16-quant/touch_strangle/paper_strangle.py"
sys.path.insert(0, str(target.parent))
sys.argv[0] = str(target)
runpy.run_path(str(target), run_name="__main__")
