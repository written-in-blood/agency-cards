"""Check the CSV files in data/ and build index.html from them.
Python standard library only. Exit status is non-zero if a check fails, and index.html is then left alone."""
import csv, datetime, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAVEAT = "We checked the budget only. Rules or plans may have changed in ways not shown here."
STATUS = {"Ended", "Cut", "Under threat", "Moved or changed", "No major change found", "Grew", "Can't tell"}
YEARS = ["fte_2021", "fte_2022", "fte_2023", "fte_2024", "fte_2025", "fte_2026_estimate"]

def read(name):
    with open(ROOT / "data" / name, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

programs, status, amounts = read("programs.csv"), read("status.csv"), read("amounts.csv")
groups, agencies, sources = read("staff_programs.csv"), read("staff_agencies.csv"), read("sources.csv")

def number(s):
    if s == "": return None
    v = float(s)
    return int(v) if v == int(v) else v

def links(s):
    """'label = url | label = url' -> [[label, url], ...]"""
    return [list(x.rsplit(" = ", 1)) for x in s.split(" | ")] if s else []

# ---- checks
errors = []
def check(ok, message):
    if not ok: errors.append(message)

def unique(rows, key, name):
    seen = set()
    for r in rows:
        check(r[key] not in seen, f"{name}: {r[key]} appears twice")
        seen.add(r[key])
    return seen

program_ids = unique(programs, "id", "programs.csv")
status_ids = unique(status, "id", "status.csv")
group_ids = unique(groups, "staff_group", "staff_programs.csv")
agency_ids = unique(agencies, "agency_id", "staff_agencies.csv")
source_urls = unique(sources, "url", "sources.csv")
with_card = {p["id"] for p in programs if p["has_card"] == "yes"}
for i in sorted(with_card ^ status_ids): errors.append(f"{i}: has_card and status.csv disagree")
for a in amounts: check(a["id"] in status_ids, f"amounts.csv: unknown card {a['id']}")
for p in programs:
    check(p["verified"] in ("TRUE", "FALSE"), f"{p['id']}: verified must be TRUE or FALSE")
    if p["verified"] == "TRUE":
        check(p["verified_by"] and re.fullmatch(r"\d{4}-\d{2}-\d{2}", p["verified_on"]), f"{p['id']}: verified needs verified_by and verified_on (YYYY-MM-DD)")
cited = [(p["id"], p["url"]) for p in programs]
for s in status:
    i = s["id"]
    check(i in program_ids, f"status.csv: unknown card {i}")
    check(s["status"] in STATUS, f"{i}: unknown status {s['status']!r}")
    for a in filter(None, s["also"].split("; ")): check(a in STATUS, f"{i}: unknown status {a!r}")
    check(s["staff_agency"] in agency_ids, f"{i}: unknown agency {s['staff_agency']}")
    check(not s["staff_group"] or s["staff_group"] in group_ids, f"{i}: unknown staff group {s['staff_group']}")
    cited += [(i, u) for _, u in links(s["sources"])]
for g in groups: cited += [(g["staff_group"], u) for _, u in links(g["sources"])]
for a in agencies: cited += [(a["agency_id"], u) for _, u in links(a["sources"])]
for who, url in cited: check(url.split("#")[0] in source_urls, f"{who}: {url} is not in sources.csv")
if errors:
    print("\n".join(errors)); sys.exit(f"{len(errors)} problem(s) found; index.html not changed")

# ---- cards
def spoken(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"
P = {p["id"]: p for p in programs}
A = {a["agency_id"]: a for a in agencies}
change = lambda a, b: round((b - a) / a * 100)
heads = lambda a: [int(a["headcount_2025_01"]), int(a["headcount_2026_01"])]
years = lambda r: [number(r[y]) for y in YEARS]
G = {g["staff_group"]: dict(name=g["name"], years=years(g), src=links(g["sources"]), note=g["note"], face=g["scope"] == "program") for g in groups}
money = {}
for a in amounts: money.setdefault(a["id"], []).append([a["label"], number(a["millions"])])

cards = []
for s in status:
    p, a = P[s["id"]], A[s["staff_agency"]]
    cards.append(dict(
        id=s["id"], g=p["draw_group"], shared=s["budget_line"] == "larger line", agency=p["agency_name"],
        title=p["title"], description=p["description"], url=p["url"], status=s["status"],
        ver=spoken(p["verified_on"]) if p["verified"] == "TRUE" else "", vd=p["verified_on"],
        also=[x for x in s["also"].split("; ") if x], text=s["what_happened"], sources=links(s["sources"]),
        money=money.get(s["id"], []), note=s["note"], cav=CAVEAT if s["checked"] == "budget only" else "",
        staff=dict(agency=a["name"], h=heads(a), pct=change(*heads(a)), ccc=s["id"].startswith("CCC"), prog=G.get(s["staff_group"]))))

table = []
for p in programs:
    row = dict(id=p["id"], o=p["official_name"], c=p["program_specific_cost"], q=p["supporting_quote"])
    if p["id"] not in status_ids:
        row.update(t=p["title"], a=p["agency_name"], d=p["description"], u=p["url"], why=p["flag"].lower())
    table.append(row)

# ---- agency staffing
total = A["USDA"]
ag = [dict(id=a["agency_id"], name=a["name"], years=years(a), h=heads(a), pct=change(*heads(a)), note=a["note"], src=links(a["sources"]))
      for a in agencies if a is not total]
ag.sort(key=lambda x: x["pct"])
headcount_url = links(total["sources"])[0][1]
top = dict(total=dict(name=total["name"], h=heads(total), pct=change(*heads(total))), ag=ag, src=headcount_url)

# ---- sources: which cards each one supports
used = {}
for c in cards:
    urls = [c["url"]] + [u for _, u in c["sources"]] + [u for _, u in (c["staff"]["prog"] or {"src": []})["src"]]
    if P[c["id"]]["other_source"].startswith("http"): urls.append(P[c["id"]]["other_source"])
    for u in urls:
        ids = used.setdefault(u.split("#")[0], [])
        if c["id"] not in ids: ids.append(c["id"])
chapters = {}
for s in sources:
    if s["kind"] == "budget notes": chapters.setdefault(s["chapter"], {})[s["edition"]] = s["url"]
EDITIONS = ("2024", "2026", "2027")
ch = [dict(n=n, u=[e.get(y, "") for y in EDITIONS], c=[len(used.get(e.get(y, ""), [])) for y in EDITIONS]) for n, e in chapters.items()]
refs = [dict(k="gov" if s["kind"] == "government" else "news", apa=s["apa"], url=s["url"], ok=int(s["citation_checked"] == "yes"),
             ids=used.get(s["url"], []), staff=s["url"] == headcount_url) for s in sources if s["kind"] != "budget notes"]
refs.sort(key=lambda r: r["apa"].replace("*", "").lower())

# ---- page
def js(o): return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
page = (ROOT / "scripts" / "template.html").read_text(encoding="utf-8")
for mark, value in (("/*DATA*/", js(cards)), ("/*TOP*/", js(top)), ("/*TB*/", js(table)), ("/*SRC*/", js(dict(ch=ch, refs=refs))),
                    ("{{ASOF}}", spoken(max(s["as_of"] for s in status)))):
    page = page.replace(mark, value)
(ROOT / "index.html").write_text(page, encoding="utf-8")
done = sum(bool(c["ver"]) for c in cards)
unchecked = sum(not r["ok"] for r in refs)
print(f"index.html written: {len(cards)} cards ({done} verified), {len(table)} programs, {len(refs)} sources outside the budget notes ({unchecked} citations to check)")
