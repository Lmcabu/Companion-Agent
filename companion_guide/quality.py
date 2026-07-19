"""Documented quality criteria for Companion Guide source inclusion."""

from __future__ import annotations

PREFERRED_PUBLISHER_HINTS: tuple[str, ...] = (
    "who.int",
    "nih.gov",
    "nimh.nih.gov",
    "cdc.gov",
    "samhsa.gov",
    "nhs.uk",
    "apa.org",
    "gov.uk",
    "edu",
    "iasp.info",
    "thehotline.org",
    "loveisrespect.org",
)

REJECT_REASON_KEYWORDS: tuple[str, ...] = (
    "sign in",
    "log in",
    "login required",
    "access denied",
    "paywall",
    "subscribe to continue",
    "captcha",
    "enable javascript",
    "checking your browser",
)

QUALITY_RULES_SUMMARY = """
Prefer:
  - government health agencies (CDC, NIH/NIMH, SAMHSA, NHS, WHO)
  - universities and academic repositories
  - peer-reviewed or academically hosted papers
  - recognized mental-health / medical organizations
  - professional associations (e.g. APA topic overviews)
  - reputable nonprofits and official clinical guidance

Avoid / reject:
  - SEO content farms and unattributed listicles
  - anonymous relationship advice
  - scraped copies of copyrighted books
  - pirated PDFs
  - low-quality AI-generated articles
  - unsupported clinical claims
  - content encouraging manipulation, coercion, emotional dependency,
    social isolation, or replacing professional care

Legal / access constraints:
  - Do not bypass paywalls, authentication, robots restrictions,
    access controls, or copyright protections.
  - Do not download commercial books or proprietary course materials
    unless explicitly and legally provided by the repository owner.
  - Corpus contains only public or explicitly authorized documents —
    never private user conversations, therapy notes, or personal uploads.
""".strip()


def looks_like_access_wall(text: str) -> bool:
    """Return True if extracted text resembles a login/paywall page."""
    lowered = text.lower()
    if len(lowered) < 80:
        # Very short pages are often soft walls or empty shells.
        return any(k in lowered for k in REJECT_REASON_KEYWORDS) or len(lowered) < 40
    hits = sum(1 for k in REJECT_REASON_KEYWORDS if k in lowered)
    return hits >= 2
