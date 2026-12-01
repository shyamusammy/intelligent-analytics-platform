import pandas as pd

from app.services.cleaning import CleaningEngine


def test_mostly_missing_columns_are_dropped_but_target_is_kept():
    dataframe = pd.DataFrame(
        {
            "sparse": [None, None, None, 1.0],
            "half": [None, None, 1.0, 2.0],
            "target": [None, None, None, 5.0],
        }
    )

    cleaned, actions = CleaningEngine._drop_mostly_missing_columns(dataframe, "target")

    assert list(cleaned.columns) == ["half", "target"]
    assert [(a.column_name, a.strategy, a.values_replaced) for a in actions] == [
        ("sparse", "dropped_mostly_missing_column", 3)
    ]
