"""Offline tests for the Super-Spiked additions (new sectors, Regulatory topic, SEC 8-K search,
FERC page reader, default_topic).   python tests/test_additions.py"""
import json
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import fetch  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
failed = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        failed.append(msg)


clf = fetch.Classifier(yaml.safe_load(open(fetch.CONFIG / "taxonomy.yaml")),
                       yaml.safe_load(open(fetch.CONFIG / "companies.yaml")))


def tag(title, summary=""):
    secs, subs, tops, subtops = clf.classify(title, summary)
    return set(secs), set(subs), set(tops), set(subtops)


# ── New sectors: should be tagged ──
cases = [
    ("Nvidia Unveils Next-Generation AI Chip as Demand for GPUs Soars", "tech/semis"),
    ("Microsoft to Spend $80 Billion on AI Data Centers This Year", "tech/data_centers"),
    ("CoreWeave Signs $11 Billion Compute Deal With OpenAI", "tech/hyperscalers"),
    ("Vertiv Expands Liquid Cooling Capacity for AI Workloads", "tech/dc_infrastructure"),
    ("Equinix Raises Full-Year Outlook", "tech/data_centers"),
    ("Dow Inc Cuts Dividend as Chemical Demand Weakens", "materials/chemicals"),
    ("Nucor Reports Record Steel Shipments", "materials/steel_aluminum"),
    ("Vulcan Materials Raises Prices on Aggregates", "materials/construction_materials"),
    ("CF Industries Sees Strong Nitrogen Fertilizer Demand", "materials/fertilizers"),
    ("Linde Signs Long-Term Industrial Gas Supply Agreement", "materials/industrial_gases"),
    ("GE Vernova Gas Turbine Backlog Swells on Data Center Orders", "industrials/electrical_equipment"),
    ("Quanta Services Wins Major Transmission EPC Contract", "industrials/engineering_construction"),
    ("Lockheed Martin Awarded $2 Billion Missile Contract", "industrials/aerospace_defense"),
    ("Union Pacific Freight Volumes Rise", "industrials/transportation"),
    ("Trane Technologies Sees Data Center Chiller Orders Double", "industrials/building_hvac"),
    ("Caterpillar Raises Outlook on Power Generation Demand", "industrials/machinery"),
]
for title, want in cases:
    check(want in tag(title)[1], f"sector: {title[:60]} -> {want}")

# ── Regulatory topic ──
reg = [
    ("FERC Approves PJM Proposal to Speed Interconnection of New Generation", "regulatory/federal"),
    ("PJM Capacity Auction Clears at Record Price Cap", "regulatory/iso_rto"),
    ("Virginia Regulators Approve Dominion Rate Increase With 9.7% Return on Equity", "regulatory/rate_cases"),
    ("AEP Ohio Large Load Tariff for Data Centers Approved", "regulatory/large_load"),
    ("Georgia Power Files Integrated Resource Plan Adding 8 GW", "regulatory/planning"),
    ("PG&E Wildfire Mitigation Plan Approved by CPUC", "regulatory/wildfire_storm"),
    ("Treasury Issues Guidance on 45Y and 48E Foreign Entity of Concern Rules", "regulatory/tax_credits"),
    ("President Signs Executive Order on Grid Reliability", "regulatory/legislation"),
    ("DOE Issues 202(c) Emergency Order to Keep Coal Plant Running", "regulatory/federal"),
]
for title, want in reg:
    s = tag(title)
    check("regulatory" in s[2] and want in s[3], f"topic: {title[:60]} -> {want}")

# ── Things that must NOT pick up the new sectors (would flood broad wires) ──
noise = [
    "Acme Foods Opens New Manufacturing Plant in Ohio",
    "Local Bakery Expands Supply Chain Partnerships",
    "Portfolio Manager Joins Wealth Firm",
    "Company Publishes Annual Report",
    "Aircraft Carrier Returns to Port",          # 'port of' not matched, 'carrier' not a company
    "Ryder Cup Tickets Go on Sale",
    "John Doe Named Head Coach",
    "New Concrete Steps Toward Peace Talks",
    "Leonardo DiCaprio Film Premieres",
    "Coherent Strategy Needed, Says Analyst",
    "Graco Recalls Infant Car Seats",
    "Arm Wrestling Championship Returns",
    "Transformers Movie Breaks Box Office Record",
]
for t in noise:
    s = tag(t)
    new = {x for x in s[1] if x.split("/")[0] in ("tech", "materials", "industrials")}
    check(not new, f"no new-sector false positive: {t} {sorted(new) if new else ''}")

