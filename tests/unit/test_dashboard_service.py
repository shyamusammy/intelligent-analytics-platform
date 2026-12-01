import pandas as pd

from app.services.dashboard import DashboardService


def test_histogram_labels_are_readable_and_start_at_the_minimum():
    dataframe = pd.DataFrame({"km": [323.0, 50_000.0, 90_000.0, 127_400.0]})

    chart = DashboardService(repository=object())._build_numeric_distribution(dataframe, "km")

    labels = chart.data["x"]
    assert labels[0] == "323–13,031"
    assert labels[-1].endswith("127,400")
    assert not any("e+" in label for label in labels)
    assert sum(chart.data["y"]) == 4


def test_small_ranges_keep_decimals():
    dataframe = pd.DataFrame({"age": [0.0, 7.0, 14.0]})

    chart = DashboardService(repository=object())._build_numeric_distribution(dataframe, "age")

    assert chart.data["x"][0] == "0.0–1.4"
