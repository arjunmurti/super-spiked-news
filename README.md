# Super-Spiked News Signal

A free, self-running headline feed covering **energy** (oil & gas, power & utilities, mining & metals, energy transition), **tech / AI & data centers**, **materials & chemicals**, **industrials**, and **regulatory & policy** news (FERC, NERC, DOE, EPA, Treasury/IRS, Congress and the White House, ISO/RTOs, state PUCs, and utility 8-Ks).

It collects from press-release wires, regulators and grid operators, trade press and major outlets (Reuters, Bloomberg, WSJ, FT, NYT and more). Each headline is tagged by **sector**, **sub-sector** and **topic** (M&A, Capital Markets, Earnings, Regulatory & Policy, …), and everything is shown on a website that works on phones and desktops.

Built on a colleague's open *News Signal · Energy* project, extended with new sectors and sources.

It runs entirely on free GitHub features:

| Piece | What it does | Cost |
|---|---|---|
| **GitHub Actions** (scheduled workflow) | Collects headlines every 15 minutes | Free and unlimited for public repositories |
| **GitHub Pages** | Hosts the website at `https://<you>.github.io/<repo>/` | Free |
| **`data` branch** | Stores the last 30 days of headlines as one JSON file, overwritten on every run so the repo never grows | Free |

No servers, databases, API keys or paid tiers are needed.

---

## Setup (about 15 minutes, no coding)

### 1. Create a GitHub account (skip if you have one)
1. Go to **github.com** → **Sign up**. Use any email; pick a username (it becomes part of your site address, e.g. `arjun-ss` → `arjun-ss.github.io`).
2. Verify your email. The **Free** plan is all you need.

### 2. Create the repository
1. Top-right **+** → **New repository**.
2. Name it `super-spiked-news` (or anything you like). Set it to **Public**. The repo has to be public: Actions minutes are unlimited for public repos, and Pages on a private repo requires a paid plan. *Only the code and public headlines are visible, nothing private.*
3. Leave every other box unticked → **Create repository**.

### 3. Upload the files
The easiest way is **GitHub Desktop** (desktop.github.com), because the browser uploader can skip the hidden `.github` folder that holds the schedule:
1. Install GitHub Desktop and sign in.
2. **File → Clone repository** → pick `super-spiked-news` → choose a folder on your computer.
3. Unzip this package and copy **everything inside it**, including the `.github` folder, into that folder. On a Mac, press ⌘⇧. in Finder to show hidden folders. On Windows, use View → Show → Hidden items.
4. In GitHub Desktop, type a summary such as "First version", then click **Commit to main** → **Push origin**.

*Browser-only alternative:* in the empty repo click **uploading an existing file** and drag in all the files and folders. Then check that a `.github/workflows/collect.yml` file appears in the repo. If it is missing, use **Add file → Create new file**, type `.github/workflows/collect.yml` as the name, and paste in the contents of that file from the package.

### 4. Add your email for SEC filings
Open `config/settings.yaml` on github.com → ✏️ pencil → replace `your-email@example.com` in `sec_user_agent` with your own email → **Commit changes**. The SEC refuses automated requests that don't include a contact.

### 5. Turn on the website
**Settings → Pages → Build and deployment → Source: _GitHub Actions_.**

### 6. Run it once
**Actions** tab → if asked, click **"I understand my workflows, go ahead and enable them"** → *Collect headlines & publish site* → **Run workflow**. To fill the first 30 days, type `30d` in the *Backfill* box before clicking the green button.

After 2–3 minutes, open `https://<your-username>.github.io/super-spiked-news/`. The run summary also shows the link. After that it updates itself every 15 minutes.

**On your phone:** open the link, then use **Share → Add to Home Screen** (iPhone) or **⋮ → Add to Home screen** (Android). It opens full-screen like an app.

---

## What this version adds

