#!/usr/bin/env python3
"""
Quick local development launcher.
Run:  python run.py
"""

import uvicorn
import os
import sys

# Force UTF-8 mode on Windows for emojis and unicode output in console
os.environ["PYTHONUTF8"] = "1"

if __name__ == "__main__":
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    os.makedirs("uploads", exist_ok=True)
    os.makedirs("outputs", exist_ok=True)
    os.makedirs("temp", exist_ok=True)
    os.makedirs("logs", exist_ok=True)

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,           # auto-reload on code changes
        reload_dirs=["app"],
        log_level="info",
    )
