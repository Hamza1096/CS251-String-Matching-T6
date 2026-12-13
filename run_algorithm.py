"""Root CLI wrapper so `python run_algorithm.py ...` works directly from project root."""

from src.run_algorithm import main

if __name__ == "__main__":
    raise SystemExit(main())
