import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import noweda  # noqa: F401


@pytest.fixture(autouse=True)
def close_figures(monkeypatch):
    monkeypatch.setattr(plt, "show", lambda: None)
    yield
    plt.close("all")


@pytest.mark.parametrize("dtype", ["int64[pyarrow]", "Sparse[int]"])
def test_extension_reductions(dtype):
    if "arrow" in dtype and not hasattr(pd, "ArrowDtype"):
        pytest.skip("ArrowDtype requires pandas 1.5+")
    df = pd.DataFrame({"x": pd.Series([0, 0, 1, 2, 3] * 10, dtype=dtype), "other": range(50)})
    stats = df.report_eda()["results"]["stats"]
    assert stats["x"]["median"] == 1 and stats["other"]["median"] == 24.5
    df.stats_eda()
    df.ml_eda(plan=True)
    df.viz_eda()
    assert df.x.dtype != np.dtype("int64")
