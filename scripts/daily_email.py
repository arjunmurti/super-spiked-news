#!/usr/bin/env python3
"""Daily email: every headline from the last 24 hours, grouped by sector and sub-sector.

Run by .github/workflows/daily-email.yml each morning. Reads data/headlines.json (restored from the
`data` branch) and sends one HTML email through an SMTP account (Gmail by default).

Settings (config/settings.yaml → daily_email):
  hours                 look-back window (default 24)
  max_per_subsector     headlines listed per sub-sector before "+N more on the site" (default 15)
  exclude_topics        topic ids left out, e.g. [commentary] drops "stocks to buy" pieces
  company_news_only     true = only company releases and articles naming a company

Secrets (repository Settings → Secrets and variables → Actions):
  EMAIL_USER       the sending account, e.g. yourname@gmail.com
  EMAIL_PASSWORD   for Gmail: a 16-character App Password (not your normal password)
  EMAIL_TO         where to send it; several addresses separated by commas
  EMAIL_SMTP_HOST  optional, default smtp.gmail.com (port 465)

Test without sending:  python scripts/daily_email.py --dry-run --out preview.html
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import smtplib
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
ET = ZoneInfo("America/New_York")
TOPIC_LABELS = {"ma": "M&A", "capital_markets": "Capital Markets", "earnings": "Earnings",
                "bankruptcy": "Bankruptcy", "regulatory": "Regulatory", "climate": "Climate"}
SECTOR_COLORS = {"oil_gas": "#b8630b", "power": "#1f6feb", "mining": "#7a4fd0", "transition": "#1a8a5a",
                 "investors": "#a1186b", "tech": "#0e7490", "materials": "#9a3412", "industrials": "#475569"}


def should_send_now(now_utc: dt.datetime, trigger: str) -> bool:
    """GitHub schedules run in UTC, so 5:40 AM Eastern is 09:40 UTC in summer and 10:40 UTC in winter.
    The workflow has one schedule for each; only the one matching today's offset sends. Starting at
    5:40 leaves room for GitHub's occasional delays and still lands well before 7:00."""
    if not trigger:                       # manual run from the Actions tab: always send
        return True
    dst = bool(now_utc.astimezone(ET).dst())
    try:
        hour = int(trigger.split()[1])
    except (IndexError, ValueError):
        return True
    return (hour == 9 and dst) or (hour == 10 and not dst)   # both are 5:40 AM Eastern


def esc(s) -> str:
    return html.escape(str(s or ""), quote=True)


