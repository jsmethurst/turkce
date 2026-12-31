#!/usr/bin/env python3
"""Regenerate sozluk.txt (a plain-text copy of the Sözlük) from the DICTIONARY in app/turkish-verb-drill.html.

Run after any word change:  python3 tools/make_sozluk.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app" / "turkish-verb-drill.html"
PERSONAL = ROOT / "tools" / "jacob_personal.json"   # snapshot of the owner's Personal lists (from the database)
OUT = ROOT / "sozluk.txt"
COL = 26
RULE = "=" * 60


def load_dictionary():
    src = APP.read_text(encoding="utf-8")
    start = src.index("const DICTIONARY = {")
    parts = {}
    for name, nxt in (("verbs", "nonverbs"), ("nonverbs", "topics"), ("topics", None)):
        a = src.index(f"\n{name}: [", start) + len(f"\n{name}: ")
        b = src.index(f"\n{nxt}: [", a) if nxt else src.index("\n]", a) + 2
        body = src[a:b].rstrip().rstrip(",")
        parts[name] = json.loads(body)
    for k in parts:
        parts[k].sort(key=lambda r: r["order"])
    return parts


def upper_tr(label):
    # "1. Ünite 26-50" -> "1. ÜNİTE 26-50"; plain .upper() would give "ÜNITE".
    return label.replace("i", "İ").upper() if "Ünite" in label else label.upper()


def section(title):
    return [title, "-" * len(title)]


def verb_lines(v):
    lines = [v["inf"].ljust(COL) + v["gloss"]]
    for c in v.get("cases") or []:
        ex = re.sub(r"</?b>", "", c["ex"])
        lines.append(f"    {c['c']}: {ex}  ({c['en']})")
    return lines


def chunks(items, size=25):
    for i in range(0, len(items), size):
        yield i + 1, i + len(items[i:i + size]), items[i:i + size]


def main():
    d = load_dictionary()
    verbs, nonverbs, topics = d["verbs"], d["nonverbs"], d["topics"]
    out = ["TÜRKÇE — SÖZLÜK", "", f"{len(verbs)} verbs · {len(nonverbs)} non-verbs · {len(topics)} topics", "",
           RULE, "FİİLLER (VERBS)", RULE, ""]
    groups = []
    n = 0
    for page in (1, 2, 3, 4):   # A1 Listede: the numbers run on from one page to the next
        items = [v for v in verbs if v["page"] == page]
        if items:
            groups.append((f"A1 LISTEDE {n + 1}-{n + len(items)}", items))
            n += len(items)
    for page, name in (("other", "A1 DERSTE"), ("a2l", "A2 LISTEDE"), ("a2", "A2 DERSTE"), ("b1", "B1 DERSTE")):
        items = [v for v in verbs if v["page"] == page]
        for a, b, chunk in chunks(items):
            groups.append((f"{name} {a}-{b}", chunk))
    for title, items in groups:
        out += section(title)
        for v in items:
            out += verb_lines(v)
        out.append("")
    out += ["", RULE, "NON-VERBS", RULE, ""]
    # A1 Listede = Ünite 1, Ünite 2, Sıfatlar, numbered on from one list to the next (as in the app).
    listede = 0
    for unit, name, runs_on in ((1, "A1 Listede", True), (2, "A1 Listede", True), ("sifatlar", "A1 Listede", True),
                                ("other", "A1 Derste", False), ("a2l", "A2 Listede", False), ("a2", "A2 Derste", False), ("b1", "B1 Derste", False)):
        items = [x for x in nonverbs if x["unit"] == unit]
        offset = listede if runs_on else 0
        for a, b, chunk in chunks(items):
            out += section(upper_tr(f"{name} {offset + a}-{offset + b}"))
            out += [x["tr"].ljust(COL) + x["en"] for x in chunk]
            out.append("")
        if runs_on:
            listede += len(items)
    out += ["", RULE, "TOPICS", RULE, ""]
    for t in topics:
        out += section(t["label"])
        out += [", ".join(t["terms"]), ""]
    personal_count = 0
    if PERSONAL.exists():
        lists = json.loads(PERSONAL.read_text(encoding="utf-8"))["lists"]
        personal_count = sum(len(l["terms"]) for l in lists)
        out += ["", RULE, "JACOB'S PERSONAL LISTS (backup copy; the live lists are in the database)", RULE, ""]
        for kind, heading in (("verb", "VERBS"), ("nonverb", "NON-VERBS")):
            for l in (x for x in lists if x["kind"] == kind):
                out += section(f"{heading}: {l['name']}")
                out += [tr.ljust(COL) + en for tr, en in l["terms"]]
                out.append("")
    OUT.write_text("\n".join(out).rstrip("\n") + "\n", encoding="utf-8")
    print(f"wrote {OUT.name}: {len(verbs)} verbs, {len(nonverbs)} non-verbs, {len(topics)} topics, {personal_count} personal terms")


if __name__ == "__main__":
    main()
