from types import SimpleNamespace

import httpx2  # the HTTP client google-genai raises transport errors from
from google.genai import errors, types

from app.schemas.business_brief import BriefDraft, BriefFinding
from app.schemas.context import KnowledgeContext
from app.schemas.insight_candidates import (
    InsightCandidate,
    InsightCandidateResult,
    InsightCandidateValidationResult,
)
from app.services.business_brief import BusinessBriefService


def _knowledge() -> KnowledgeContext:
    knowledge = KnowledgeContext.model_construct()
    knowledge.insight_candidate_result = InsightCandidateResult(
        validation=InsightCandidateValidationResult(valid=True),
        candidates=[
            InsightCandidate(
                title="Engine size drives price",
                description="Engine has the largest importance for price.",
                source="explainability",
                evidence={"importance": 0.4213, "feature": "engine"},
            ),
            InsightCandidate(
                title="Unusual listings",
                description="45 rows were flagged as anomalies.",
                source="anomaly_detection",
                evidence={"anomaly_count": 45, "anomaly_share": 0.015},
            ),
        ],
    )
    return knowledge


class _FakeClient:
    """Stands in for google.genai.Client: client.models.generate_content(...)."""

    def __init__(self, draft=None, finish_reason=types.FinishReason.STOP, error=None):
        self.calls = []

        def generate_content(**kwargs):
            self.calls.append(kwargs)
            if error:
                raise error
            return SimpleNamespace(
                text=draft.model_dump_json() if draft else None,
                candidates=[SimpleNamespace(finish_reason=finish_reason)],
            )

        self.models = SimpleNamespace(generate_content=generate_content)


def _draft(**overrides) -> BriefDraft:
    values = {
        "executive_summary": ["Engine size is the main price driver; 1.5% of listings look unusual."],
        "key_findings": [
            BriefFinding(headline="Engine matters most", explanation="Its importance is 0.42.", evidence_ids=[1]),
        ],
        "recommended_actions": ["Review the 45 flagged listings."],
        "caveats": [],
    }
    values.update(overrides)
    return BriefDraft(**values)


def test_valid_draft_becomes_brief_and_sends_goal():
    client = _FakeClient(_draft())

    result = BusinessBriefService(client).run(_knowledge(), objective="  What drives price?  ")

    assert result.available is True
    assert result.dropped_statements == 0
    assert result.key_findings[0].headline == "Engine matters most"
    assert [item.id for item in result.evidence] == [1, 2]
    assert result.objective == "What drives price?"
    assert '"goal": "What drives price?"' in client.calls[0]["contents"]


def test_finding_with_unknown_evidence_id_is_dropped():
    draft = _draft(key_findings=[BriefFinding(headline="Made up", explanation="No source.", evidence_ids=[9])])

    result = BusinessBriefService(_FakeClient(draft)).run(_knowledge())

    assert result.available is True
    assert result.key_findings == []
    assert result.dropped_statements == 1


def test_statements_with_unsupported_numbers_are_dropped():
    draft = _draft(
        executive_summary=["Prices rose 37% last year."],
        key_findings=[
            # 45 belongs to finding 2, not the cited finding 1.
            BriefFinding(headline="Engine matters", explanation="45 cars depend on it.", evidence_ids=[1]),
            BriefFinding(headline="Outliers", explanation="45 rows, or 1.5% of the data, are unusual.", evidence_ids=[2]),
        ],
    )

    result = BusinessBriefService(_FakeClient(draft)).run(_knowledge())

    assert result.executive_summary == []
    assert [finding.headline for finding in result.key_findings] == ["Outliers"]
    assert result.dropped_statements == 2
    assert result.validation.warnings


def test_no_api_key_skips_call_without_warning():
    result = BusinessBriefService().run(_knowledge())

    assert result.available is False
    assert "GEMINI_API_KEY" in result.reason
    assert result.validation.warnings == []


def test_api_error_returns_unavailable_with_warning():
    result = BusinessBriefService(_FakeClient(error=httpx2.ConnectError("refused"))).run(_knowledge())

    assert result.available is False
    assert result.reason == "Could not reach the Gemini API."
    assert result.validation.warnings


def test_free_tier_quota_returns_unavailable():
    error = errors.ClientError(429, {"error": {"code": 429, "message": "quota", "status": "RESOURCE_EXHAUSTED"}})

    result = BusinessBriefService(_FakeClient(error=error)).run(_knowledge())

    assert result.available is False
    assert "quota" in result.reason


def test_safety_block_returns_unavailable():
    result = BusinessBriefService(_FakeClient(_draft(), finish_reason=types.FinishReason.SAFETY)).run(_knowledge())

    assert result.available is False
    assert "declined" in result.reason