def build(data: dict, now: dt.datetime, cfg: dict, site_url: str):
    hours = cfg.get("hours", 24)
    cap = cfg.get("max_per_subsector", 15)
    skip_topics = set(cfg.get("exclude_topics") or [])
    company_only = cfg.get("company_news_only", False)
    since = now - dt.timedelta(hours=hours)

    tax = data["taxonomy"]
    sec_names = {s["id"]: s["name"] for s in tax["sectors"]}
    sub_names = {u["id"]: u["name"] for s in tax["sectors"] for u in s["subsectors"]}
    order = [u["id"] for s in tax["sectors"] for u in s["subsectors"]]

    groups: dict[str, dict[str, list]] = {}
    total = 0
    for it in data["items"]:
        try:
            pub = dt.datetime.strptime(it["published"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        except Exception:
            continue
        if pub < since or pub > now + dt.timedelta(hours=1):
            continue
        if skip_topics and set(it.get("topics") or []) & skip_topics:
            continue
        if company_only and not it.get("company"):
            continue
        subs = it.get("subsectors") or []
        if not subs:
            continue
        sub = subs[0]                      # each headline listed once, under its main sub-sector
        sec = sub.split("/")[0]
        groups.setdefault(sec, {}).setdefault(sub, []).append((pub, it))
        total += 1

    sec_order = [s["id"] for s in tax["sectors"] if s["id"] in groups]
    date_label = now.astimezone(ET).strftime("%A, %B %-d, %Y")

    # ── HTML (styles in a <style> block keeps the email small enough that Gmail won't clip it) ──
    h = [f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<style>
body{{margin:0;padding:0;background:#f6f5f1;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif;color:#1f2328}}
.w{{max-width:720px;margin:0 auto;padding:24px 20px}}
.hd{{border-bottom:3px solid #d4561c;padding-bottom:14px;margin-bottom:18px}}
.br{{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#d4561c;font-weight:700}}
.t{{font-size:24px;font-weight:700;margin:4px 0 2px}}
.m{{font-size:13px;color:#59636e}}
.ix{{background:#fff;border:1px solid #e4e2dc;border-radius:8px;padding:12px 16px;margin-bottom:22px;font-size:13px;line-height:1.9}}
.ix a{{color:#1f2328;text-decoration:none;white-space:nowrap;margin-right:14px;display:inline-block}}
.ix b{{color:#59636e;font-weight:600}}
.sec{{margin:28px 0 6px;font-size:18px;font-weight:700;padding-left:10px;border-left:5px solid #999}}
.sub{{margin:16px 0 6px;font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#59636e}}
.lst{{background:#fff;border:1px solid #e4e2dc;border-radius:8px;padding:2px 14px;margin:0 0 6px}}
.it{{padding:8px 0;border-bottom:1px solid #eeece6}}.it:last-child{{border-bottom:0}}
.it a{{color:#1f2328;text-decoration:none;font-size:14px;font-weight:600;line-height:1.35}}
.mt{{font-size:12px;color:#6b7280;margin-top:2px}}
.tg{{display:inline-block;font-size:11px;font-weight:600;color:#7e22ce;margin-left:6px}}
.more{{font-size:13px;margin:2px 0 8px}}.more a{{color:#d4561c}}
.ft{{margin-top:30px;padding-top:12px;border-top:1px solid #e4e2dc;font-size:12px;color:#6b7280}}
.ft a{{color:#d4561c}}
</style></head><body><div class="w">
<div class="hd"><div class="br">Super-Spiked News Signal</div>
<div class="t">Daily Brief</div>
<div class="m">{esc(date_label)} · {total} headlines from the last {hours} hours · <a href="{esc(site_url)}" style="color:#d4561c">Open the live site</a></div></div>"""]

    if not total:
        h.append('<p class="m">No headlines in the last 24 hours. The collector may not have run; check the Actions tab.</p>')
    else:
        h.append('<div class="ix">')
        for sec in sec_order:
            n = sum(len(v) for v in groups[sec].values())
            h.append(f'<a href="#{sec}">{esc(sec_names.get(sec, sec))}&nbsp;<b>{n}</b></a> ')
        h.append("</div>")

    text = [f"SUPER-SPIKED NEWS SIGNAL · DAILY BRIEF\n{date_label} · {total} headlines\n{site_url}\n"]
    for sec in sec_order:
        color = SECTOR_COLORS.get(sec, "#6b7280")
        n = sum(len(v) for v in groups[sec].values())
        h.append(f'<div class="sec" id="{sec}" style="border-left-color:{color}">{esc(sec_names.get(sec, sec))} '
                 f'<span style="font-weight:400;color:#6b7280;font-size:14px">{n}</span></div>')
        text.append(f"\n=== {sec_names.get(sec, sec).upper()} ({n}) ===")
        for sub in sorted(groups[sec], key=lambda s: order.index(s) if s in order else 999):
            rows = sorted(groups[sec][sub], key=lambda x: x[0], reverse=True)
            h.append(f'<div class="sub">{esc(sub_names.get(sub, sub))} · {len(rows)}</div>')
            text.append(f"\n-- {sub_names.get(sub, sub)} --")
            h.append('<div class="lst">')
            for pub, it in rows[:cap]:
                loc = pub.astimezone(ET)
                when = loc.strftime("%-I:%M %p").lower()
                if loc.date() != now.astimezone(ET).date():
                    when = loc.strftime("%a ") + when      # e.g. "Fri 9:50 pm" for yesterday evening
                tags = "".join(f'<span class="tg">{esc(TOPIC_LABELS[t])}</span>'
                               for t in it.get("topics") or [] if t in TOPIC_LABELS)
                h.append(f'<div class="it"><a href="{esc(it["url"])}">{esc(it["title"])}</a>'
                         f'<div class="mt">{esc(it.get("publisher"))} · {when} ET{tags}</div></div>')
                text.append(f"• {it['title']} ({it.get('publisher')}, {when} ET)\n  {it['url']}")
            h.append("</div>")
            if len(rows) > cap:
                h.append(f'<div class="more"><a href="{esc(site_url)}">+{len(rows) - cap} more on the site</a></div>')
                text.append(f"  +{len(rows) - cap} more on the site")
    h.append(f'<div class="ft">Sent automatically each morning by your Super-Spiked News Signal site. '
             f'Change what is included under <code>daily_email</code> in config/settings.yaml. '
             f'<a href="{esc(site_url)}">Open the live site</a></div></div></body></html>')
    subject = f"Super-Spiked Daily Brief · {now.astimezone(ET).strftime('%a %b %-d')} · {total} headlines"
    return subject, "".join(h), "\n".join(text), total


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="build the email but do not send it")
    ap.add_argument("--out", help="also write the HTML to this file")
    ap.add_argument("--data", default=str(ROOT / "data" / "headlines.json"))
    args = ap.parse_args()

    now = dt.datetime.now(dt.timezone.utc)
    trigger = os.environ.get("TRIGGER_SCHEDULE", "")
    if not args.dry_run and not should_send_now(now, trigger):
        print(f"Not the right schedule for today's daylight-saving offset ({trigger}); skipping.")
        return 0

    settings = yaml.safe_load((ROOT / "config" / "settings.yaml").read_text()) or {}
    cfg = settings.get("daily_email") or {}
    data = json.loads(Path(args.data).read_text(encoding="utf-8"))
    repo = os.environ.get("GITHUB_REPOSITORY", "owner/repo")
    owner, name = repo.split("/", 1)
    site_url = cfg.get("site_url") or f"https://{owner.lower()}.github.io/{name}/#d=1d"

    subject, body_html, body_text, total = build(data, now, cfg, site_url)
    print(f"{subject} · {len(body_html.encode()) // 1024} KB")
    if args.out:
        Path(args.out).write_text(body_html, encoding="utf-8")
    if args.dry_run:
        return 0

    user, pwd, to = os.environ.get("EMAIL_USER"), os.environ.get("EMAIL_PASSWORD"), os.environ.get("EMAIL_TO")
    if not (user and pwd and to):
        print("Missing EMAIL_USER / EMAIL_PASSWORD / EMAIL_TO secrets — see the top of scripts/daily_email.py.")
        return 1
    recipients = [a.strip() for a in to.split(",") if a.strip()]
    msg = MIMEMultipart("alternative")
    msg["Subject"], msg["From"], msg["To"] = subject, f"Super-Spiked News Signal <{user}>", ", ".join(recipients)
    msg.attach(MIMEText(body_text, "plain", "utf-8"))
    msg.attach(MIMEText(body_html, "html", "utf-8"))
    host = os.environ.get("EMAIL_SMTP_HOST") or "smtp.gmail.com"
    port = int(os.environ.get("EMAIL_SMTP_PORT") or 465)
    with smtplib.SMTP_SSL(host, port, timeout=60) as s:
        s.login(user, pwd)
        s.sendmail(user, recipients, msg.as_string())
    print(f"Sent to {', '.join(recipients)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
