"""Language-aware evidence verification v2.2 package (Phase 2.4)."""

from .models import VerificationStatus, VerifiedFindingV2_2
from .router import (
    TAXONOMY_GUIDANCE_V2_2,
    LanguageAwareVerifierV2_2,
    normalize_category_v2_2,
)

__all__ = [
    "LanguageAwareVerifierV2_2",
    "TAXONOMY_GUIDANCE_V2_2",
    "VerificationStatus",
    "VerifiedFindingV2_2",
    "normalize_category_v2_2",
]
