"""Language-aware evidence verification v2.4 package (Phase 2.6)."""

from .models import VerificationStatus, VerifiedFindingV2_4
from .router import (
    TAXONOMY_GUIDANCE_V2_4,
    LanguageAwareVerifierV2_4,
    normalize_category_v2_4,
)

__all__ = [
    "LanguageAwareVerifierV2_4",
    "TAXONOMY_GUIDANCE_V2_4",
    "VerificationStatus",
    "VerifiedFindingV2_4",
    "normalize_category_v2_4",
]
