"""Root CLI wrapper so `python run_scenarios.py ...` works directly from project root."""

from src.run_scenarios import main

if __name__ == "__main__":
    raise SystemExit(main())
