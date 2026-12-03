"""Find @elonmusk replies and quote posts whose text is a single word.

    python one_word/find.py --year 2026                # reads the sheet's export action (SHEET_ENDPOINT, SHEET_SECRET)
    python one_word/find.py --year 2026 --rows rows.json   # or a saved list of export-shaped rows

Writes out/one_word.json (sorted oldest first) and out/one-word-posts-<year>.csv, and prints the counts.

One word means: after removing @-mentions and links, the text holds exactly one word. Punctuation, emoji and flags
beside it don't count against it, and numbers count as words ("1000%"). Posts with no words at all (emoji, links or
tags only) are left out, and so are Japanese, Chinese and Korean posts, whose word boundaries can't be counted this way.
"""

import argparse
import csv
import json
import os
import re
import sys
import unicodedata
from collections import Counter

MENTION = re.compile(r"(?<![\w@])@\w+")
URL = re.compile(r"https?://\S+")
WORD = re.compile(r"[^\W_]+(?:['’\-][^\W_]+)*")
CJK = re.compile(r"[぀-ヿ㐀-鿿가-힯]")


def words_of(text):
    return WORD.findall(URL.sub("", MENTION.sub("", text)))


def classify(text):
    """'one' with the word, 'zero', 'cjk' or 'many'."""
    w = words_of(text)
    if not w:
        return "zero", None
    if len(w) > 1:
        return "many", None
    if CJK.search(w[0]):
        return "cjk", None
    return "one", w[0]


def load_rows(path):
    if path:
        return json.load(open(path))
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collector"))
    from sheet import sheet_call
    return sheet_call("export")["rows"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", default="2026")
    ap.add_argument("--rows", help="JSON list of rows shaped like the sheet's export (post_id, date_ct, type, link, text, status)")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "out"))
    a = ap.parse_args()
    rows = [r for r in load_rows(a.rows) if str(r.get("date_ct", "")).startswith(a.year)]
    resp = [r for r in rows if r.get("type") in ("Reply", "Quote")]
    tally, one = Counter(), []
    for r in resp:
        kind, word = classify(r.get("text") or "")
        tally[kind] += 1
        if kind == "one":
            one.append({**r, "word": word})
    one.sort(key=lambda r: (r["date_ct"][:10], int(r["post_id"])))
    os.makedirs(a.out, exist_ok=True)
    json.dump(one, open(os.path.join(a.out, "one_word.json"), "w"), ensure_ascii=False)
    with open(os.path.join(a.out, f"one-word-posts-{a.year}.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Date (CT)", "Type", "Word", "Text", "Link", "Post ID", "Status"])
        for r in one:
            w.writerow([r["date_ct"], r["type"], r["word"], r["text"], r["link"], r["post_id"], r.get("status", "")])
    print(f"{len(rows)} posts in {a.year}; {len(resp)} replies and quotes; {len(one)} one-word "
          f"({len(one) / max(len(resp), 1):.1%}); left out: {tally['zero']} with no words, {tally['cjk']} CJK")
    for t in ("Reply", "Quote"):
        print(f"  {t}: {sum(r['type'] == t for r in one)} of {sum(r['type'] == t for r in resp)}")
    print("  top words:", Counter(r["word"].lower() for r in one).most_common(12))


if __name__ == "__main__":
    main()