| Area | What's covered | Where to edit |
|---|---|---|
| **Tech, AI & Data Centers** | Data centers, hyperscalers/cloud/AI labs, semiconductors, data-center power, cooling & networking | `taxonomy.yaml`, `companies.yaml` |
| **Materials & Chemicals** | Chemicals, industrial gases, fertilizers, steel & aluminum, cement & aggregates, packaging & paper | same |
| **Industrials** | Electrical equipment & grid hardware, machinery, aerospace & defense, engineering & construction, transportation, building products & HVAC | same |
| **Regulatory & Policy topic** | Federal agencies, legislation & executive orders, tax-credit guidance, ISO/RTO markets, rate cases & ROE, large-load / data-center tariffs, IRPs, wildfire & storm cost | `taxonomy.yaml` (topics) |
| **New sources** | Heatmap, Canary Media, E&E News, Latitude Media, POWER, RTO Insider, DCD, Data Center Frontier, SemiAnalysis, ICIS, C&EN, Fastmarkets/Argus, Manufacturing/Construction/Supply Chain Dive, FreightWaves, ENR, Defense News/Breaking Defense/Aviation Week | `sources.yaml` (bottom section) |
| **Regulators** | FERC (news page + Federal Register rules), NERC, DOE (newsroom, LPO, 202(c)), EPA (news + rules), Treasury/IRS guidance, White House presidential actions, enacted public laws | `sources.yaml` |
| **ISO/RTOs** | PJM Inside Lines, ISO-NE Newswire, ERCOT/CAISO/MISO/SPP/NYISO sites and news searches | `sources.yaml` |
| **State PUCs** | VA, NJ, PA, OH, IL, IN, MI, WI, MN, TX, CA, AZ, CO, OR, GA, NC, FL commission searches, plus rate-case, large-load tariff, IRP, wildfire/storm and state-legislation searches | `sources.yaml` |
| **Company-level** | SEC EDGAR full-text search of utility 8-Ks (SIC 49xx) mentioning rate cases, ROE, IRPs, large load, wildfire, storm cost, FERC or the PUC; utility earnings-call transcripts and coverage of regulatory commentary from those calls | `sources.yaml` |

Every headline from a regulator, ISO or PUC source is tagged **Regulatory & Policy** even when no keyword matches (the `default_topic` setting on the source). Regulatory stories from ordinary outlets are picked up by the topic's keywords.

**Limits worth knowing**
- Most state commissions and several ISOs publish no RSS, so they are covered through Google News searches. Commission dockets that never make the news won't appear.
- The SEC source finds 8-Ks whose text mentions the phrases above. It shows the filing and the matched phrases, not a summary of what the filing says.
- Earnings-call coverage surfaces transcripts and articles about regulatory remarks. It does not pull quotes out of the calls.
- Heatmap, FERC, DOE and a few others have no usable feed, so they are read from Google News or straight from their news pages. If a site redesigns its page, that source turns red in the **Sources** panel. Fix it in `sources.yaml` or switch it to a `google_news` query.

---

## Using the site

- **Date:** 24h · 3d · 7d · All · Custom range
- **Topic bar:** one tap for M&A, Capital Markets, Earnings or Other
- **Filters panel:** sector and sub-sector, topic and sub-topic (e.g. *Equity Raise*, *Debt Raise*, *Dividends & Buybacks*, *Guidance*), and source. The counts update as you filter.
- **Search:**
  - `lithium offtake`: every word must appear
  - `"senior notes"`: exact phrase
  - `-guidance`: exclude a word
  - `#lng`, `#nuclear`, `#equity`, `#ma`: match a tag
  - `$XOM` or `NYSE:XOM`: match a ticker
  - `@reuters`: match a source
- **Tap any tag** on a headline to filter by it.
- **Copy link to this view** shares the exact filters and search. They are saved in the URL.
- The status pill at the top right opens **Sources**, which shows whether each feed worked on the last run and how many headlines it added.

---

## Adding or changing sources

Edit `config/sources.yaml`. You can do this on github.com or in the GitHub mobile app: open the file, click the ✏️ pencil, then commit. The workflow reruns automatically.

```yaml
  - id: devon_ir                 # unique id
    name: Devon Energy           # shown as the source
    group: Company IR            # Press Release Wire | News Outlet | Company IR
    type: rss                    # rss | google_news | html | sec_fulltext
    url: https://.../rss         # the company's press-release RSS feed
    require_match: false         # false = keep every item; true = keep only items matching a covered sector
    default_topic: regulatory/federal   # optional: topic for items no topic keyword matches
    default_sector: oil_gas/upstream
```

- **Company IR pages:** most IR sites (Q4, Notified/GlobeNewswire, GCS) have an RSS link on the press-release page. Paste it as `type: rss`.
- **No RSS?** Use `type: google_news` with a query such as `site:investors.example.com` or `"Example Corp" announces`, or `type: html` with CSS selectors. There is an example at the bottom of the file.
- **Reuters and Business Wire** have no open public RSS, so they come through Google News searches pinned to their domains (`site:reuters.com …`). The links go through Google News to the original article.
- **Paywalls:** Bloomberg, WSJ, FT and NYT headlines link to the original article, so you need your own subscription to read the full story.

## Regional coverage

| Region | How it is covered |
|---|---|
| US | PR Newswire, Business Wire, GlobeNewswire, ACCESS Newswire; Reuters, Bloomberg, WSJ, FT, NYT, CNBC, Barron's, Forbes |
| Canada | Canada Newswire (newswire.ca), GlobeNewswire |
| UK & Europe | UK RNS via Investegate / LSE, Proactive Investors, Cision News, MFN (Nordics), Oslo NewsWeb |
| Asia-Pacific | ASX announcements via Market Index / Stockhead / Proactive AU, Nikkei Asia, Economic Times, Business Times, SCMP |
| Latin America | BNamericas, plus a Google News deals search |
| Middle East & Africa | Zawya, Mining Weekly / Engineering News, plus a Google News deals search |
| Global trade press | Mining Technology, International Mining, Utility Dive, Rigzone, Offshore Energy / Upstream / Energy Voice |