# ── SEC full-text search parser (mocked network) ──
sample = {"hits": {"hits": [
    {"_id": "0001130310-26-000123:d1ex991.htm", "_source": {
        "ciks": ["0001130310"], "display_names": ["CENTERPOINT ENERGY INC  (CNP)  (CIK 0001130310)"],
        "file_date": "2026-12-17", "form": "8-K", "adsh": "0001130310-26-000123", "sics": ["4911"],
        "items": ["7.01", "9.01"]}},
    {"_id": "0001130310-26-000123:d1ex992.htm", "_source": {   # second exhibit, same filing
        "ciks": ["0001130310"], "display_names": ["CENTERPOINT ENERGY INC  (CNP)  (CIK 0001130310)"],
        "file_date": "2026-12-17", "form": "8-K", "adsh": "0001130310-26-000123", "sics": ["4911"],
        "items": ["7.01", "9.01"]}},
    {"_id": "0000999999-26-000001:x.htm", "_source": {            # not a utility -> dropped by SIC filter
        "ciks": ["0000999999"], "display_names": ["SOME BANK CORP  (SBC)  (CIK 0000999999)"],
        "file_date": "2026-12-17", "form": "8-K", "adsh": "0000999999-26-000001", "sics": ["6022"],
        "items": ["8.01"]}},
]}}
calls = []
real_http = fetch.http_get
real_sleep = fetch.time.sleep
fetch.http_get = lambda url, timeout, headers=None: (calls.append((url, headers)), json.dumps(sample).encode())[1]
fetch.time.sleep = lambda s: None
try:
    items = fetch.fetch_sec_fulltext({"name": "SEC EDGAR", "queries": ["rate case", "base rates"],
                                      "sic_prefixes": ["49"]}, {"sec_user_agent": "Test test@example.com"})
finally:
    fetch.http_get = real_http
    fetch.time.sleep = real_sleep
check(len(items) == 1, "SEC: one item per filing, non-utility filtered out")
it = items[0]
print("   ", it["title"])
check(it["title"].startswith("Centerpoint Energy Inc (CNP) files 8-K (Reg FD Disclosure)"), "SEC: readable title")
check('"rate case"' in it["title"] and '"base rates"' in it["title"], "SEC: lists every matched phrase")
check(it["url"] == "https://www.sec.gov/Archives/edgar/data/1130310/000113031026000123/0001130310-26-000123-index.htm",
      "SEC: link to filing index")
check(calls and calls[0][1]["User-Agent"] == "Test test@example.com", "SEC: sends contact User-Agent")
check("%22rate+case%22" in calls[0][0] and "forms=8-K" in calls[0][0], "SEC: phrase quoted, 8-K form filter")

# ── FERC news page reader (html source, links only, dates from nearby text) ──
ferc_html = """<html><body><nav><a href="/news-events/news">News</a></nav>
<div class="views-row"><span>December 17, 2026</span>
  <h3><a href="/news-events/news/ferc-announces-technical-conference-regarding-market-barriers-hydropower">FERC Announces Technical Conference Regarding Market Barriers to Hydropower</a></h3></div>
<div class="views-row"><span>December 16, 2026</span>
  <h3><a href="/news-events/news/ferc-approves-pipeline-projects">FERC Approves Pipeline Projects to Boost Supply</a></h3></div>
</body></html>"""
with tempfile.TemporaryDirectory() as tmp:
    f = Path(tmp) / "ferc.html"
    f.write_text(ferc_html)
    src = next(s for s in yaml.safe_load(open(fetch.CONFIG / "sources.yaml"))["sources"] if s["id"] == "ferc_news")
    src = dict(src, url=f"file://{f}")
    got = fetch.fetch_html(src, {})
