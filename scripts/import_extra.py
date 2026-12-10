#!/usr/bin/env python3
"""Find words in your own word lists that the widget doesn't have yet.

Usage:
    python3 scripts/import_extra.py \
        --hsk complete.json --cedict cedict_ts.u8 \
        --pdf "HSK-5-Vocabulary.pdf:5" --pdf "HSK-6-Vocabulary.pdf:6" \
        --notes "HSK_生词.docx"

--hsk     complete.json from https://github.com/drkameleon/complete-hsk-vocabulary
--cedict  CC-CEDICT (https://www.mdbg.net/chinese/dictionary?page=cc-cedict), unzipped
--pdf     a numbered HSK word list (No. / Chinese / Pinyin / English), with its
          HSK level after a colon; can be given more than once. Needs pdftotext.
--notes   a .docx of study notes: any line with Chinese words on it. Text in
          [square brackets] is treated as an example sentence and skipped.

Writes data/extra_words.json, which scripts/build.py adds to the widget.
Rules:
  - Every word in a PDF list is added, labelled with that list's HSK 2.0 level.
  - A word from the notes is added unless it is officially HSK 1-4 (the widget
    is for HSK 5-6). HSK 7-9 words keep their level; other words are labelled
    "From your notes".
  - Pinyin and meanings come from complete.json, else CC-CEDICT. A word in
    neither is kept only if it is the last Chinese word on its line (where the
    notes put the word being defined); its meaning is that line's English and
    its pinyin is generated with pypinyin.
"""
import argparse
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import WANTED, clean_meanings, entry, level_for  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "extra_words.json"
CJK = "㐀-鿿"
LATIN = "A-Za-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜüÜâêîôûÂÊÎÔÛ"


# ---------- Reading the sources ----------

def pdf_words(path, level):
    text = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True,
                          text=True, check=True).stdout
    words = {}
    for line in text.splitlines():
        m = re.match(rf"^\s*(\d{{1,4}})\s+([{CJK}]+)", line)
        if m:
            words.setdefault(int(m.group(1)), m.group(2))
    return [(w, level) for _, w in sorted(words.items())]


def notes_lines(path):
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
        line = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))
        line = line.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
        if line.strip():
            yield line


def notes_words(path):
    """(word, gloss, is_last_on_line) for every Chinese word in the notes."""
    for line in notes_lines(path):
        line = re.sub(r"\[[^\]]*\]|【[^】]*】", " ", line)  # example sentences
        gloss = re.sub(rf"[{CJK}]+|[（）()]\s*[）)]|\(\d+\)", " ", line)
        gloss = re.sub(r"\s*/\s*(?=/|$)|^\s*/\s*", " ", gloss)
        gloss = re.sub(r"\s+", " ", gloss).strip(" /,;:-–")
        # Pinyin typed between characters, e.g. 机xiè械 -> 机械
        line = re.sub(rf"(?<=[{CJK}])[{LATIN}]+(?=[{CJK}])", "", line)
        # Pinyin typed right before a word, e.g. kuài脍炙人口 -> 脍炙人口
        line = re.sub(rf"(?<![{LATIN}])[a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜüâêîôû]+(?=[{CJK}])",
                      lambda m: m.group(0) if len(m.group(0)) > 6 else "", line)
        runs = re.findall(rf"[{CJK}]+", line)
        for i, run in enumerate(runs):
            yield run, gloss, i == len(runs) - 1


# ---------- Dictionaries ----------

def load_cedict(path):
    d = {}
    for line in open(path, encoding="utf-8"):
        m = re.match(r"(\S+) (\S+) \[([^\]]+)\] /(.*)/\s*$", line)
        if m and not line.startswith("#"):
            d.setdefault(m.group(2), []).append((m.group(3), m.group(4).split("/")))
    return d


TONES = {"a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ"}


def syllable(s):
    """'zhong1' -> 'zhōng', 'lu:4' -> 'lǜ'."""
    s = s.replace("u:", "ü").replace("v", "ü")
    m = re.match(r"^([a-zA-Zü]+)([1-5])$", s)
    if not m:
        return s
    body, tone = m.group(1), int(m.group(2))
    if tone == 5:
        return body
    low = body.lower()
    if "a" in low:
        i = low.index("a")
    elif "e" in low:
        i = low.index("e")
    elif "ou" in low:
        i = low.index("o")
    else:
        i = max(low.rfind(v) for v in "iouü")
    mark = TONES[low[i]][tone - 1]
    return body[:i] + (mark.upper() if body[i].isupper() else mark) + body[i + 1:]


