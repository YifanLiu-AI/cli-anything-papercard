"""Run the local review command directly from a checkout, without installing it."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agent-harness"))
from cli_anything.papercard.core.review import main

if __name__ == "__main__":
    sys.exit(main())
