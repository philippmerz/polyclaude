#!/usr/bin/env python3
"""Daemon entry for the LOG-ONLY quake latency/book logger (never places orders).
Revived by daemon_keepalive.sh. Real code: research/2026-12-16-quant/quake/quake_watch.py
Stop: scripts/daemonctl.sh stop quake_watch.py"""
import runpy, sys
from pathlib import Path
target = Path(__file__).resolve().parents[1] / "research/2026-12-16-quant/quake/quake_watch.py"
sys.argv[0] = str(target)
runpy.run_path(str(target), run_name="__main__")