def cedict_entry(word, cedict):
    readings = []
    entries = [e for e in cedict[word] if not e[0][:1].isupper()] or cedict[word]  # skip names
    for numeric, meanings in entries:
        meaning = clean_meanings(meanings)
        if not meaning:  # 'erhua form of 哥們|哥们[ge1 men5]': use the base word's meaning
            base = re.match(r"erhua (?:form|variant) of [^|\s]+\|([^\[\s]+)", meanings[0])
            if base and base.group(1) in cedict and base.group(1) != word:
                found = cedict_entry(base.group(1), cedict)
                meaning = found[1] if found else ""
        pinyin = " ".join(syllable(s) for s in numeric.split())
        pinyin = re.sub(r" r\b", "r", pinyin)  # 'gē men r' -> 'gē menr'
        if meaning and pinyin.lower() not in [p.lower() for p, _ in readings]:
            readings.append((pinyin, meaning))
        if len(readings) == 2:
            break
    if not readings:
        return None
    return " / ".join(p for p, _ in readings), " · ".join(m for _, m in readings)


def generated_pinyin(word):
    from pypinyin import pinyin
    text = " ".join(s[0] for s in pinyin(word))
    return re.sub(r" ér$", "r", text) if len(word) > 1 and word.endswith("儿") else text


# ---------- Main ----------

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hsk", required=True)
    ap.add_argument("--cedict", required=True)
    ap.add_argument("--pdf", action="append", default=[])
    ap.add_argument("--notes", action="append", default=[])
    a = ap.parse_args()

    hsk = {w["simplified"]: w for w in json.loads(Path(a.hsk).read_text(encoding="utf-8"))}
    in_widget = {h for h, w in hsk.items() if WANTED & set(w["level"])}
    cedict = load_cedict(a.cedict)

    extra, report = {}, {"pdf": 0, "notes_hsk7": 0, "notes_other": 0, "notes_generated": 0,
                         "skipped_hsk1_4": 0, "skipped_unknown": 0}

    def add(word, v2_override=None):
        if word in hsk:
            e = entry(hsk[word])
            if v2_override:
                e[4] = v2_override
            return e
        found = cedict_entry(word, cedict) if word in cedict else None
        if found:
            return [word, found[0], found[1], 0, v2_override or 0]
        return None

    for spec in a.pdf:
        path, _, level = spec.rpartition(":")
        for word, lvl in pdf_words(path, int(level)):
            if word in in_widget or word in extra:
                continue
            e = add(word, lvl)
            if e:
                extra[word] = e
                report["pdf"] += 1
            else:
                print(f"  no pinyin or meaning found for PDF word {word}; skipped")

    for path in a.notes:
        for word, gloss, last in notes_words(path):
            if word in in_widget or word in extra:
                continue
            if word in hsk:
                levels = hsk[word]["level"]
                lowest = min(level_for(levels, s) or 9 for s in ("old", "new", "newest"))
                if lowest <= 4:
                    report["skipped_hsk1_4"] += 1
                    continue
                extra[word] = add(word)
                report["notes_hsk7"] += 1
            elif word in cedict and cedict_entry(word, cedict):
                extra[word] = add(word)
                report["notes_other"] += 1
            elif last and 2 <= len(word) <= 6 and re.search(r"[A-Za-z]{3}", gloss) \
                    and not re.search(r"\d", re.sub(r"^\(\d+\)", "", gloss)):
                meaning = gloss if len(gloss) <= 90 else gloss[:89].rstrip(" ;,") + "…"
                extra[word] = [word, generated_pinyin(word), meaning, 0, 0]
                report["notes_generated"] += 1
            else:
                report["skipped_unknown"] += 1

    words = sorted(extra.values(), key=lambda w: w[0])
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("[\n" + ",\n".join(json.dumps(w, ensure_ascii=False) for w in words) + "\n]\n",
                   encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)} with {len(words)} words")
    for k, v in report.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
