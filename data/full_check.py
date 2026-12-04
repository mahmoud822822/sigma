import json, re, pathlib
print("=== 1 - العد ===")
orig=json.load(open("data/sigma_site.json"))
test=json.load(open("data/sigma_site_test_25_basket_clean.json"))
def finished(d):
    return [m for m in d.get("matches",[]) if str(m.get("date","")) in ("2026-12-02","2026-12-03") and m.get("score") is not None]
o=finished(orig); t=finished(test)
print("original finished", len(o))
print("test finished", len(t))
print("test football", len([m for m in t if m.get("sport")=="football" or m.get("sport") is None]))
print("test basket", len([m for m in t if m.get("sport")=="basketball"]))
print("test cap", test.get("cap"), "risk", test.get("risk"))
print("=== 2 - المكرر والناقص ===")
keys=[(str(m.get("home","")).strip(), str(m.get("away","")).strip(), str(m.get("date",""))) for m in t]
print("duplicates", len(keys)-len(set(keys)))
for m in t:
    sc=str(m.get("score",""))
    if not sc or str(m.get("hg",""))=="" or str(m.get("ag",""))=="":
        print("BAD SCORE", m.get("home"), m.get("away"), m.get("date"))
print("=== 3 - entity tags ===")
for f in ["index.html","data/sigma_site_test_25_basket_clean.json","data/sigma_site.json"]:
    try:
        txt=pathlib.Path(f).read_text(encoding="utf-8", errors="ignore")
        print(f, "entity_tag_count", txt.count("entity-"))
    except Exception as e:
        print(f, "not found", e)
print("=== 4 - Point ===")
print("Point must be DISPLAY ONLY - check sigma_point_decision.json manually")
print("=== DONE ===")
