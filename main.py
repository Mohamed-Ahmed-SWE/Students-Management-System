"""Run this file to use the program from the terminal."""
import os
import sys

from app.menu import Menu
from app.services import School

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

if __name__ == "__main__":
    for stream in (sys.stdin, sys.stdout):
        stream.reconfigure(encoding="utf-8", errors="replace") if not stream.isatty() else None
    try:
        Menu(School(DATA)).run()
    except (EOFError, KeyboardInterrupt):
        print()
