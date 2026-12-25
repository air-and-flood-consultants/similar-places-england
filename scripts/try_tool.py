"""Print a few answers of the command line, ordinary and awkward ones, to read them through.

    python scripts/try_tool.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from similar_places.cli import main  # noqa: E402

TRIES = [
    ["compare", "Birchwood West, Lincoln", "--start", "2021"],
    ["plan", "Birchwood West, Lincoln"],
    ["find", "Birchwood"],
    ["compare", "SE1 6HR", "SE1 6TE", "--start", "2020"],
    *(["compare", x, "--start", "2023"] for x in ("PE13", "PE1 3", "ZZ1 1AA", "CF10 1EP", "W01000001", "E05001234", "E01999999", "Lincoln", "Alexandra Park", "Nowhere Much", "")),
    ["compare", "Birchwood West, Lincoln", "--start", "2010"],
    ["compare", "Birchwood West, Lincoln", "--start", "soon"],
    ["compare", "--start", "2020"],
    ["plan", "--boundary", "nothing.geojson"],
]

if __name__ == "__main__":
    for t in [sys.argv[1:]] if len(sys.argv) > 1 else TRIES:  # any command of the tool can be given instead
        print("\n$ similar-places", " ".join(f'"{x}"' if " " in x else x for x in t), flush=True)
        print("exit", main(t), flush=True)
