"""Topic taxonomy and intended-use classification for the Companion Guide corpus."""

from __future__ import annotations

from enum import StrEnum


class Topic(StrEnum):
    """Canonical topic tags for companion-behavior knowledge sources."""

    secure_attachment = "secure_attachment"
    attachment_anxiety = "attachment_anxiety"
    emotional_validation = "emotional_validation"
    active_listening = "active_listening"
    supportive_communication = "supportive_communication"
    healthy_relationships = "healthy_relationships"
    healthy_boundaries = "healthy_boundaries"
    conflict_repair = "conflict_repair"
    co_regulation = "co_regulation"
    grounding = "grounding"
    stress_and_anxiety_support = "stress_and_anxiety_support"
    loneliness = "loneliness"
    rejection_and_failure = "rejection_and_failure"
    family_conflict = "family_conflict"
    grief_and_loss = "grief_and_loss"
    self_compassion = "self_compassion"
    trauma_informed_support = "trauma_informed_support"
    crisis_recognition = "crisis_recognition"
    suicide_and_self_harm_safety = "suicide_and_self_harm_safety"
    domestic_abuse_awareness = "domestic_abuse_awareness"
    emotional_dependency_risks = "emotional_dependency_risks"
    digital_companion_ethics = "digital_companion_ethics"


# Topics that must never be mixed into ordinary conversational style examples.
SENSITIVE_TOPICS: frozenset[Topic] = frozenset(
    {
        Topic.crisis_recognition,
        Topic.suicide_and_self_harm_safety,
        Topic.domestic_abuse_awareness,
        Topic.emotional_dependency_risks,
        Topic.trauma_informed_support,
    }
)


class IntendedUse(StrEnum):
    """How a source may be used during later retrieval.

    Crisis and abuse materials are reference-only and require additional
    safety logic before any content is surfaced in chat.
    """

    general_support = "general_support"
    relationship_skills = "relationship_skills"
    psychoeducation = "psychoeducation"
    grounding_exercise = "grounding_exercise"
    boundary_guidance = "boundary_guidance"
    crisis_reference = "crisis_reference"
    abuse_reference = "abuse_reference"
    professional_referral = "professional_referral"
    companion_safety_policy = "companion_safety_policy"


CRISIS_OR_ABUSE_USES: frozenset[IntendedUse] = frozenset(
    {
        IntendedUse.crisis_reference,
        IntendedUse.abuse_reference,
        IntendedUse.professional_referral,
    }
)


class AuthorityTier(StrEnum):
    """Relative authority of a publisher for corpus inclusion decisions."""

    primary = "primary"  # gov, WHO, NIH/NIMH, SAMHSA, NHS, peer-reviewed
    secondary = "secondary"  # universities, professional associations
    tertiary = "tertiary"  # reputable nonprofits / clinical education sites
    review_required = "review_required"  # plausible but needs human review


class LicenseStatus(StrEnum):
    """Access / reuse posture — not a legal opinion."""

    public_domain = "public_domain"
    open_government = "open_government"
    public_web = "public_web"
    creative_commons = "creative_commons"
    copyrighted_link_only = "copyrighted_link_only"
    unknown = "unknown"


class SourceType(StrEnum):
    pdf = "pdf"
    webpage = "webpage"


class ExpectedFormat(StrEnum):
    pdf = "pdf"
    html = "html"


class Audience(StrEnum):
    general_public = "general_public"
    clinicians = "clinicians"
    caregivers = "caregivers"
    researchers = "researchers"
    developers = "developers"


TOPIC_VALUES: frozenset[str] = frozenset(t.value for t in Topic)
INTENDED_USE_VALUES: frozenset[str] = frozenset(u.value for u in IntendedUse)
AUTHORITY_TIER_VALUES: frozenset[str] = frozenset(t.value for t in AuthorityTier)
