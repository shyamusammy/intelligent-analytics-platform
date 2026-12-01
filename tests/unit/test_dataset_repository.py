import pandas as pd

from app.repositories.dataset_repository import DatasetRepository


def test_cleaned_dataset_round_trips_floats_exactly(tmp_path, monkeypatch):
    repository = DatasetRepository()
    monkeypatch.setattr(repository, "get_dataset_path", lambda *_: tmp_path)
    # A value capped at an IQR bound; the default CSV parser reads it back as 240.25.
    original = pd.DataFrame({"power": [240.24999999999997, 82.0]})

    repository.save_cleaned_dataframe("ws", "ds", original)
    loaded = repository.load_cleaned_dataframe("ws", "ds")

    assert loaded["power"].tolist() == original["power"].tolist()
