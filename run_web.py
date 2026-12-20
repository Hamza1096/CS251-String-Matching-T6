"""Root wrapper so `python run_web.py` starts the web GUI from the project root."""

from src.web_app import main

if __name__ == "__main__":
    raise SystemExit(main())