check(len(got) == 2, "FERC page: two releases, nav link ignored")
check(got[0]["url"].endswith("/news-events/news/ferc-announces-technical-conference-regarding-market-barriers-hydropower"),
      "FERC page: link kept")
check(got[0]["published"] is not None and got[0]["published"].date().isoformat() == "2026-12-17", "FERC page: date read")

# ── default_topic + new sectors through a full offline run ──
feed = """<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>
<item><title>Commission Meeting Summaries for December</title><link>https://example.gov/a</link>
<pubDate>Thu, 17 Dec 2026 15:00:00 GMT</pubDate></item>
<item><title>Nvidia and TSMC Expand Advanced Packaging Capacity</title><link>https://example.com/b</link>
<pubDate>Thu, 17 Dec 2026 15:00:00 GMT</pubDate></item>
<item><title>Celebrity Chef Opens Restaurant</title><link>https://example.com/c</link>
<pubDate>Thu, 17 Dec 2026 15:00:00 GMT</pubDate></item>
</channel></rss>"""
with tempfile.TemporaryDirectory() as tmp:
    fp = Path(tmp) / "feed.xml"
    fp.write_text(feed)
    SOURCES = {"sources": [
        {"id": "reg", "name": "FERC", "group": "Government & Regulators", "type": "rss", "url": f"file://{fp}",
         "require_match": False, "default_sector": "power/utilities", "default_topic": "regulatory/federal"},
        {"id": "wire", "name": "PR Newswire", "group": "Press Release Wire", "type": "rss", "url": f"file://{fp}",
         "require_match": True},
    ]}
    real_load = fetch.load_yaml
    fetch.load_yaml = lambda n: SOURCES if n == "sources.yaml" else real_load(n)
    fetch.utcnow = lambda: fetch.dt.datetime(2026, 12, 18, 13, 0, tzinfo=fetch.dt.timezone.utc)
    fetch.DATA = Path(tmp) / "data"
    fetch.main()
    data = json.loads((fetch.DATA / "headlines.json").read_text())
    by = {(i["source"], i["title"]): i for i in data["items"]}
    reg_item = by.get(("reg", "Commission Meeting Summaries for December"))
    check(bool(reg_item) and reg_item["topics"] == ["regulatory"] and "regulatory/federal" in reg_item["subtopics"],
          "default_topic: regulator item lands in Regulatory & Policy")
    titles = {i["title"] for i in data["items"]}
    check("Nvidia and TSMC Expand Advanced Packaging Capacity" in titles, "broad wire keeps a semis headline")
    check("Celebrity Chef Opens Restaurant" not in [i["title"] for i in data["items"] if i["source"] == "wire"],
          "broad wire still drops off-topic headlines")
    names = [s["name"] for s in data["taxonomy"]["sectors"]]
    check({"Tech, AI & Data Centers", "Materials & Chemicals", "Industrials"} <= set(names), "new sectors exported to the site")
    check("Regulatory & Policy" in [t["name"] for t in data["taxonomy"]["topics"]], "Regulatory topic exported to the site")

# ── Config sanity ──
srcs = yaml.safe_load(open(fetch.CONFIG / "sources.yaml"))["sources"]
tax = yaml.safe_load(open(fetch.CONFIG / "taxonomy.yaml"))
subs = {f"{s['id']}/{u['id']}" for s in tax["sectors"] for u in s["subsectors"]}
tops = {f"{t['id']}/{u['id']}" for t in tax["topics"] for u in t["subtopics"]}
bad = [s["id"] for s in srcs if s.get("default_sector") and s["default_sector"] not in subs]
check(not bad, f"every default_sector exists {bad}")
bad = [s["id"] for s in srcs if s.get("default_topic") and s["default_topic"] not in tops]
check(not bad, f"every default_topic exists {bad}")
comp = yaml.safe_load(open(fetch.CONFIG / "companies.yaml"))
bad = [k for k in comp if k not in subs]
check(not bad, f"every companies.yaml key is a real sub-sector {bad}")

print(f"\n{'ALL PASSED' if not failed else str(len(failed)) + ' FAILED'}")
sys.exit(1 if failed else 0)
