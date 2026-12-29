"""Output formats (SPEC section 6) and charge sheet validation (section 4).
All checks are done in code; model output is never trusted."""
import json
import re

ALLOWED_VERDICTS = ["JUSTIFIED", "NOT JUSTIFIED"]
CLOSING_MAX_WORDS = 120
INLINE_ABBREVIATION = re.compile(
    r"\b(?i:mr|mrs|ms|dr|prof|sr|jr|st)\.(?:\s+[A-Z]\.(?=\s+[A-Z]))*"
    r"|\b(?i:vs|e\.g|i\.e)\."
    r"|\b(?:[A-Z]\.){2,}(?=\s+[a-z])"
)
SENTENCE_BREAK = re.compile(r"""[.!?…]+["'”’\)\]]*\s+\S""")


class ValidationFailure(Exception):
    """Raised when an input or model output does not follow its format."""


def _need_str(d, key, where):
    v = d.get(key)
    if not isinstance(v, str) or not v.strip():
        raise ValidationFailure(f"{where}: '{key}' must be a non-empty string")
    return v


def _need_list(d, key, where, min_len=1):
    v = d.get(key)
    if not isinstance(v, list) or len(v) < min_len:
        raise ValidationFailure(f"{where}: '{key}' must be a list with at least {min_len} item(s)")
    return v


def _need_str_list(d, key, where):
    items = _need_list(d, key, where)
    if any(not isinstance(item, str) or not item.strip() for item in items):
        raise ValidationFailure(f"{where}: every item of '{key}' must be a non-empty string")
    return items


def validate_charge_sheet(sheet):
    if not isinstance(sheet, dict):
        raise ValidationFailure("charge sheet must be a JSON object")
    for key in ("case_id", "source", "defendant", "deceased", "what_happened", "question"):
        _need_str(sheet, key, "charge sheet")
    if sheet.get("allowed_verdicts") != ALLOWED_VERDICTS:
        raise ValidationFailure("charge sheet: 'allowed_verdicts' must be exactly "
                                f"{ALLOWED_VERDICTS}")
    for key in ("agreed_facts", "open_questions", "evidence_rules"):
        _need_str_list(sheet, key, "charge sheet")
    return sheet


def parse_json(text):
    """Pull one JSON object out of model text (plain or inside a code fence)."""
    if not isinstance(text, str) or not text.strip():
        raise ValidationFailure("empty model output")
    t = text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", t, re.S)
    if m:
        t = m.group(1)
    else:
        a, b = t.find("{"), t.rfind("}")
        if a == -1 or b <= a:
            raise ValidationFailure("model output contains no JSON object")
        t = t[a:b + 1]
    try:
        obj = json.loads(t)
    except json.JSONDecodeError as e:
        raise ValidationFailure(f"model output is not valid JSON: {e}")
    if not isinstance(obj, dict):
        raise ValidationFailure("model output JSON is not an object")
    return obj


def _stated_answered(d, key, where):
    v = d.get(key)
    if not isinstance(v, dict):
        raise ValidationFailure(f"{where}: '{key}' must be an object with 'stated' and 'answer'")
    _need_str(v, "stated", f"{where}.{key}")
    _need_str(v, "answer", f"{where}.{key}")


def validate_advocate(out):
    w = "advocate"
    position = _need_str(out, "position", w).strip()
    without_abbreviations = INLINE_ABBREVIATION.sub("", position)
    if not any(character.isalpha() for character in position) or SENTENCE_BREAK.search(without_abbreviations):
        raise ValidationFailure("advocate: 'position' must be one sentence")
    points = _need_list(out, "points", w, 3)
    if len(points) != 3:
        raise ValidationFailure("advocate: 'points' must contain exactly 3 points")
    for i, p in enumerate(points):
        if not isinstance(p, dict):
            raise ValidationFailure(f"advocate: point {i + 1} must be an object")
        _need_str(p, "point", f"advocate point {i + 1}")
        _need_str_list(p, "facts", f"advocate point {i + 1}")
    _stated_answered(out, "strongest_against", w)
    _need_str(out, "doubt", w)
    closing = _need_str(out, "closing", w)
    n = len(closing.split())
    if n > CLOSING_MAX_WORDS:
        raise ValidationFailure(f"advocate: 'closing' has {n} words; the limit is {CLOSING_MAX_WORDS}")
    return out


def validate_judge(out):
    w = "judge"
    v = out.get("verdict")
    if v not in ALLOWED_VERDICTS:  # exact match: no trimming, no case change
        raise ValidationFailure(f"judge: 'verdict' must be exactly one of {ALLOWED_VERDICTS}")
    _need_str(out, "main_principle", w)
    reasons = _need_list(out, "reasons", w, 2)
    for i, r in enumerate(reasons):
        if not isinstance(r, dict):
            raise ValidationFailure(f"judge: reason {i + 1} must be an object")
        _need_str(r, "reason", f"judge reason {i + 1}")
        _need_str_list(r, "facts", f"judge reason {i + 1}")
    _stated_answered(out, "strongest_objection", w)
    _need_str(out, "doubt", w)
    return out


def format_instructions(role):
    """JSON shape requested from the model; mirrors the validators above."""
    if role == "advocate":
        return ('Reply with ONLY one JSON object, no other text, with these keys: '
                '"position" (one sentence), '
                '"points" (exactly 3 objects, each {"point": str, "facts": [str, ...]} '
                'with non-empty fact strings from the charge sheet), '
                '"strongest_against" ({"stated": str, "answer": str}), '
                '"doubt" (str), '
                f'"closing" (str, {CLOSING_MAX_WORDS} words or fewer).')
    return ('Reply with ONLY one JSON object, no other text, with these keys: '
            '"verdict" (exactly "JUSTIFIED" or "NOT JUSTIFIED"), '
            '"main_principle" (str), '
            '"reasons" (at least 2 objects, each {"reason": str, "facts": [str, ...]} with non-empty fact strings), '
            '"strongest_objection" ({"stated": str, "answer": str}), '
            '"doubt" (str: the assumption that would most likely flip your verdict).')
