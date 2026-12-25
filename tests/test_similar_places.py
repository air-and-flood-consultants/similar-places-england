import json
from pathlib import Path

import numpy as np
import pytest

from similar_places import model, tables, tool

HERE = Path(__file__).parent
KNOWN = json.loads((HERE / "known.json").read_text())


@pytest.mark.parametrize("case", KNOWN, ids=lambda c: f"{c['start']}-{c['small_areas'][0]}")
def test_the_tool_gives_the_gaps_of_the_test(case):
    area = tool.Area(tool._pick(case["small_areas"]))
    line, _, x = tool.comparison(area, case["start"])
    gap = tool._years(area.rate[-len(line):] - line, case["start"])
    assert np.allclose(gap, case["gaps"], atol=0.002)
    assert x.min() >= 0 and abs(x.sum() - 1) < 1e-9
