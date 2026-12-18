"""In-tree testing namespace. Standalone builds copy the regular package initializer."""
from pathlib import Path
from spanver import __version__

__path__.append(str(Path(__file__).resolve().parents[2] / "spanver"))
