import numpy as np
import pandas as pd
import pytest

from analytics import demo
from forecast import run
from m5 import LEVELS, score


def test_intervals_held_out_values_do_not_change_calibration_width():
    frame = demo()
    original = run(frame, 14)
    modified = frame.copy()
    modified.loc[modified.date.isin(sorted(modified.date.unique())[-14:]), "quantity"] *= 10
    changed = run(modified, 14)
    assert original["model"] == changed["model"]
    assert original["intervals"]["calibration_blocks"] == 10
    assert original["intervals"]["mean_interval_width"] == changed["intervals"]["mean_interval_width"]
    assert changed["intervals"]["held_out_coverage"] == 0
    assert all(0 <= point["lower"] <= point["upper"] for point in original["intervals"]["points"])


def test_m5_wrmsse_handles_leading_zeroes_and_real_weights():
    items = pd.DataFrame({"item_id": ["A", "B"], "dept_id": ["D", "D"], "cat_id": ["C", "C"],
                          "store_id": ["X", "Y"], "state_id": ["S", "S"]})
    history = np.array([[0, 0, 1, 2, 3], [0, 0, 2, 4, 6]])
    actual = np.array([[4, 5], [8, 10]])
    turnover = np.array([1, 2])
    result = score(items, history, actual, actual - np.array([[1], [2]]), turnover)
    assert len(result["levels"]) == len(LEVELS)
    assert result["wrmsse"] == pytest.approx(1)


def test_xgboost_artifact_integrity():
    from model_artifacts import artifact_path, save_model, verify_model

    key = "c" * 32
    result = run(demo(), 7, True, lambda body: save_model(key, body))
    explanation = result["xgboost_explanation"]
    assert len(explanation["features"]) == 5
    metadata = explanation["artifact"]
    assert verify_model(key, metadata)["features"] == 5
    path = artifact_path(key)
    path.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="size"):
        verify_model(key, metadata)
