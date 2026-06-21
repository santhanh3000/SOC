"""Single source of truth for the product's user-facing name.

The internal module/package names stay as-is (``aisoc``/``core``/``api``/``portal``) — renaming
those is cosmetic and risky. Change `PRODUCT_NAME` here to rename every user-visible surface.
"""

from __future__ import annotations

from pathlib import Path

PRODUCT_NAME = "OwlSOC"
SERVICE_NAME = "OwlSOC"
SERVICE_VERSION = "0.1.0"

# Used in rendered report headings (Markdown / HTML / PDF).
REPORT_HEADING = f"{PRODUCT_NAME} — Security Incident Report"

# Brand artwork for backend-rendered documents, defined ONCE here (single source of truth).
# Reports render on a LIGHT background, so they use the dark-text "on-light" lockup; emails use a
# PNG (mail clients don't render SVG). Paths resolve relative to this package so they work from any
# working directory. Consumers degrade gracefully to the typographic heading if a file is missing.
BRAND_ASSETS_DIR = Path(__file__).resolve().parent / "report" / "assets"
REPORT_LOGO_SVG = BRAND_ASSETS_DIR / "owlsoc-horizontal-on-light.svg"  # inlined into report HTML
REPORT_LOGO_PNG = BRAND_ASSETS_DIR / "owlsoc-horizontal-on-light.png"  # embedded into report PDF
EMAIL_LOGO_PNG = BRAND_ASSETS_DIR / "owlsoc-horizontal-on-dark.png"  # email headers (dark ground)
