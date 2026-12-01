import numpy as np
import pandas as pd

from app.schemas.context import KnowledgeContext
from app.services.business_brief.service import _collect_numbers, _supported
from app.services.insight_candidates import InsightCandidateEngine
from app.services.insight_candidates.target_drivers import target_driver_candidates


def _cars(rows: int = 400, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    transmission = rng.choice(["automatic", "manual"], size=rows)
    age = rng.integers(1, 15, size=rows).astype(float) + rng.random(rows)
    price = np.where(transmission == "automatic", 900_000, 500_000) - age * 20_000 + rng.normal(0, 30_000, rows)
    return pd.DataFrame(
        {
            "transmission": transmission,
            "age": age,
            "colour": rng.choice(["red", "blue", "white"], size=rows),  # unrelated to price
            "listing_id": [f"L{i}" for i in range(rows)],  # identifier, one value per row
            "price": price,
        }
    )


def test_finds_category_and_numeric_drivers_and_ignores_noise():
    candidates = target_driver_candidates(_cars(), "price", "regression")
    by_column = {candidate.evidence["column"]: candidate for candidate in candidates}

    assert set(by_column) == {"transmission", "age"}
    transmission = by_column["transmission"]
    assert transmission.source == "target_drivers"
    assert transmission.evidence["high_group"] == "automatic"
    assert transmission.evidence["low_group"] == "manual"
    assert transmission.title == "Price is highest when transmission is automatic"
    assert "when transmission is automatic" in transmission.description
    assert by_column["age"].title == "Higher age goes with lower price"


def test_every_number_in_a_finding_is_backed_by_its_evidence():
    for candidate in target_driver_candidates(_cars(), "price", "regression"):
        allowed = _collect_numbers(candidate.evidence)
        assert _supported(candidate.description, allowed), candidate.description


def test_small_groups_are_not_reported():
    data = _cars()
    data.loc[:9, "transmission"] = "electric"  # 10 rows, below the minimum group size
    data.loc[:9, "price"] = 5_000_000

    transmission = next(
        candidate
        for candidate in target_driver_candidates(data, "price", "regression")
        if candidate.evidence["column"] == "transmission"
    )

    assert transmission.evidence["high_group"] == "automatic"


def test_classification_compares_rates_of_the_rarer_class():
    rng = np.random.default_rng(1)
    contract = rng.choice(["monthly", "yearly"], size=600)
    churned = np.where(contract == "monthly", rng.random(600) < 0.35, rng.random(600) < 0.05)
    data = pd.DataFrame({"contract": contract, "churn": np.where(churned, "yes", "no")})

    [candidate] = target_driver_candidates(data, "churn", "classification")

    assert candidate.evidence["focus_class"] == "yes"
    assert candidate.evidence["high_group"] == "monthly"
    assert "share of churn = yes" in candidate.description


def test_engine_puts_target_drivers_first():
    result = InsightCandidateEngine().run(KnowledgeContext(), _cars(), "price")

    assert result.candidates
    assert all(candidate.source == "target_drivers" for candidate in result.candidates)
