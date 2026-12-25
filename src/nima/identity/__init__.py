"""Reported identifier assessment before reviewed identity resolution."""

from typing import Literal

from nima.publication import PublicationError

POLICY_VERSION = "kimdis-identifier-assessment-v1"
# v1: profile imports. v2: adds searched AFMs. v3 (current): several registry numbers under one AFM
# are a conflict only when they are not branches of one head office (decision L5c-1).
REGISTRY_POLICY_VERSION = "registry-comparison-v3"
MAX_COMPARISON_MENTIONS = 10000
MAX_REGISTRY_OBSERVATIONS = 100


class ComparisonError(Exception):
    """Fixed comparison failure; never include source assertions or selectors."""

    def __init__(
        self,
        reason: Literal[
            "registry_observation",
            "comparison_limit",
            "registry_shape",
            "registry_import_unavailable",
            "registry_version",
            "registry_incomplete",
        ],
    ) -> None:
        self.reason = reason
        super().__init__(reason)


class AssessmentError(PublicationError):
    """Cohort refusals; a caller that handles ``PublicationError`` also handles these."""

    def __init__(
        self,
        reason: Literal[
            "run_unavailable",
            "cohort_version",
            "projection_incomplete",
            "projection_version",
            "assessment_limit",
        ],
    ) -> None:
        self.reason = reason
        Exception.__init__(self, reason)
