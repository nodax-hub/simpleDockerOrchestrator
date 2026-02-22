# main.py
import sys

argv_ = sys.argv[1:]

if not argv_:
    exit(0)

print("Аргументы при запуске:", argv_)

print("Это stderr", file=sys.stderr)
