import pandas as pd
import pytest

from noweda.temporal_utils import infer_frequency


@pytest.mark.parametrize("minutes,expected", [
    (1, "minutely"), (15, "sub-hourly"), (60, "hourly"), (90, "90 minutes"),
    (360, "6 hours"), (720, "12 hours"), (1440, "daily"),
])
def test_time_intervals(minutes, expected):
    times = pd.Series(pd.date_range("2020-01-01", periods=5, freq=pd.Timedelta(minutes=minutes)))
    assert infer_frequency(times.repeat(2)) == expected
