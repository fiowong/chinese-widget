#!/usr/bin/env python3
"""Build the Scriptable widget from the HSK vocabulary data.

Usage:
    python3 scripts/build.py path/to/complete.json

Reads complete.json from https://github.com/drkameleon/complete-hsk-vocabulary
(MIT licence), keeps every word that is in level 5 or 6 of any HSK list
(HSK 2.0, HSK 3.0, or the newer revision of HSK 3.0), and writes
dist/HSK Words.js with the words embedded in it. Words in data/extra_words.json
(made by scripts/import_extra.py from your own word lists) are added too.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "src" / "widget.template.js"
OUT = ROOT / "dist" / "HSK Words.js"
EXTRA = ROOT / "data" / "extra_words.json"

WANTED = {"old-5", "old-6", "new-5", "new-6", "newest-5", "newest-6"}
MAX_MEANINGS = 3
MAX_MEANING_CHARS = 90
MAX_FORMS = 2

# Meanings that are rarely what a learner wants to see.
SKIP_MEANING = re.compile(
    r"^(surname |(old |unofficial |archaic )?variant of |see [^ ]+$|used in |abbr\. for "
    r"|erhua (form|variant) of |(also|Taiwan) pr\. |also written )",
    re.IGNORECASE,
)


def tidy(meaning):
    """'see 哥們|哥们[ge1 men5]' -> 'see 哥们'; drops ', Taiwan pr. [...]' notes."""
    meaning = re.sub(r"[,;]?\s*(also|Taiwan) pr\. \[[^\]]*\]", "", meaning)
    meaning = re.sub(r"[^\s|,;()]+\|([^\s\[,;()]+)", r"\1", meaning)
    return re.sub(r"\[[A-Za-z0-9:, ]+\]", "", meaning).strip()


def level_for(levels, scheme):
    """Lowest level of a word in one scheme ('old', 'new' or 'newest'), or None."""
    found = [int(l.split("-")[1]) for l in levels if l.split("-")[0] == scheme]
    return min(found) if found else None


def clean_meanings(meanings):
    kept = [tidy(m) for m in meanings if not SKIP_MEANING.search(m)]
    kept = [m for m in kept if m]
    text = "; ".join(kept[:MAX_MEANINGS])
    if len(text) > MAX_MEANING_CHARS:
        text = text[: MAX_MEANING_CHARS - 1].rstrip(" ;,") + "…"
    return text


def entry(word):
    readings = []
    forms = word["forms"]
    common = [f for f in forms if not f["transcriptions"]["pinyin"][:1].isupper()]
    for form in common or forms:  # skip names (Guǎn zǐ) when there is an everyday reading
        meaning = clean_meanings(form["meanings"])
        pinyin = form["transcriptions"]["pinyin"]
        if meaning and pinyin.lower() not in [p.lower() for p, _ in readings]:
            readings.append((pinyin, meaning))
        if len(readings) == MAX_FORMS:
            break
    if not readings:  # every meaning was filtered out: fall back to the first form
        form = word["forms"][0]
        readings = [(form["transcriptions"]["pinyin"], "; ".join(form["meanings"][:MAX_MEANINGS]))]

    levels = word["level"]
    # HSK 3.0 level: the lower of the 2021 list and its newer revision.
    v3 = min(filter(None, [level_for(levels, "newest"), level_for(levels, "new")]), default=None)
    v2 = level_for(levels, "old")
    return [
        word["simplified"],
        " / ".join(p for p, _ in readings),
        " · ".join(m for _, m in readings),
        v3 or 0,
        v2 or 0,
    ]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    words = [entry(w) for w in data if WANTED & set(w["level"])]
    official = len(words)
    if EXTRA.exists():
        have = {w[0] for w in words}
        words += [w for w in json.loads(EXTRA.read_text(encoding="utf-8")) if w[0] not in have]
    words.sort(key=lambda w: w[0])  # stable order regardless of source order

    payload = json.dumps(words, ensure_ascii=False, separators=(",", ":"))
    template = TEMPLATE.read_text(encoding="utf-8")
    assert "/*WORDS*/[]" in template
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(template.replace("/*WORDS*/[]", payload), encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)} with {len(words)} words "
          f"({official} from the HSK lists, {len(words) - official} from data/extra_words.json) "
          f"({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
