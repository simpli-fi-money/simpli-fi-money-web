#!/usr/bin/env python3
"""Static generator for the Simpli-FI Money public fund directory.

Reads the Mandate Desk fund index (read-only) and emits one page per fund plus a
directory index, in the site's brass-and-ledger design system.

DEFAULTS ARE SAFE:
  * every page ships <meta name="robots" content="noindex"> unless --index is passed
  * only records whose garrison_review_status is in the cleared set are emitted
    when --require-cleared is passed (use it once the human review lands)
  * nothing is written outside this directory

Usage:
    python3 build.py --state TX
    python3 build.py --state TX --min-confidence 0.85
    python3 build.py --state TX --index --require-cleared   # post-signoff only

Stdlib only. Python 3.9 compatible.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.expanduser(
    "~/Dev/_incoming/mandate-desk/research/fund-database-buildout/staging"
)
PLAN_INDEX = os.path.join(CORPUS, "master_plan_index.jsonl")
PROVIDER_EDGES = os.path.join(CORPUS, "provider_edge.jsonl")
CRM_PATH = os.path.join(HERE, "crm.jsonl")

CLEARED_STATUSES = {"cleared", "approved", "human_reviewed"}

# ---------------------------------------------------------------- product map

PRODUCTS = {
    "fiduciaryos": (
        "Board oversight, in one cockpit",
        "Allocation and fee analysis, findings tracking, and board-ready reporting "
        "for the trustees who oversee this fund.",
        "/products/fiduciaryos/",
    ),
    "pensionos": (
        "Administration and a member portal",
        "A transparency site, member portal, benefit estimates, and fund-admin "
        "workflows — priced for a fund this size.",
        "/products/pensionos/",
    ),
    "pay": (
        "Contributions, paid by bank",
        "Scan, pick an account, done. Free to the payer, with reconciliation "
        "export for the fund office.",
        "/products/pay/",
    ),
    "mandate-desk": (
        "Every fund this firm serves",
        "The full relationship graph, the document trail, and the rebid clock on "
        "every engagement.",
        "/products/mandate-desk/",
    ),
}

# Fund-type heuristics drive which single pointer a page carries.
TLFFRA_HINT = re.compile(r"\b(fire|firemen|firefighter)\b", re.I)
STATEWIDE_HINT = re.compile(r"\b(teacher|employees|state|county and district|municipal)\b", re.I)


def pick_product(rec: dict) -> str:
    """One pointer per page, chosen by what the reader is looking at."""
    name = normalize_name(rec.get("legal_name") or "")
    if rec.get("source_family") == "tx-prb-pilot" and TLFFRA_HINT.search(name):
        return "pensionos"          # small local fund — administration is the pain
    if STATEWIDE_HINT.search(name):
        return "fiduciaryos"        # large statewide — governance is the pain
    return "fiduciaryos"


# ---------------------------------------------------------------- io helpers

def read_jsonl(path: str) -> list:
    if not os.path.exists(path):
        return []
    out = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return out


def slugify(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")
    return s or "fund"


# Names arrive in two shapes: title case from the PRB pilot, ALL CAPS from the ASPP
# census. Normalise the shouty ones so a directory page doesn't look like a spreadsheet.
_LOWER_WORDS = {"of", "and", "the", "for", "at", "in", "on", "to", "a", "an"}
_KEEP_UPPER = {"TX", "US", "ISD", "MUD", "LP", "LLC", "PD", "FD", "EMS", "TMRS", "TCDRS"}


def normalize_name(name: str) -> str:
    if not name:
        return ""
    name = name.strip()
    letters = [c for c in name if c.isalpha()]
    # Leave mixed-case names exactly as filed — only rewrite the all-caps ones.
    if not letters or not all(c.isupper() for c in letters):
        return name
    out = []
    for i, word in enumerate(name.split()):
        bare = word.strip(".,()'")
        if bare in _KEEP_UPPER:
            out.append(word)
        elif bare.lower() in _LOWER_WORDS and i > 0:
            out.append(word.lower())
        else:
            out.append(word.capitalize())
    fixed = " ".join(out)
    # Restore possessives the naive capitalize() flattens: Firemen'S -> Firemen's
    return re.sub(r"'S\b", "'s", fixed)


def esc(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


# ---------------------------------------------------------------- templates

STYLE = """
:root{--bg:#fcfcfc;--surface:#f4f2ef;--ink:#241f1a;--muted:#5f574e;--faint:#7d7469;
--line:rgba(36,31,26,.14);--line-soft:rgba(36,31,26,.07);--brass:#9a6c2e;--brass-ink:#7d571f;
--ledger:#2f5d47;--shell:74rem}
@media(prefers-color-scheme:dark){:root{--bg:#15120f;--surface:#1e1a16;--ink:#ece7e0;
--muted:#b3a99c;--faint:#948a7d;--line:rgba(236,231,224,.14);--line-soft:rgba(236,231,224,.07);
--brass:#d3a05a;--brass-ink:#dfb072;--ledger:#7fb79a}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
font:400 17px/1.62 "Iowan Old Style",Georgia,serif;-webkit-font-smoothing:antialiased}
.shell{max-width:var(--shell);margin:0 auto;padding:0 clamp(1.1rem,4vw,2.5rem)}
header.site{border-bottom:1px solid var(--line);padding:1.1rem 0;margin-bottom:2.5rem}
header.site .shell{display:flex;justify-content:space-between;align-items:baseline;gap:1rem;flex-wrap:wrap}
.wordmark{font-weight:600;letter-spacing:.02em;text-decoration:none;color:var(--ink)}
.wordmark span{color:var(--brass)}
nav a{color:var(--muted);text-decoration:none;margin-left:1.3rem;font-size:.86rem;
letter-spacing:.07em;text-transform:uppercase}
nav a:hover{color:var(--brass-ink)}
h1{font-size:clamp(1.9rem,1.3rem+2.4vw,3rem);line-height:1.12;margin:.2em 0 .3em;font-weight:600}
h2{font-size:1.28rem;margin:2.4rem 0 .7rem;font-weight:600}
.eyebrow{font:600 .74rem/1.4 ui-sans-serif,system-ui;letter-spacing:.16em;
text-transform:uppercase;color:var(--brass);margin:0}
.lede{font-size:1.12rem;color:var(--muted);max-width:62ch}
.notice{border-left:3px solid var(--brass);background:var(--surface);padding:.8rem 1.1rem;
margin:1.6rem 0;font-size:.92rem;color:var(--muted)}
table{width:100%;border-collapse:collapse;margin:1.2rem 0;font-size:.95rem}
th,td{text-align:left;padding:.62rem .7rem;border-bottom:1px solid var(--line-soft);vertical-align:top}
th{font:600 .72rem/1.4 ui-sans-serif,system-ui;letter-spacing:.12em;text-transform:uppercase;
color:var(--faint);border-bottom:1px solid var(--line)}
td.k{color:var(--faint);width:34%;white-space:nowrap}
a{color:var(--brass-ink)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(19rem,1fr));gap:0;
border-top:1px solid var(--line)}
.row{padding:.95rem .2rem;border-bottom:1px solid var(--line-soft)}
.row a{text-decoration:none;color:var(--ink);font-weight:600;display:block}
.row a:hover{color:var(--brass-ink)}
.row small{display:block;color:var(--faint);font:400 .8rem/1.5 ui-sans-serif,system-ui;margin-top:.15rem}
.cta{border:1px solid var(--line);border-left:3px solid var(--ledger);background:var(--surface);
padding:1.15rem 1.3rem;margin:2.6rem 0 1rem;border-radius:2px}
.cta .eyebrow{color:var(--ledger)}
.cta p{margin:.35rem 0 .7rem;color:var(--muted);font-size:.97rem}
.cta a{font-weight:600;text-decoration:none;border-bottom:1px solid currentColor}
.prov{font:400 .8rem/1.6 ui-sans-serif,system-ui;color:var(--faint);
border-top:1px solid var(--line);margin-top:2.6rem;padding-top:1rem}
footer{margin:4rem 0 3rem;padding-top:1.2rem;border-top:1px solid var(--line);
font:400 .82rem/1.6 ui-sans-serif,system-ui;color:var(--faint)}
"""

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
{robots}
<style>{style}</style>
{jsonld}
</head>
<body>
<header class="site"><div class="shell">
  <a class="wordmark" href="/">Simpli-FI <span>Money</span></a>
  <nav>
    <a href="/directory/">Directory</a>
    <a href="/products/mandate-desk/">Mandate Desk</a>
    <a href="/products/fiduciaryos/">FiduciaryOS</a>
    <a href="/products/pensionos/">PensionOS</a>
  </nav>
</div></header>
<main class="shell">
{body}
</main>
<footer class="shell">
  <p>Compiled from public records. Simpli-FI Money is a division of Simpli-FI OS LLC.
  This directory is informational and is not investment, legal, or actuarial advice.</p>
</footer>
</body>
</html>
"""


def robots_tag(index: bool) -> str:
    if index:
        return '<meta name="robots" content="index,follow">'
    return '<meta name="robots" content="noindex,nofollow">'


def fund_jsonld(rec: dict, url: str) -> str:
    data = {
        "@context": "https://schema.org",
        "@type": "GovernmentOrganization",
        "name": rec.get("legal_name"),
        "url": url,
        "areaServed": {"@type": "State", "name": rec.get("state")},
        "subjectOf": {
            "@type": "Dataset",
            "name": "Simpli-FI Money public pension directory",
            "creator": {"@type": "Organization", "name": "Simpli-FI OS LLC"},
            "isBasedOn": rec.get("source_url"),
            "dateModified": (rec.get("retrieved_at") or "")[:10],
            "license": "https://creativecommons.org/publicdomain/mark/1.0/",
        },
    }
    return '<script type="application/ld+json">%s</script>' % json.dumps(data)


def build_fund_page(rec: dict, index: bool) -> str:
    name = normalize_name(rec.get("legal_name") or rec.get("plan_id"))
    slug = slugify(name)
    url = "https://simpli-fi-money.com/directory/%s/" % slug
    retrieved = (rec.get("retrieved_at") or "")[:10]
    conf = rec.get("overall_record_confidence_score")

    rows = [
        ("Legal name", esc(name)),
        ("Jurisdiction", esc(rec.get("state") or "—")),
        ("Universe", esc((rec.get("universe") or "").replace("_", " ") or "—")),
        ("Record identifier", "<code>%s</code>" % esc(rec.get("plan_id"))),
        ("Source", '<a href="%s" rel="nofollow noopener">%s</a>'
            % (esc(rec.get("source_url")), esc(rec.get("source_label") or "public filing"))),
        ("Retrieved", esc(retrieved or "—")),
        ("Record confidence", esc(conf if conf is not None else "—")),
    ]
    table = "\n".join(
        '<tr><td class="k">%s</td><td>%s</td></tr>' % (k, v) for k, v in rows
    )

    key = pick_product(rec)
    p_title, p_body, p_href = PRODUCTS[key]

    body = """
<p class="eyebrow">Public pension directory &middot; {state}</p>
<h1>{name}</h1>
<p class="lede">A distillation of what the public record shows about this retirement
system, with the source and the date it was retrieved.</p>

<h2>Record</h2>
<table><tbody>
{table}
</tbody></table>

<div class="cta">
  <p class="eyebrow">{p_title}</p>
  <p>{p_body}</p>
  <a href="{p_href}">See how it works &rarr;</a>
</div>

<p class="prov">This page is a distillation. It reproduces identifying information from
public filings and does not rank, score, rate, or recommend this system or any firm that
serves it. Deeper analysis &mdash; service relationships, engagement history, and document
trails &mdash; lives in <a href="/products/mandate-desk/">Mandate Desk</a>.
Retrieved {retrieved}. <a href="/directory/">Back to the directory</a>.</p>
""".format(
        state=esc(rec.get("state") or ""), name=esc(name), table=table,
        p_title=esc(p_title), p_body=esc(p_body), p_href=p_href,
        retrieved=esc(retrieved or "an undated capture"),
    )

    return PAGE.format(
        title=esc("%s — Simpli-FI Money" % name),
        desc=esc("%s: jurisdiction, public record source, and retrieval date, "
                 "compiled from public filings." % name),
        robots=robots_tag(index), style=STYLE,
        jsonld=fund_jsonld(rec, url), body=body,
    )


def build_index_page(recs: list, state: str, index: bool) -> str:
    rows = []
    for r in sorted(recs, key=lambda x: normalize_name(x.get("legal_name") or "").lower()):
        name = normalize_name(r.get("legal_name") or r.get("plan_id"))
        conf = r.get("overall_record_confidence_score")
        rows.append(
            '<div class="row"><a href="./%s/">%s</a>'
            "<small>%s &middot; confidence %s &middot; retrieved %s</small></div>"
            % (slugify(name), esc(name), esc(r.get("state") or ""),
               esc(conf if conf is not None else "—"),
               esc((r.get("retrieved_at") or "")[:10] or "—"))
        )

    body = """
<p class="eyebrow">Public pension directory</p>
<h1>{state} public retirement systems</h1>
<p class="lede">{n} systems, compiled from public filings. Each entry shows the source
document and the date it was retrieved. Nothing here is ranked, scored, or recommended.</p>

<div class="notice"><strong>How to read this.</strong> These are distillations of the
public record &mdash; enough to confirm identity, jurisdiction, and provenance. Service
relationships, engagement history, and document trails live in
<a href="/products/mandate-desk/">Mandate Desk</a>.</div>

<h2>Systems</h2>
<div class="grid">{rows}</div>

<p class="prov">Compiled {built}. Sources are linked on each entry.
Corrections: <a href="mailto:hunter.lott@simpli-fi-money.com">hunter.lott@simpli-fi-money.com</a>.</p>
""".format(state=esc(state), n=len(recs), rows="\n".join(rows), built=date.today().isoformat())

    return PAGE.format(
        title=esc("%s public retirement systems — Simpli-FI Money directory" % state),
        desc=esc("A directory of %d %s public retirement systems compiled from public "
                 "filings, with sources and retrieval dates." % (len(recs), state)),
        robots=robots_tag(index), style=STYLE, jsonld="", body=body,
    )


# ---------------------------------------------------------------- crm sidecar

def sync_crm(recs: list) -> tuple:
    """Add a lead row per fund. Never overwrite a stage, note, or action already set."""
    existing = {r.get("entity_id"): r for r in read_jsonl(CRM_PATH)}
    added = 0
    for r in recs:
        eid = r.get("plan_id")
        if eid in existing:
            continue
        name = normalize_name(r.get("legal_name") or eid)
        existing[eid] = {
            "entity_id": eid,
            "entity_type": "fund",
            "name": name,
            "state": r.get("state"),
            "slug": slugify(name),
            "stage": "lead",
            "weight": 10,
            "owner": "hunter",
            "products": ["fiduciaryos", "pensionos", "pay"],
            "last_touch": None,
            "next_action": None,
            "event_met": None,
            "notes": "",
        }
        added += 1
    with open(CRM_PATH, "w", encoding="utf-8") as fh:
        for eid in sorted(existing):
            fh.write(json.dumps(existing[eid], ensure_ascii=False) + "\n")
    return added, len(existing)


# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", default="TX", help="two-letter state filter (default TX)")
    ap.add_argument("--min-confidence", type=float, default=0.0,
                    help="drop records below this overall confidence score")
    ap.add_argument("--index", action="store_true",
                    help="emit index,follow instead of noindex. POST-SIGNOFF ONLY.")
    ap.add_argument("--require-cleared", action="store_true",
                    help="only emit records whose garrison_review_status is cleared")
    args = ap.parse_args()

    if not os.path.exists(PLAN_INDEX):
        print("ERROR: corpus not found at %s" % PLAN_INDEX, file=sys.stderr)
        print("The Mandate Desk corpus must be present to build.", file=sys.stderr)
        return 1

    recs = [r for r in read_jsonl(PLAN_INDEX) if r.get("state") == args.state]
    total = len(recs)

    if args.min_confidence > 0:
        recs = [r for r in recs
                if (r.get("overall_record_confidence_score") or 0) >= args.min_confidence]

    held = 0
    if args.require_cleared:
        before = len(recs)
        recs = [r for r in recs if r.get("garrison_review_status") in CLEARED_STATUSES]
        held = before - len(recs)

    if not recs:
        print("No records to build for state=%s." % args.state)
        if held:
            print("  %d record(s) held: garrison_review_status is not cleared." % held)
        return 1

    for r in recs:
        name = normalize_name(r.get("legal_name") or r.get("plan_id"))
        d = os.path.join(HERE, slugify(name))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(build_fund_page(r, args.index))

    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(build_index_page(recs, args.state, args.index))

    added, crm_total = sync_crm(recs)

    print("Built %d/%d %s fund pages + directory index" % (len(recs), total, args.state))
    print("CRM: %d new lead rows (%d total) -> %s"
          % (added, crm_total, os.path.relpath(CRM_PATH, HERE)))
    if held:
        print("HELD: %d record(s) not yet cleared for publication." % held)
    if args.index:
        print("\n  !! INDEXABLE BUILD. These pages invite search and answer engines.")
        print("     Confirm the human review cleared publication before deploying.")
    else:
        print("\n  Safe build: every page carries noindex,nofollow.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
