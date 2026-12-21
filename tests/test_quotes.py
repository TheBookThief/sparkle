import json
import random

from sparkle import quotes


def mk(n, field="science"):
    return [{"text": f"{field} quote {i}", "author": f"A{i}", "field": field, "verified": True} for i in range(n)]


def test_shipped_data_is_clean():
    raw = json.loads(quotes.DATA.read_text())
    assert len(raw) >= 80
    texts = [q["text"] for q in raw]
    assert len(set(texts)) == len(texts)
    for q in raw:
        assert q["verified"] is True and q["source"].strip() and q["author"].strip()
        assert len(q["text"]) <= quotes.MAX_LEN and q["field"] in quotes.FIELDS
    science = sum(q["field"] == "science" for q in raw) / len(raw)
    assert science >= 0.65, science


def test_no_repeat_until_exhausted_and_survives_restart(tmp_path):
    qs, state = mk(6) + mk(4, "leader"), tmp_path / "seen.json"
    rng = random.Random(1)
    got = [quotes.pick(qs, state, rng)["text"] for _ in range(10)]     # each pick re-reads the state file
    assert len(set(got)) == 10
    assert quotes.pick(qs, state, rng)["text"] in got                   # bag refilled after exhaustion


def test_science_is_weighted():
    qs = mk(300) + mk(300, "leader")
    rng = random.Random(2)
    picks = [quotes.pick(qs, "/nonexistent-dir/x/seen.json", rng)["field"] for _ in range(400)]
    share = picks.count("science") / len(picks)
    assert 0.55 < share < 0.75


def test_render_escapes_markup():
    t, b = quotes.render({"text": "a < b & c", "author": "X & Y"}, "Look away.")
    assert t == "X & Y" and "&lt;" in b and "&amp;" in b and b.startswith("<i>") and b.endswith("Look away.")


def test_load_filters_unverified_and_invalid(tmp_path):
    data, user = tmp_path / "d.json", tmp_path / "u.json"
    data.write_text(json.dumps([{"text": "ok", "author": "A", "field": "science", "verified": True},
                                {"text": "no", "author": "B", "field": "science", "verified": False},
                                {"text": "x" * 500, "author": "C", "verified": True}]))
    user.write_text(json.dumps([{"text": "mine", "author": "Me"}]))
    assert sorted(q["text"] for q in quotes.load(data, user)) == ["mine", "ok"]


def test_missing_files_give_no_quote(tmp_path):
    assert quotes.load(tmp_path / "a.json", tmp_path / "b.json") == []
    assert quotes.pick([], tmp_path / "s.json") is None
