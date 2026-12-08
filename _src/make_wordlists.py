"""Build _src/wordlist_data.json from the solver dictionaries in the MauiWFS8 repo.

Usage:  python3 _src/make_wordlists.py <path-to-MauiWFS8>
Reads DictionaryData/<Dictionary>/Dictionary_<Dictionary>.txt (the full shipped word lists)
and the tile values in ServicesWFS8/StaticData/TileHelper_Wordfeud.cs and TileHelper_WordsWithFriends.cs.
Run again whenever the dictionaries change, then run build.py.
"""
import json, os, re, sys

# Site language -> Wordfeud dictionary, expensive letters as (letter, max word length), extra lists.
LISTS = {
    "en": {"dic": "English_SOWPODS", "letters": [("Q", 3), ("Z", 3), ("X", 3), ("J", 3)]},
    "da": {"dic": "Danish", "letters": [("Z", 3), ("X", 3), ("C", 3)]},
    "nl": {"dic": "Dutch", "letters": [("Q", 5), ("X", 4), ("Y", 4), ("Z", 3)], "three": True},
    "sv": {"dic": "Swedish_AllForms", "letters": [("Z", 3), ("X", 3), ("C", 3)]},
    "no": {"dic": "Norwegian_Bok", "letters": [("C", 3), ("W", 3), ("Æ", 3)]},
}
# Words With Friends (English page only): dictionary, letters, and the Q-without-U list.
WWF = {"dic": "ENABLE", "letters": [("Q", 3), ("Z", 3), ("X", 3), ("J", 3)]}
# Words left off the public pages even though the dictionary allows them (vulgar/slurs).
SKIP = {"JIZ", "LEZ", "FAP", "QUEEF", "SQUAW"}

def tile_values(repo, helper="TileHelper_Wordfeud.cs"):
    src = open(os.path.join(repo, "ServicesWFS8/StaticData", helper), encoding="utf-8-sig").read()
    out = {}
    for m in re.finditer(r'\[WfDictionary\.(\w+)\]\s*=\s*new Dictionary<[^{]*\{(.*?)\n\s*\}', src, re.S):
        out[m.group(1)] = {k: int(p) for k, p, _ in
                           re.findall(r'\["(.)"\]\s*=\s*new TilePointsTotals\((\d+),\s*(\d+)\)', m.group(2))}
    return out

def words(repo, dic):
    path = os.path.join(repo, "DictionaryData", dic, f"Dictionary_{dic}.txt")
    if not os.path.exists(path):  # older repo layout
        path = os.path.join(repo, "TestServicesWFS8/WfDictionaries", f"Dictionary_{dic}.txt")
    return sorted({w.strip().upper() for w in open(path, encoding="utf-8-sig") if w.strip()} - SKIP)

def build(all_words, pts, letters):
    score = lambda w: sum(pts[c] for c in w)
    by_score = lambda ws: [[w, score(w)] for w in sorted(ws, key=lambda w: (-score(w), len(w), w))]
    out = {"two": [[w, score(w)] for w in all_words if len(w) == 2], "letters": []}
    for L, maxlen in letters:
        ws = [w for w in all_words if L in w and 2 <= len(w) <= maxlen]
        out["letters"].append({"letter": L, "points": pts[L], "max": maxlen, "words": by_score(ws)})
    return out, by_score

def main(repo):
    wf = tile_values(repo)
    data = {}
    for lang, cfg in LISTS.items():
        dic = cfg["dic"]
        ws = words(repo, dic)
        d, _ = build(ws, wf[dic], cfg["letters"])
        d["dictionary"] = dic
        if cfg.get("three"):
            d["three"] = [w for w in ws if len(w) == 3]
        data[lang] = d
        print(lang, dic, len(d["two"]), "two,", len(d.get("three", [])), "three,",
              {b["letter"]: len(b["words"]) for b in d["letters"]})
    wwf_pts = tile_values(repo, "TileHelper_WordsWithFriends.cs")[WWF["dic"]]
    ws = words(repo, WWF["dic"])
    d, by_score = build(ws, wwf_pts, WWF["letters"])
    d["dictionary"] = WWF["dic"]
    d["q_no_u"] = by_score([w for w in ws if "Q" in w and "U" not in w])
    data["wwf"] = d
    print("wwf", WWF["dic"], len(d["two"]), "two,", len(d["q_no_u"]), "Q without U,",
          {b["letter"]: len(b["words"]) for b in d["letters"]})
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wordlist_data.json")
    json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../MauiWFS8")
