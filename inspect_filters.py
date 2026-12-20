lines = open("sigma_cards_v2.py", encoding="utf-8").read().splitlines()
keys = ("date", "filter", "status", "league", "search", "render", "chip", "addeventlistener", "onclick", "scroll", "localstorage", "hash")
out = []
for i, line in enumerate(lines, 1):
    low = line.lower()
    if any(k in low for k in keys):
        out.append(str(i) + ": " + line.strip()[:150])
print("\n".join(out[:70]))
print("FILTER_LINES", len(out))
