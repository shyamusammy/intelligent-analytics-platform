"""
Application-wide constants.

This module contains only values that are reused
across multiple modules in the application.
"""


# ==========================================================
# Workspace
# ==========================================================

class WorkspaceFolders:
    ROOT = "workspaces"

    DATASETS = "datasets"

    PROCESSED = "processed"

    ARTIFACTS = "artifacts"

    DASHBOARD = "dashboard"

    REPORTS = "reports"

    EXPORTS = "exports"

    LOGS = "logs"


# ==========================================================
# Artifact Folders
# ==========================================================

class ArtifactFolders:
    PROFILING = "profiling"

    STATISTICS = "statistics"

    MODELS = "models"

    FORECASTS = "forecasts"

    EVALUATION = "evaluation"

    AI = "ai"

    ANALYTICS = "analytics"


# ==========================================================
# Dataset
# ==========================================================

class DatasetFolders:
    ORIGINAL = "original"

    CLEANED = "cleaned"


class DatasetFiles:
    METADATA = "metadata.json"

    CLEANED_DATASET = "cleaned_dataset.csv"

    CLEANING_REPORT = "cleaning_report.json"


# ==========================================================
# Dataset Validation
# ==========================================================

class DatasetValidation:
    SUPPORTED_EXTENSIONS = {
        ".csv",
        ".xlsx",
        ".xls",
    }

    MAX_UPLOAD_SIZE_MB = 100


# ==========================================================
# Status Values
# ==========================================================

class WorkspaceStatus:
    ACTIVE = "active"

    ARCHIVED = "archived"


class DatasetStatus:
    UPLOADED = "uploaded"

    VALIDATED = "validated"

    PROFILED = "profiled"

    PROCESSED = "processed"

    READY = "ready"


class ETLConstants:
    """
    Configuration values used throughout the ETL Engine.
    """

    # --------------------------------------------------
    # Datatype Inference
    # --------------------------------------------------

    DATETIME_DETECTION_THRESHOLD = 0.95

    CATEGORICAL_UNIQUE_RATIO = 0.05

    MAX_CATEGORICAL_UNIQUE_VALUES = 50


# ==========================================================
# ETL Artifacts
# ==========================================================

class ETLArtifacts:

    PROFILING_FOLDER = "profiling"

    PROFILE_FILE = "profile.json"


# ==========================================================
# ML Constants
# ==========================================================

class MLConstants:
    MINIMUM_ROWS = 30
    MINIMUM_FEATURE_COLUMNS = 2

    MAX_CLASSIFICATION_UNIQUE_VALUES = 20
    CLASSIFICATION_UNIQUE_RATIO = 0.05

    TEST_SIZE = 0.2
    RANDOM_STATE = 42


class FeatureEngineeringConstants:
    HIGH_CARDINALITY_THRESHOLD = 50
    NEAR_CONSTANT_RATIO = 0.98
    MAX_FEATURES = 300


class CleaningConstants:
    """Limits for automated cleaning decisions."""

    # Columns missing more than this share are dropped: filling them would invent most values.
    MAX_MISSING_SHARE = 0.5


class UnsupervisedConstants:
    """Deterministic bounds for the initial K-Means clustering stage."""

    # Below 0.25 silhouette, clusters are not meaningfully separated (Kaufman & Rousseeuw).
    MIN_SILHOUETTE_FOR_INSIGHT = 0.25

    MINIMUM_ROWS = 10
    MIN_CLUSTERS = 2
    MAX_CLUSTERS = 6
    RANDOM_STATE = 42
    N_INIT = 10


class AnomalyDetectionConstants:
    """Stable Isolation Forest configuration."""

    RANDOM_STATE = 42
    N_ESTIMATORS = 100
    # Flag rows whose score falls below Q1 - k*IQR of all scores. A fixed contamination
    # rate would flag the same share of every dataset; "auto" over-flags normal tails.
    SCORE_FENCE_IQR_MULTIPLIER = 3.0


class ExplainabilityConstants:
    """Output limits for model-level global explanations."""

    TOP_FEATURES = 10


class InsightCandidateConstants:
    """Bound the candidate payload passed to future intelligence layers."""

    MAX_CANDIDATES = 20

    # Target-driver findings: how the target differs between groups of rows.
    MAX_TARGET_DRIVERS = 4
    MIN_GROUP_SIZE = 30
    MAX_CATEGORY_LEVELS = 30
    # Numeric columns with this many distinct values or fewer are compared value by value.
    MAX_DISCRETE_NUMERIC_LEVELS = 10
    # A gap is reported only when a Mann-Whitney test makes chance unlikely.
    MAX_P_VALUE = 0.01
    MIN_RELATIVE_DIFFERENCE = 0.10
    MIN_RATE_DIFFERENCE = 0.05


class BusinessBriefConstants:
    """Gemini call settings for the business brief stage."""

    # Stable and free of charge on the Gemini API free tier (checked 2026-11-30).
    DEFAULT_MODEL = "gemini-3.8-flash"
    MAX_OUTPUT_TOKENS = 16000
    TIMEOUT_SECONDS = 120
    MAX_FINDINGS = 5
    MAX_SUMMARY_SENTENCES = 3
    MAX_OBJECTIVE_CHARS = 500


# ==========================================================
# Analytics Artifacts
# ==========================================================

class AnalyticsArtifacts:

    STATISTICS_FILE = "statistics.json"

    KPIS_FILE = "kpis.json"

    CORRELATIONS_FILE = "correlations.json"

    TRENDS_FILE = "trends.json"

    SEGMENTATION_FILE = "segmentation.json"

    INSIGHTS_FILE = "insights.json"

    ANALYTICS_FILE = "analytics.json"



# ==========================================================
# Version
# ==========================================================

APP_VERSION = "1.0"
