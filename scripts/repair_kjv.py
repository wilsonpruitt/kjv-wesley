#!/usr/bin/env python3
"""Repair the imported KJV (run after scripts/import_kjv.py, before the search index).

  python3 scripts/repair_kjv.py

The thiagobodruk en_kjv.json that import_kjv.py reads drops six verses (Matt 2:16, 22:1, 26:38;
Mark 4:40, 7:11, 8:8), renumbering everything after each drop, and splits four standard KJV verses
in two (1 Sam 20:42, 1 Kgs 22:43, 3 John 14, Rev 13:1). raw/kjv-repairs.json lists the fixes and
carries the six restored verses (Project Gutenberg #10). Idempotent: a chapter already at the right
length is left alone. Ends by checking the total is the KJV's 31,102.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KJV = ROOT / "data" / "kjv"
REP = json.loads((ROOT / "raw" / "kjv-repairs.json").read_text(encoding="utf-8"))
EXPECT = {("matthew", 2): 23, ("matthew", 22): 46, ("matthew", 26): 75, ("mark", 4): 41, ("mark", 7): 37,
          ("mark", 8): 38, ("1samuel", 20): 42, ("1kings", 22): 53, ("3john", 1): 14, ("revelation", 12): 17}

books = {}
def book(slug):
    if slug not in books:
        books[slug] = json.loads((KJV / f"{slug}.json").read_text(encoding="utf-8"))
    return books[slug]
def renumber(ch):
    for i, v in enumerate(ch["verses"], 1):
        v["verse"] = i

done = []
for r in REP["insert"]:
    ch = book(r["slug"])["chapters"][r["chapter"] - 1]
    if len(ch["verses"]) == EXPECT[(r["slug"], r["chapter"])]:
        continue
    ch["verses"].insert(r["verse"] - 1, {"verse": r["verse"], "text": r["text"]})
    renumber(ch); done.append(f'insert {r["slug"]} {r["chapter"]}:{r["verse"]}')
for r in REP["join"]:
    b = book(r["slug"]); ch = b["chapters"][r["chapter"] - 1]
    if len(ch["verses"]) == EXPECT[(r["slug"], r["chapter"])]:
        continue
    extra = ch["verses"].pop(r["verse"] - 1)
    if r["into"] == "previous":
        prev = ch["verses"][r["verse"] - 2]; prev["text"] = prev["text"].rstrip() + " " + extra["text"].strip()
    else:
        nxt = b["chapters"][r["chapter"]]["verses"][0]
        nxt["text"] = extra["text"].strip().rstrip(".") + ", " + nxt["text"].strip()[0].lower() + nxt["text"].strip()[1:]
    renumber(ch); done.append(f'join {r["slug"]} {r["chapter"]}:{r["verse"]} into {r["into"]}')
for (slug, c), n in EXPECT.items():
    got = len(book(slug)["chapters"][c - 1]["verses"])
    assert got == n, f"{slug} {c}: {got} verses, want {n}"
for slug, b in books.items():
    (KJV / f"{slug}.json").write_text(json.dumps(b, ensure_ascii=False), encoding="utf-8")
idx = json.loads((KJV / "index.json").read_text(encoding="utf-8"))
total = 0
for m in idx:
    b = book(m["slug"])
    m["verse_count"] = sum(len(c["verses"]) for c in b["chapters"]); total += m["verse_count"]
(KJV / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8")
print("\n".join(done) or "nothing to repair"); print("total verses:", total)
assert total == 31102, total
