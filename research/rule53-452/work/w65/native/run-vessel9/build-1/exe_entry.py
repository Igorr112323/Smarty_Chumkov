"""PyInstaller entry point. ML dependencies/weights are not bundled."""
from spanver.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
