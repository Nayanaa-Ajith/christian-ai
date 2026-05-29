"""
Bible module — fetches real verses from bible-api.com
This is the core hallucination-prevention layer:
Any verse the AI cites is cross-checked against actual scripture text.
"""

import requests
import re
from dataclasses import dataclass
from typing import Optional

BIBLE_API_BASE = "https://bible-api.com"

TRANSLATION_MAP = {
    "KJV": "kjv",
    "WEB": "web",
    "ASV": "asv",
}

BOOK_ALIASES = {
    "gen": "genesis", "exo": "exodus", "lev": "leviticus", "num": "numbers",
    "deu": "deuteronomy", "jos": "joshua", "jdg": "judges", "rut": "ruth",
    "1sa": "1 samuel", "2sa": "2 samuel", "1ki": "1 kings", "2ki": "2 kings",
    "1ch": "1 chronicles", "2ch": "2 chronicles", "ezr": "ezra", "neh": "nehemiah",
    "est": "esther", "job": "job", "psa": "psalms", "pro": "proverbs",
    "ecc": "ecclesiastes", "sng": "song of solomon", "isa": "isaiah",
    "jer": "jeremiah", "lam": "lamentations", "eze": "ezekiel", "dan": "daniel",
    "hos": "hosea", "joe": "joel", "amo": "amos", "oba": "obadiah",
    "jon": "jonah", "mic": "micah", "nah": "nahum", "hab": "habakkuk",
    "zep": "zephaniah", "hag": "haggai", "zec": "zechariah", "mal": "malachi",
    "mat": "matthew", "mrk": "mark", "luk": "luke", "jhn": "john",
    "act": "acts", "rom": "romans", "1co": "1 corinthians", "2co": "2 corinthians",
    "gal": "galatians", "eph": "ephesians", "php": "philippians", "col": "colossians",
    "1th": "1 thessalonians", "2th": "2 thessalonians", "1ti": "1 timothy",
    "2ti": "2 timothy", "tit": "titus", "phm": "philemon", "heb": "hebrews",
    "jas": "james", "1pe": "1 peter", "2pe": "2 peter", "1jn": "1 john",
    "2jn": "2 john", "3jn": "3 john", "jud": "jude", "rev": "revelation",
}


@dataclass
class VerseResult:
    found: bool
    reference: str = ""
    text: str = ""
    translation: str = "KJV"
    error: str = ""


def normalise_reference(ref: str) -> str:
    """Clean up a reference string for the API."""
    ref = ref.strip()
    # Remove trailing punctuation
    ref = re.sub(r'[.,;!?]+$', '', ref)
    return ref


def fetch_verse(reference: str, translation: str = "KJV") -> VerseResult:
    """
    Fetch a Bible verse from bible-api.com.
    Returns VerseResult with found=False if the reference doesn't exist.
    This is used to verify AI-cited verses and catch hallucinations.
    """
    translation_code = TRANSLATION_MAP.get(translation, "kjv")
    cleaned_ref = normalise_reference(reference)

    try:
        url = f"{BIBLE_API_BASE}/{requests.utils.quote(cleaned_ref)}?translation={translation_code}"
        resp = requests.get(url, timeout=8)

        if resp.status_code == 200:
            data = resp.json()
            verses = data.get("verses", [])
            if verses:
                text = " ".join(v.get("text", "").strip() for v in verses)
                canonical_ref = data.get("reference", cleaned_ref)
                return VerseResult(
                    found=True,
                    reference=canonical_ref,
                    text=text,
                    translation=translation,
                )
            else:
                return VerseResult(
                    found=False,
                    reference=cleaned_ref,
                    error="No verses returned. This reference may not exist in this translation."
                )
        elif resp.status_code == 404:
            return VerseResult(
                found=False,
                reference=cleaned_ref,
                error="Reference not found. Check the book name, chapter, and verse number."
            )
        else:
            return VerseResult(
                found=False,
                reference=cleaned_ref,
                error=f"API returned status {resp.status_code}. Try again."
            )

    except requests.exceptions.Timeout:
        return VerseResult(
            found=False,
            reference=cleaned_ref,
            error="Request timed out. Please check your connection and try again."
        )
    except requests.exceptions.ConnectionError:
        return VerseResult(
            found=False,
            reference=cleaned_ref,
            error="Could not reach scripture database. Check your internet connection."
        )
    except Exception as e:
        return VerseResult(
            found=False,
            reference=cleaned_ref,
            error=f"Could not fetch verse: {str(e)}"
        )


def verify_verse(reference: str, claimed_text: str, translation: str = "KJV") -> dict:
    """
    Verify if claimed verse text approximately matches the actual Bible text.
    Used for hallucination detection when a user provides a verse.

    Returns:
        {
          "verified": bool,
          "actual_text": str,
          "match_score": float (0-1),
          "message": str
        }
    """
    result = fetch_verse(reference, translation)

    if not result.found:
        return {
            "verified": False,
            "actual_text": None,
            "match_score": 0.0,
            "message": f"Reference '{reference}' not found in {translation}. It may be fabricated or incorrect."
        }

    actual_words = set(result.text.lower().split())
    claimed_words = set(claimed_text.lower().split())

    if not claimed_words:
        return {
            "verified": True,
            "actual_text": result.text,
            "match_score": 1.0,
            "message": "Verse found."
        }

    overlap = actual_words.intersection(claimed_words)
    score = len(overlap) / max(len(claimed_words), 1)

    if score >= 0.70:
        message = f"✓ Verse verified in {translation}."
        verified = True
    elif score >= 0.40:
        message = f"⚠️ Verse found but text differs significantly from {translation}. Check the exact wording."
        verified = False
    else:
        message = f"⚠️ Verse reference exists but claimed text does not match {translation}. This may be misquoted or from a different translation."
        verified = False

    return {
        "verified": verified,
        "actual_text": result.text,
        "match_score": round(score, 2),
        "message": message
    }