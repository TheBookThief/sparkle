"""Curated quotes (with sources) and a weighted shuffle bag so none repeats until all have been shown."""
import hashlib
import html
import json
import os
import random
from pathlib import Path

DATA = Path(__file__).parent / "data" / "quotes.json"
USER = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "sparkle" / "quotes.json"
STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "sparkle" / "quotes_seen.json"
FIELDS = {"science", "philosophy", "leader", "writer", "other"}
MAX_LEN = 170
SCIENCE_SHARE = 0.65        # probability that the next quote comes from a scientist (when any are left)


def quote_id(q):
    return hashlib.sha1((q["text"] + "|" + q["author"]).encode()).hexdigest()[:10]


def valid(q):
    return (isinstance(q, dict) and isinstance(q.get("text"), str) and isinstance(q.get("author"), str)
            and q["text"].strip() and q["author"].strip() and len(q["text"]) <= MAX_LEN
            and q.get("field", "other") in FIELDS)


def _read(path):
    try:
        return [q for q in json.loads(Path(path).read_text()) if valid(q)]
    except (OSError, ValueError, TypeError):
        return []


def load(data=DATA, user=USER):
    """Shipped quotes (only verified ones) plus the user's own, de-duplicated by text."""
    out, seen = [], set()
    for q in [x for x in _read(data) if x.get("verified")] + _read(user):
        if q["text"] not in seen:
            seen.add(q["text"]); out.append({**q, "field": q.get("field", "other")})
    return out


def pick(quotes=None, state=STATE, rng=None):
    """Next quote: never a repeat until every quote has been shown; science-weighted. None if there are none."""
    quotes = load() if quotes is None else quotes
    if not quotes:
        return None
    rng = rng or random
    try:
        seen = set(json.loads(Path(state).read_text()).get("seen", []))
    except (OSError, ValueError, AttributeError):
        seen = set()
    left = [q for q in quotes if quote_id(q) not in seen]
    if not left:
        seen, left = set(), list(quotes)
    sci = [q for q in left if q["field"] == "science"]
    oth = [q for q in left if q["field"] != "science"]
    pool = sci if sci and (not oth or rng.random() < SCIENCE_SHARE) else oth
    q = rng.choice(pool)
    seen.add(quote_id(q))
    try:
        Path(state).parent.mkdir(parents=True, exist_ok=True)
        Path(state).write_text(json.dumps({"seen": sorted(seen)}))
    except OSError:
        pass
    return q


def render(q, instruction=None):
    """(title, body-markup) for a notification: author as title, italic quote as body."""
    body = f"<i>\u201c{html.escape(q['text'], quote=False)}\u201d</i>"
    if instruction:
        body += f"\n{html.escape(instruction, quote=False)}"
    return q["author"], body