RNS, ASX and Nordic exchange filings have no free public feeds, so they come through Google News searches pinned to the sites that republish them. Regional searches run hourly (`interval_minutes: 60`) and secondary outlet searches every 30 minutes, to keep the number of Google News requests per run reasonable.

## Self-learning company watchlist

Headlines like "Advantage Announces Intention to Defease Convertible Debentures" contain no energy words. The collector now learns companies automatically:

1. When a press release is clearly energy or mining news (it came from an energy-category feed, or matched a sector rule), every company written as **"Name (EXCHANGE: TICKER)"** is remembered, e.g. "Advantage Energy Ltd. (TSX: AAV)" becomes *Advantage Energy* · *TSX:AAV*, tagged with the release's sub-sector.
2. If the headline starts with the company's first word plus a press-release verb ("Advantage Announces…"), that short name is learned too. It only ever matches at the start of a headline followed by such a verb, so "Competitive Advantage…" does not match.
3. Later headlines that name a learned company, short name or ticker are kept and tagged, even from Google News searches with no summary.

The list lives in `learned_companies.json` on the `data` branch, and you can view it at `https://<you>.github.io/<repo>/learned_companies.json`. The **Sources** panel shows how many companies are known, the most recently learned ones, and how many headlines were kept only because of learning. Companies not seen in energy releases for a year are forgotten (`learned_keep_days`). If the learner picks up a wrong name, add it to `learned_blocklist` in `config/settings.yaml`. `config/companies.yaml` stays as the hand-curated list and always takes priority.

## Tuning sectors, topics and companies

- `config/taxonomy.yaml`: keyword rules for every sector, sub-sector, topic and sub-topic. A trailing `*` matches word endings (`refiner*`). Use `exclude:` to block false hits (e.g. `data mining`).
- `config/companies.yaml`: a watchlist of about 490 energy and mining company names. Headlines like "ConocoPhillips Reports Q3 Results" contain no sector words, so this list is what tags and keeps them. **Add your coverage universe here.**
- `config/settings.yaml`: `retention_days` (default 30), the max stored headlines, and `exclude_patterns`, which filters out market-research spam such as "Market Size to Reach…, CAGR".

All stored headlines are re-tagged with the current rules on every run, so rule changes also apply to older items.

---

## How it works

```
every 15 min ─► GitHub Action
                 ├─ restore data/headlines.json from the `data` branch
                 ├─ scripts/fetch.py
                 │    fetch all enabled sources in parallel (one bad feed never stops the run)
                 │    clean + de-duplicate (same URL or same headline; direct feeds win over Google News)
                 │    tag sectors / sub-sectors / topics / tickers
                 │    drop items older than retention_days
                 ├─ force-push the JSON to the `data` branch (one commit, so no history build-up)
                 └─ deploy site/ + JSON to GitHub Pages
phone / browser ─► static site (site/index.html, app.js) loads headlines.json; filtering and search run in the browser
```

Storage stays small: 30 days is typically 2–8 MB of JSON, which GitHub Pages compresses to about a quarter of that for download.

## Free-tier notes

- **Unlimited Actions minutes** apply to public repos. Each run takes about 1–2 minutes.
- **Schedules can run late:** GitHub may start scheduled runs 5–15 minutes late when it is busy.
- **Inactive-repo pause:** GitHub pauses schedules in repos with no activity for 60 days. The last step of the workflow re-enables itself to prevent this. If GitHub ever emails you that the workflow was disabled, open the Actions tab and click **Enable workflow**.
- **Blocked feeds:** a few publishers occasionally block requests from cloud servers. If a feed stays red in the Sources panel, replace it with a `google_news` query for the same site.

## Test locally (optional)

```bash
pip install -r requirements.txt
python tests/test_fetch.py                 # offline test with sample feeds
python tests/test_additions.py             # offline tests for the new sectors, topic and sources
python scripts/fetch.py                    # real run → data/headlines.json
cp data/*.json site/ && python -m http.server -d site 8000   # open http://localhost:8000
```

## Files

```
.github/workflows/collect.yml   schedule, data storage, Pages deploy
config/sources.yaml             feeds (add sources here)
config/taxonomy.yaml            sector / topic keyword rules
config/companies.yaml           hand-curated company → sub-sector watchlist
config/settings.yaml            retention, limits, spam filters
scripts/fetch.py                collector + tagger
scripts/learning.py             self-learning company watchlist
site/                           the website (index.html, app.js, style.css, icons)
tests/                          offline tests + sample feeds
```
