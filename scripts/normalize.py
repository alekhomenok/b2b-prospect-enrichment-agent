"""Normalization helpers for company names and contact fields.

Used by validate_input.py, dedup.py, merge_output.py.
"""
from __future__ import annotations

import re
import unicodedata

# Common legal/entity suffixes across markets. Order matters - longer ones first.
# Extend this list for whatever region your prospect lists come from.
LEGAL_SUFFIXES = [
    "incorporated",
    "inc",
    "corporation",
    "corp",
    "company",
    "co",
    "limited liability company",
    "llc",
    "l.l.c.",
    "limited",
    "ltd",
    "l.t.d.",
    "plc",
    "gmbh",
    "ag",
    "s.a.",
    "sa",
    "s.r.l.",
    "srl",
    "b.v.",
    "bv",
    "n.v.",
    "nv",
    "oy",
    "ab",
    "pty",
    "pty ltd",
    "holdings",
    "group",
]

PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)
MULTI_SPACE_RE = re.compile(r"\s+")


def strip_accents(text: str) -> str:
    """Remove accents: á→a, é→e, ñ→n, ü→u, etc."""
    if not text:
        return text
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def normalize_company_name(name: str) -> str:
    """Aggressive normalization for deduplication.

    Lowercase, strip accents, strip legal suffixes, strip punctuation,
    collapse whitespace. Result is a dedup key, not a display name.
    """
    if not name or not isinstance(name, str):
        return ""
    s = name.strip().lower()
    s = strip_accents(s)
    # Replace punctuation with space so "acme,inc." → "acme inc"
    s = PUNCT_RE.sub(" ", s)
    s = MULTI_SPACE_RE.sub(" ", s).strip()
    # Strip legal suffixes. Do it iteratively in case of stacked suffixes.
    changed = True
    while changed:
        changed = False
        for suffix in LEGAL_SUFFIXES:
            suffix_norm = PUNCT_RE.sub(" ", suffix)
            suffix_norm = MULTI_SPACE_RE.sub(" ", suffix_norm).strip()
            if s.endswith(" " + suffix_norm):
                s = s[: -len(suffix_norm)].strip()
                changed = True
                break
            if s == suffix_norm:
                s = ""
                changed = True
                break
    s = MULTI_SPACE_RE.sub(" ", s).strip()
    return s


def normalize_city(city: str) -> str:
    """Normalize city for matching. Keeps readable form, just lowercase + no accents."""
    if not city or not isinstance(city, str):
        return ""
    s = city.strip().lower()
    s = strip_accents(s)
    s = PUNCT_RE.sub(" ", s)
    s = MULTI_SPACE_RE.sub(" ", s).strip()
    # Canonical forms for common variants. Extend per your target market.
    aliases = {
        "nyc": "new york",
        "new york city": "new york",
        "sf": "san francisco",
        "san fran": "san francisco",
        "la": "los angeles",
        "greater london": "london",
    }
    return aliases.get(s, s)


def normalize_linkedin_url(url: str) -> str:
    """Canonicalize LinkedIn URL for dedup.

    Prefer public /in/handle form. Sales Nav URLs preserved with salesnav: prefix.
    """
    if not url or not isinstance(url, str):
        return ""
    s = url.strip().lower()
    # Strip query params and trailing slash
    s = s.split("?")[0].split("#")[0].rstrip("/")
    # Normalize http to https
    s = s.replace("http://", "https://")
    # Remove www.
    s = s.replace("https://www.", "https://")
    return s


def dedup_key(company_name: str, city: str) -> str:
    """Primary dedup key for companies."""
    return f"{normalize_company_name(company_name)}|{normalize_city(city)}"


if __name__ == "__main__":
    # Quick sanity check
    tests = [
        ("Acme Analytics, Inc.", "New York City"),
        ("ACME ANALYTICS INC", "NYC"),
        ("Northwind Software Ltd.", "London"),
        ("Northwind Software Limited", "Greater London"),
    ]
    for name, city in tests:
        print(f"{name!r:40s} {city!r:20s} -> {dedup_key(name, city)}")
