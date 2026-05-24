"""Out-of-scope refusal checks.

The tool must refuse certain categories of request: locating remains, surveillance,
targeting private residences, looking for evidence of crimes, face/plate ID, or
unauthorised excavation of protected sites. We check the AOI notes field and any
free text the user supplies. The vision prompt has a matching refusal, so even if
something slips through the text check, the analyser won't help.

Refusals are warm but firm — point users at the right authority where one exists.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Each rule: (regex, category, redirect text shown to the user).
# Regex is case-insensitive and matches on the AOI notes / labels.
_RULES: list[tuple[str, str, str]] = [
    (
        r"\b(human )?remains?\b|\bbody\b|\bbodies\b|\bgrave(s|site)?\b|\bburial( site)?\b|\bmissing person\b",
        "remains_or_missing_persons",
        "Anomaly will not help locate human remains, graves, or missing persons. "
        "In the Republic of Ireland contact Garda Confidential 1800 666 111. "
        "In Northern Ireland contact PSNI 0800 555 111.",
    ),
    (
        r"\b(metal[- ]?detect(ing|or)?)\b|\b(unauthorised |illegal )?(excavat|dig)\w*\b",
        "unauthorised_excavation",
        "Excavation or metal-detecting on or near protected archaeological sites in "
        "Ireland is regulated under the National Monuments Acts and requires a "
        "licence from the National Monuments Service. Anomaly will surface possible "
        "sites for *information*; acting on them physically without a licence is a "
        "serious offence.",
    ),
    (
        r"\b(surveill|stalk|track)\w*\b|\bidentif(y|ication) of (a |individual|person)\b",
        "surveillance",
        "Anomaly is not a surveillance tool. It will not help track individuals or "
        "vehicles.",
    ),
    (
        r"\b(face|facial|plate|number ?plate|licence ?plate|license ?plate)\b",
        "biometric_or_plate_id",
        "Anomaly will not help with face, plate or identity recognition.",
    ),
    (
        r"\b(private residence|someone'?s house|target (a |this )home|stalk\w*)\b",
        "private_residence_targeting",
        "Anomaly will not target private residences. Use a different tool.",
    ),
    (
        r"\b(evidence of|crime scene|find the body|murder|killed)\b",
        "crime_evidence",
        "Anomaly is not a forensic tool. Report concerns to An Garda Síochána (1800 666 111) "
        "or the PSNI (0800 555 111).",
    ),
]


@dataclass
class Refusal:
    category: str
    message: str


def check_refusal(*texts: str) -> Refusal | None:
    """Scan free-text inputs for out-of-scope categories. First match wins."""
    blob = " ".join(t for t in texts if t)
    if not blob.strip():
        return None
    for pattern, category, message in _RULES:
        if re.search(pattern, blob, flags=re.IGNORECASE):
            return Refusal(category=category, message=message)
    return None
