"""Language-aware evidence verification v2.5 package (Phase 2.8)."""

from .models import VerificationStatus, VerifiedFindingV2_5
from .router import (
    TAXONOMY_GUIDANCE_V2_5,
    LanguageAwareVerifierV2_5,
    normalize_category_v2_5,
)

__all__ = [
    "LanguageAwareVerifierV2_5",
    "TAXONOMY_GUIDANCE_V2_5",
    "VerificationStatus",
    "VerifiedFindingV2_5",
    "normalize_category_v2_5",
]
