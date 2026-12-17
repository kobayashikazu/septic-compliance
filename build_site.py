#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Septic Compliance Media — Static Site Generator (v3)
Reads septic-data.json and outputs static HTML into dist/ for Cloudflare Pages.
Zero external dependencies (Python 3 standard library only).
"""
import json
import os
import html
import re
from datetime import datetime, timedelta
from urllib.parse import urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "septic-data.json")
DIST_DIR = os.path.join(BASE_DIR, "dist")
SITE_URL = os.environ.get("SITE_URL", "https://septic-compliance.pages.dev").rstrip("/")
GUMROAD_A = os.environ.get("GUMROAD_A", "https://nightshade274.gumroad.com/l/50-StatePoint-of-SaleSepticInspectionMatrix")
GUMROAD_B = os.environ.get("GUMROAD_B", "https://nightshade274.gumroad.com/l/SepticFinancialAssistanceMatrix")
GUMROAD_BUNDLE = os.environ.get("GUMROAD_BUNDLE", "https://nightshade274.gumroad.com/l/SepticComplianceBundle")
CORRECTIONS_EMAIL = os.environ.get("CORRECTIONS_EMAIL", "corrections@example.com")

EPA_FAQ_URL = "https://www.epa.gov/septic/frequent-questions-septic-systems"
EPA_BUYER_GUIDE_URL = "https://www.epa.gov/sites/default/files/2017-08/documents/170803-homebuyerssepticguide_508c.pdf"

with open(DATA_PATH, "r", encoding="utf-8") as f:
    DATA = json.load(f)

META = DATA["meta"]
VERIFIED_ON = META["verifiedOn"]
_dt = datetime.strptime(VERIFIED_ON, "%Y-%m-%d")
NEXT_REVIEW = (_dt + timedelta(days=90)).strftime("%Y-%m-%d")
YEAR = VERIFIED_ON[:4]

INSPECTION = DATA["inspection"]
BY_CODE = {r["state"]: r for r in INSPECTION}
BY_SLUG = {}
for r in INSPECTION:
    slug = re.sub(r"[^a-z0-9]+", "-", r["stateName"].lower()).strip("-")
    r["slug"] = slug
    BY_SLUG[slug] = r

LENDERS = DATA["lenders"]
MYTHS = DATA["myths"]
LOCAL_OVERLAY = DATA["localOverlay"]
LOCAL_BY_CODE = {x["state"]: x for x in LOCAL_OVERLAY}
DISCLOSURE = DATA["disclosureForms"]
CONFLICTS = DATA["conflicts"]
CONFLICTS_BY_CODE = {}
for c in CONFLICTS:
    CONFLICTS_BY_CODE.setdefault(c["state"], []).append(c)
FINANCE = DATA["finance"]
CHANGELOG = META.get("changelog", [])

CONF_WARN = "Two sources disagree on this figure. Do not quote it in a transaction until you have called the authority named above."

ALL_URLS = []

def esc(s):
    return html.escape(str(s or ""), quote=True)

def write_file(rel_path, content):
    full = os.path.join(DIST_DIR, rel_path.lstrip("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)
    if rel_path.endswith("index.html"):
        url_path = "/" + rel_path[:-len("index.html")].lstrip("/")
        if url_path != "/" and not url_path.endswith("/"):
            url_path += "/"
        ALL_URLS.append(url_path)

def is_primary_url(url):
    host = (urlparse(url).hostname or "").lower()
    if host.endswith(".gov") or ".gov." in host or ".state." in host:
        return True
    for marker in ("leg.", "revisor.", "law.cornell.edu", "regulations.justia.com", "public.law"):
        if marker in host:
            return True
    return False

def split_sources(urls):
    prim = [u for u in urls if is_primary_url(u)]
    sec = [u for u in urls if not is_primary_url(u)]
    return prim, sec

def verification_label(grade, depth=None):
    if grade == "A":
        return "Statute / agency verified (A)"
    if grade == "B":
        return "Secondary compilation (B)"
    return "Provisional / conflict (C)"

def conf_badge(grade, short=False):
    lbl = f"Confidence {grade}" if short else verification_label(grade)
    return f'<span class="pill badge-{grade}">{esc(lbl)}</span>'

def authority_scope_label(cls):
    return {
        "STATEWIDE": "State statute / regulation",
        "EFFECTIVE_2027": "State regulation (effective 2027-02-01)",
        "CESSPOOL_ONLY": "State statute (cesspools only)",
        "LOCAL_OVERLAY": "Local ordinance (county / township)",
        "DISCLOSURE_ONLY": "State disclosure law (no state inspection mandate)",
        "NO_REQUIREMENT": "No state mandate (lender / contract driven)",
        "PROHIBITED": "State statute prohibiting local POS mandates",
    }.get(cls, "State / local rule")

CSS = """:root{--navy:#1F3350;--teal:#0E7C86;--ink:#0F172A;--mute:#64748B;--line:#E2E8F0;--bg:#F8FAFC;--amber:#B45309;--red:#991B1B;--green:#166534}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-size:15px;line-height:1.55}
a{color:var(--teal);text-decoration:none}
a:hover{text-decoration:underline}
.topbar{background:var(--navy);color:#fff;padding:12px 18px}
.topbar-in{max-width:940px;margin:0 auto;display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap}
.brand{color:#fff;font-weight:800;font-size:16px;letter-spacing:-.01em}
.brand:hover{text-decoration:none;opacity:.92}
.nav{display:flex;gap:14px;flex-wrap:wrap;font-size:13px}
.nav a{color:#E2E8F0;font-weight:600}
.nav a:hover{color:#fff}
.nav a.nav-cta{background:var(--teal);color:#fff;padding:4px 10px;border-radius:6px}
.wrap{max-width:760px;margin:0 auto;padding:24px 18px 60px}
.wrap.wide{max-width:920px}
.kicker{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--teal);font-weight:700}
h1{font-size:28px;line-height:1.2;margin:6px 0 10px;letter-spacing:-.02em;color:var(--ink)}
h2{font-size:19px;line-height:1.3;margin:28px 0 10px;padding-bottom:6px;border-bottom:1px solid var(--line);color:var(--navy)}
h3{font-size:15.5px;margin:18px 0 6px;color:var(--ink)}
.sub{color:var(--mute);font-size:14.5px;margin-bottom:16px}
.meta-line{font-size:12.5px;color:var(--mute);margin-bottom:18px}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:20px;margin-bottom:18px;box-shadow:0 1px 2px rgba(15,23,42,.05)}
.verdict{border-radius:10px;padding:22px;color:#fff;margin-bottom:18px}
.vl{font-size:11px;letter-spacing:.12em;text-transform:uppercase;opacity:.72;font-weight:700;margin-bottom:4px}
.v{font-size:56px;font-weight:800;letter-spacing:-.04em;line-height:1}
.vs{font-size:15px;opacity:.93;margin-top:6px}
table{width:100%;border-collapse:collapse;font-size:13.5px;margin:12px 0;background:#fff}
th{text-align:left;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);border-bottom:2px solid var(--line);padding:8px}
td{padding:8px;border-bottom:1px solid var(--line);vertical-align:top}
.sum-tbl th{width:175px;background:#F8FAFC;color:var(--mute);border-bottom:1px solid var(--line)}
.pill{display:inline-block;font-size:11px;font-weight:700;padding:2px 8px;border-radius:99px;white-space:nowrap}
.badge-A{background:#DCFCE7;color:#166534}
.badge-B{background:#FEF9C3;color:#713F12}
.badge-C{background:#FEE2E2;color:#991B1B}
.cite-box{background:#F8FAFC;border:1px solid var(--line);border-left:3px solid var(--navy);border-radius:6px;padding:12px 14px;font-size:13px;margin:12px 0}
.cite-box b{color:var(--navy)}
.warn{background:#FEF9C3;border:1px solid #FDE047;border-radius:8px;padding:12px 14px;font-size:13.5px;color:#713F12;margin:14px 0}
.warn-c{background:#FEE2E2;border:1px solid #FCA5A5;border-radius:8px;padding:12px 14px;font-size:13.5px;color:#991B1B;margin:14px 0}
.blue{background:#DBEAFE;border:1px solid #93C5FD;border-radius:8px;padding:12px 14px;font-size:13.5px;color:#1E3A8A;margin:14px 0}
.diligence{background:#F0FDF4;border:1px solid #BBF7D0;border-radius:8px;padding:14px 16px;font-size:13.5px;color:#14532D;margin:14px 0}
.cp{background:#fff;border:1px solid var(--line);border-left:4px solid var(--teal);border-radius:8px;padding:18px;margin:26px 0 18px;display:flex;gap:16px;align-items:center;justify-content:space-between;flex-wrap:wrap;box-shadow:0 1px 2px rgba(15,23,42,.05)}
.cp .t{font-size:15px;font-weight:700;color:var(--navy);margin-bottom:4px}
.cp .d{font-size:13px;color:var(--mute);max-width:500px}
.btn{display:inline-block;background:var(--teal);color:#fff;text-decoration:none;padding:10px 18px;border-radius:7px;font-weight:700;font-size:13.5px;white-space:nowrap}
.btn:hover{opacity:.92;text-decoration:none}
.bounty{background:#FFF7ED;border:1px solid #FDBA74;border-radius:8px;padding:14px 16px;font-size:13px;color:#7C2D12;margin:18px 0}
.bounty a{color:#9A3412;font-weight:700;text-decoration:underline}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px;margin:14px 0}
.grid-card{background:#fff;border:1px solid var(--line);border-radius:8px;padding:12px 14px;display:block;color:var(--ink)}
.grid-card:hover{border-color:var(--teal);text-decoration:none}
.pill-row{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}
.price-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;margin:18px 0}
.price-card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:18px;display:flex;flex-direction:column;justify-content:space-between}
.price-card.featured{border:2px solid var(--teal)}
.price-num{font-size:34px;font-weight:800;color:var(--navy);margin:6px 0}
blockquote{margin:14px 0;padding:10px 16px;border-left:3px solid var(--navy);background:#F1F5F9;font-size:14px;color:var(--ink)}
.faq-q{font-weight:700;margin:14px 0 4px;color:var(--navy)}
.faq-a{margin:0 0 12px}
.step-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
footer{border-top:1px solid var(--line);margin-top:36px;padding:20px 18px 40px;font-size:12.5px;color:var(--mute);background:#fff}
.footer-in{max-width:760px;margin:0 auto}
.footer-links{display:flex;gap:14px;flex-wrap:wrap;margin-bottom:10px}
@media(max-width:600px){h1{font-size:23px}.v{font-size:44px}.sum-tbl th{width:125px}}"""

CTA_HTML = """<div class="cp">
 <div>
  <div class="t">The 50-State Compliance Matrix &mdash; 10 sheets</div>
  <div class="d">Citation, trigger window, validity period, licence, filing deadline, fee, failure consequence, exemptions, disclosure form, and the eight conflicts we did not paper over.</div>
 </div>
 <a class="btn" href="/matrix/">See the matrix &rarr;</a>
</div>"""

BOUNTY_HTML = """<div class="bounty">
 <b>Found something wrong?</b>
 If you call the authority and our figure turns out to be off, tell us.
 We pay $20 &mdash; or a year of Pro &mdash; for a correction we can verify, and we publish the correction and the date on this page.
 <a href="/corrections/">Submit a correction &rarr;</a>
</div>"""

def schema_json(headline, url_path, faqs=None):
    graph = [
        {
            "@type": "Article",
            "headline": headline,
            "datePublished": VERIFIED_ON,
            "dateModified": VERIFIED_ON,
            "mainEntityOfPage": SITE_URL + url_path,
            "author": {"@type": "Organization", "name": "Septic Compliance"},
            "publisher": {"@type": "Organization", "name": "Septic Compliance"}
        }
    ]
    if faqs:
        graph.append({
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": a}
                } for q, a in faqs
            ]
        })
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)

def render_page(title, desc, url_path, body_html, wide=False, include_cta=True, faqs=None, extra_head="", extra_script=""):
    wrap_cls = "wrap wide" if wide else "wrap"
    cta_block = CTA_HTML if include_cta else ""
    ld = schema_json(title, url_path, faqs)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(SITE_URL + url_path)}">
<style>{CSS}</style>
{extra_head}
<script type="application/ld+json">{ld}</script>
</head>
<body>
<div class="topbar">
 <div class="topbar-in">
  <a class="brand" href="/">Septic Compliance</a>
  <nav class="nav" aria-label="Primary">
   <a href="/inspection/lookup/">50-State Lookup</a>
   <a href="/inspection/">All States</a>
   <a href="/inspection/who-can-inspect/">Who Can Inspect</a>
   <a href="/inspection/lender-overlay/">Lender Rules</a>
   <a href="/financial-assistance/">Grants &amp; Loans</a>
   <a class="nav-cta" href="/matrix/">Matrix ($79)</a>
  </nav>
 </div>
</div>
<main class="{wrap_cls}">
{body_html}
{cta_block}
{BOUNTY_HTML}
</main>
<footer>
 <div class="footer-in">
  <div class="footer-links">
   <a href="/about/">About</a>
   <a href="/methodology/">Methodology</a>
   <a href="/corrections/">Corrections Log</a>
   <a href="/matrix/">50-State Matrix ($79)</a>
   <a href="/financial-matrix/">Financial Matrix ($49)</a>
   <a href="/bundle/">Bundle ($99)</a>
  </div>
  <p>This is general information, not legal advice. Statutes, ordinances and county programmes change, and county programmes change faster than state ones. Confirm with the authority named on this page before you rely on it in a transaction. Page last verified <time datetime="{VERIFIED_ON}">{VERIFIED_ON}</time> &middot; Next review {NEXT_REVIEW}.</p>
 </div>
</footer>
{extra_script}
</body>
</html>"""

def verified_line():
    return f'<div class="meta-line">Verified <time datetime="{VERIFIED_ON}">{VERIFIED_ON}</time> &middot; Next review {NEXT_REVIEW}</div>'

def render_sources_section(urls, grade):
    prim, sec = split_sources(urls)
    out = [f'<p>{conf_badge(grade)} &mdash; {esc(META["confidenceScale"][grade])}</p>']
    if prim:
        out.append("<h3>Primary statutory &amp; agency sources</h3><ul>")
        for u in prim:
            out.append(f'<li><a href="{esc(u)}" rel="noopener noreferrer" target="_blank">{esc(u)}</a> (read {VERIFIED_ON})</li>')
        out.append("</ul>")
    if sec:
        out.append("<h3>Secondary &amp; practitioner references</h3><ul>")
        for u in sec:
            out.append(f'<li><a href="{esc(u)}" rel="noopener noreferrer" target="_blank">{esc(u)}</a> (read {VERIFIED_ON})</li>')
        out.append("</ul>")
    return "\n".join(out)

# ============================================================ 1. HOME PAGE
def build_home():
    by_cls = META["counts"]["byClass"]
    state_links = "".join(
        f'<a class="grid-card" href="/inspection/{r["slug"]}/">'
        f'<b>{esc(r["stateName"])}</b> <span style="color:var(--mute);font-size:12px">({r["state"]})</span>'
        f'<div class="pill-row">'
        f'<span class="pill" style="background:{r["color"]}22;color:{r["color"]}">{esc(r["classShort"])}</span>'
        f'{conf_badge(r["confidence"], short=True)}'
        f'</div></a>'
        for r in INSPECTION
    )
    body = f"""
<div class="kicker">Septic Compliance &middot; Point-of-Sale &amp; Funding Data</div>
<h1>Does selling a house require a septic inspection?</h1>
<div class="sub">50 states. Seven different answers. Fourteen of them verified against the regulation itself; thirty-six classified from secondary compilations and labeled clearly.</div>
{verified_line()}

<div class="card">
 <h2 style="margin-top:0">Start with the interactive transaction checklist</h2>
 <p>Choose your state, transaction type, and financing to separate <strong>state/local legal mandates</strong>, <strong>lender &amp; appraiser triggers</strong>, and <strong>optional buyer due diligence</strong>. No registration or email required.</p>
 <p><a class="btn" href="/inspection/lookup/">Open the 50-State Lookup Tool &rarr;</a></p>
</div>

<h2>Four states almost every published table gets wrong</h2>
<table>
 <thead><tr><th>State</th><th>What you will read elsewhere</th><th>What the statute actually says</th><th>Deep dive</th></tr></thead>
 <tbody>
  <tr><td><b>Florida</b></td><td>Listed as simply having no requirement.</td><td>Local governments are <b>prohibited</b> from mandating a point-of-sale inspection (<a href="https://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&amp;URL=0300-0399/0381/Sections/0381.0065.html" target="_blank" rel="noopener noreferrer">s.381.0065(4)(x) F.S.</a>, ch.2026-62).</td><td><a href="/inspection/florida-prohibited/">Read statute &rarr;</a></td></tr>
  <tr><td><b>Virginia</b></td><td>HB 2671 described as mandatory &ldquo;with no exceptions&rdquo;.</td><td>Sets a minimum standard only for inspections that are <b>requested</b>. Does not require anyone to request one.</td><td><a href="/inspection/virginia-hb2671/">Read statute &rarr;</a></td></tr>
  <tr><td><b>New Jersey</b></td><td>Filed as &ldquo;statewide mandatory&rdquo;.</td><td>No statewide mandate and <b>no inspector licence</b>. <a href="https://www.law.cornell.edu/regulations/new-jersey/N-J-A-C-7-9A-12-6" target="_blank" rel="noopener noreferrer">N.J.A.C. 7:9A-12.6</a> sets the protocol only; townships decide.</td><td><a href="/inspection/new-jersey-protocol/">Read protocol &rarr;</a></td></tr>
  <tr><td><b>Pennsylvania</b></td><td>Filed as &ldquo;statewide mandatory&rdquo;.</td><td>Act 537 is enforced township by township. No statewide trigger; local ordinances, appraisals, and contracts drive inspections.</td><td><a href="/inspection/pennsylvania-local/">Read Act 537 &rarr;</a></td></tr>
 </tbody>
</table>

<h2>Key compliance guides</h2>
<div class="grid">
 <a class="grid-card" href="/inspection/who-can-inspect/"><b>Who Can Inspect</b><br><span style="font-size:12.5px;color:var(--mute)">Where a home inspector's report is legally invalid.</span></a>
 <a class="grid-card" href="/inspection/how-long-valid/"><b>How Long Reports Stay Valid</b><br><span style="font-size:12.5px;color:var(--mute)">Validity windows from 12 months to 5 years.</span></a>
 <a class="grid-card" href="/inspection/lender-overlay/"><b>Lender &amp; Appraiser Rules</b><br><span style="font-size:12.5px;color:var(--mute)">FHA, VA, USDA, conventional, cash &amp; refinance &mdash; primary sources.</span></a>
 <a class="grid-card" href="/inspection/local-overlay/"><b>Local Overlay States</b><br><span style="font-size:12.5px;color:var(--mute)">12 states where counties or towns decide.</span></a>
 <a class="grid-card" href="/inspection/disclosure-forms/"><b>50-State Disclosure Forms</b><br><span style="font-size:12.5px;color:var(--mute)">Disclosure is not an inspection.</span></a>
 <a class="grid-card" href="/financial-assistance/apply-in-this-order/"><b>Grants &amp; Loans Order</b><br><span style="font-size:12.5px;color:var(--mute)">Do not call the contractor first.</span></a>
</div>

<h2>All 50 states &mdash; bucket &amp; verification level</h2>
<p>Statewide mandatory ({by_cls["STATEWIDE"]}) &middot; Effective 2027 ({by_cls["EFFECTIVE_2027"]}) &middot; Cesspool only ({by_cls["CESSPOOL_ONLY"]}) &middot; Local overlay ({by_cls["LOCAL_OVERLAY"]}) &middot; Disclosure only ({by_cls["DISCLOSURE_ONLY"]}) &middot; No requirement ({by_cls["NO_REQUIREMENT"]}) &middot; Prohibited ({by_cls["PROHIBITED"]}).</p>
<p style="font-size:13px;color:var(--mute)">{conf_badge("A")} = {META["counts"]["confidence"]["A"]} states &nbsp;&middot;&nbsp; {conf_badge("B")} = {META["counts"]["confidence"]["B"]} states &nbsp;&middot;&nbsp; {conf_badge("C")} = {META["counts"]["confidence"]["C"]} states. <a href="/methodology/">See grading methodology &rarr;</a></p>
<div class="grid">{state_links}</div>
"""
    write_file("index.html", render_page(
        "Septic Compliance — Does selling a house require a septic inspection?",
        "What the state actually requires, and who is allowed to certify it. 50 states classified, 14 verified against primary statutes. Verified " + VERIFIED_ON + ".",
        "/", body
    ))

# ============================================================ 2. INSPECTION HUB
def build_inspection_hub():
    rows = "".join(
        f'<tr><td><a href="/inspection/{r["slug"]}/"><b>{esc(r["stateName"])}</b> ({r["state"]})</a></td>'
        f'<td><span class="pill" style="background:{r["color"]}22;color:{r["color"]}">{esc(r["classShort"])}</span></td>'
        f'<td>{"<b style=color:var(--green)>DEEP (Primary)</b>" if r["depth"]=="DEEP" else "Classification"}</td>'
        f'<td>{conf_badge(r["confidence"])}</td></tr>'
        for r in INSPECTION
    )
    body = f"""
<div class="kicker">Point-of-Sale Septic Inspection</div>
<h1>50-State Septic Inspection Requirements at Sale ({YEAR})</h1>
<div class="sub">Every US state falls into one of seven buckets. Verification depth is shown consistently on every row. Use the <a href="/inspection/lookup/">interactive lookup checklist</a> to combine state rules with financing.</div>
{verified_line()}
<table>
 <thead><tr><th>State</th><th>Bucket</th><th>Depth</th><th>Verification level</th></tr></thead>
 <tbody>{rows}</tbody>
</table>
"""
    write_file("inspection/index.html", render_page(
        f"50-State Point-of-Sale Septic Inspection Requirements ({YEAR})",
        "Browse all 50 US states by septic inspection requirement at property transfer. 14 states verified to primary statutes.",
        "/inspection/", body
    ))

# ============================================================ 3. LOOKUP TOOL (Step-by-step workflow, unselected default)
def build_lookup():
    js_states = []
    for r in INSPECTION:
        prim, _ = split_sources(r["sources"])
        lo = LOCAL_BY_CODE.get(r["state"])
        js_states.append({
            "st": r["state"], "name": r["stateName"], "slug": r["slug"],
            "cls": r["class"], "lbl": r["classLabel"], "short": r["classShort"],
            "scope": authority_scope_label(r["class"]),
            "v": r["verdict"], "vsub": r["verdictSub"], "col": r["color"],
            "depth": r["depth"], "cite": r["citation"], "win": r["triggerWindow"],
            "val": r["validity"], "who": r["whoMayInspect"], "fee": r["typicalFee"],
            "fail": r["ifItFails"], "note": r["exemptionsAndTraps"],
            "conf": r["confidence"], "confLabel": verification_label(r["confidence"]),
            "primaryUrl": prim[0] if prim else "",
            "localWhere": lo["whereTheRuleLives"] if lo else "",
            "ver": VERIFIED_ON
        })

    extra_head = """<style>
label{display:block;font-size:11.5px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--mute);margin-bottom:6px}
select{width:100%;padding:11px;border:1px solid #CBD5E1;border-radius:8px;font-size:15px;background:#fff;font-family:inherit;color:var(--ink)}
select:focus{outline:2px solid var(--teal);outline-offset:-1px}
dl{display:grid;grid-template-columns:195px 1fr;gap:10px 18px;margin:0;font-size:13.5px}
dt{font-weight:700;color:var(--mute);font-size:11.5px;letter-spacing:.05em;text-transform:uppercase;padding-top:2px}
dd{margin:0}
.hidden{display:none}
@media(max-width:680px){dl{grid-template-columns:1fr;gap:3px 0}dd{margin-bottom:12px}}
</style>"""

    body = f"""
<div class="kicker">Point-of-sale septic inspection &middot; {VERIFIED_ON}</div>
<h1>Does selling a house require a septic inspection?</h1>
<div class="sub">Select your state, transaction type, and financing to separate legal mandates, lender/appraiser triggers, and buyer due diligence. No registration required.</div>
{verified_line()}

<div class="card">
 <div class="step-grid">
  <div>
   <label for="st">1. State</label>
   <select id="st"><option value="">&mdash; Select a state to begin &mdash;</option></select>
  </div>
  <div>
   <label for="tx">2. Transaction type</label>
   <select id="tx">
    <option value="sale">Home sale / purchase</option>
    <option value="refi">Refinance (no ownership transfer)</option>
   </select>
  </div>
  <div>
   <label for="fin">3. Financing method</label>
   <select id="fin">
    <option value="FHA">FHA loan</option>
    <option value="VA">VA loan</option>
    <option value="USDA Rural Development">USDA Rural Development</option>
    <option value="Conventional (Fannie/Freddie)">Conventional (Fannie/Freddie)</option>
    <option value="Cash">Cash purchase</option>
   </select>
  </div>
 </div>
</div>

<div class="card" id="emptyState">
 <h2 style="margin-top:0">Select a state above to view your transaction checklist</h2>
 <p style="color:var(--mute);margin-bottom:0">We do not pre-select a state on load so you will not mistake another state's rule for your own. Pick your state from the dropdown above (or click any state in the 50-state directory below).</p>
</div>

<div id="resultWrap" class="hidden">
 <div class="verdict" id="verdict"></div>

 <div class="card">
  <h2 style="margin-top:0">1. Legal &amp; local mandate</h2>
  <dl id="detail"></dl>
  <div id="extra"></div>
  <p id="stateLink" style="margin:14px 0 0;font-size:13.5px"></p>
 </div>

 <div class="card">
  <h2 style="margin-top:0">2. Financing &amp; appraiser check</h2>
  <div id="lenderOut"></div>
 </div>

 <div class="diligence">
  <b>3. Buyer due diligence (separate from legal mandates):</b> Even when neither the state nor the lender requires an inspection, the US EPA recommends a pre-purchase septic inspection covering permit records, tank condition, plumbing connections, and the drainfield.
  <a href="{EPA_BUYER_GUIDE_URL}" target="_blank" rel="noopener noreferrer">Read EPA Homebuyer's Guide (PDF) &rarr;</a>
 </div>
</div>

<div class="card">
 <h2 style="margin-top:0">All 50 states (summary)</h2>
 <table>
  <thead><tr><th>State</th><th>Answer</th><th>Verification level</th></tr></thead>
  <tbody id="tbl"></tbody>
 </table>
 <div style="font-size:12.5px;color:var(--mute);margin-top:10px">
  <b>Verification levels:</b> {conf_badge("A")} &middot; {conf_badge("B")} &middot; {conf_badge("C")}. Do not quote a filing deadline or licence name from a Classification / C row without calling the local authority.
 </div>
</div>
"""

    script = f"""<script>
const DATA = {json.dumps(js_states, ensure_ascii=False)};
const LENDERS = {json.dumps(LENDERS, ensure_ascii=False)};
const EPA_FAQ = {json.dumps(EPA_FAQ_URL)};
const $ = id => document.getElementById(id);
const sel = $("st"), txSel = $("tx"), finSel = $("fin");

DATA.forEach(d => {{
 const o = document.createElement("option");
 o.value = d.st; o.textContent = d.name + " (" + d.st + ")";
 sel.appendChild(o);
}});
const m = Object.fromEntries(DATA.map(d => [d.st, d]));
const lm = Object.fromEntries(LENDERS.map(l => [l.loanType, l]));

function esc(t){{ return (t||"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }}

function renderTable(){{
 $("tbl").innerHTML = DATA.map(x => '<tr><td><a href="/inspection/' + x.slug + '/"><b>' + x.st + '</b> ' + esc(x.name) + '</a></td>' +
  '<td><span class="pill" style="background:' + x.col + '22;color:' + x.col + '">' + esc(x.short) + '</span></td>' +
  '<td><span class="pill badge-' + x.conf + '">' + esc(x.confLabel) + '</span></td></tr>').join("");
}}

function render(){{
 const code = sel.value;
 if (!code || !m[code]) {{
  $("emptyState").classList.remove("hidden");
  $("resultWrap").classList.add("hidden");
  return;
 }}
 $("emptyState").classList.add("hidden");
 $("resultWrap").classList.remove("hidden");
 const d = m[code];
 const tx = txSel.value;
 const fin = finSel.value;

 const vd = $("verdict");
 vd.style.background = d.col;
 vd.innerHTML = '<div class="vl">' + esc(d.name) + ' &mdash; ' + esc(d.lbl) + '</div>' +
  '<div class="v">' + esc(d.v) + '</div>' +
  '<div class="vs">' + esc(d.vsub) + '</div>';

 const rows = [];
 const push = (k,v,raw) => {{ if (v && v !== "-") rows.push("<dt>"+k+"</dt><dd>"+(raw ? v : esc(v))+"</dd>"); }};
 push("Rule scope", d.scope);
 push("Verification level", '<span class="pill badge-' + d.conf + '">' + esc(d.confLabel) + '</span> &middot; Verified ' + esc(d.ver), true);
 if (d.cite) {{
  let citeVal = esc(d.cite);
  if (d.primaryUrl) citeVal += ' &mdash; <a href="' + esc(d.primaryUrl) + '" target="_blank" rel="noopener noreferrer">Official source &rarr;</a>';
  push("Citation", citeVal, true);
 }}
 if (d.win) push("Trigger / window", d.win);
 if (d.val) push("Validity", d.val);
 if (d.who) push("Who may inspect", d.who);
 if (d.fee) push("Typical fee", d.fee);
 if (d.fail) push("If it fails", d.fail);
 $("detail").innerHTML = rows.join("");

 let extra = "";
 if (tx === "refi") {{
  extra += '<div class="blue"><b>Refinance selected:</b> State point-of-sale transfer mandates generally apply to ownership transfers, not refinances. Confirm any lender or appraiser conditions below.</div>';
 }}
 if (d.localWhere) {{
  extra += '<div class="warn"><b>Local authority check required (' + esc(d.name) + '):</b> Rules live at ' + esc(d.localWhere) + '. Confirm permit records and transfer ordinances with the local permitting authority (<a href="' + EPA_FAQ + '" target="_blank" rel="noopener noreferrer">EPA local authority guidance</a>). Exact phone-call question scripts for all 12 local-overlay states are in the <a href="/matrix/">$79 Matrix</a>.</div>';
 }}
 if (d.note) extra += '<div class="warn"><b>Key exemptions &amp; traps:</b><br>' + esc(d.note) + '</div>';
 if (d.cls === "PROHIBITED") extra += '<div class="blue"><b>Statutory prohibition:</b> A county or city in Florida may not mandate a point-of-sale septic inspection (s.381.0065(4)(x) F.S.). Inspections still occur via buyer contract contingency, appraiser/lender flags, or insurer requests.</div>';
 if (d.conf === "C") extra += '<div class="warn-c"><b>Confidence C:</b> {CONF_WARN}</div>';
 if (d.conf === "B" && d.depth === "CLASSIFICATION") extra += '<div class="warn"><b>Classification-grade only (Confidence B):</b> Identifies the state bucket only. Do not quote a filing deadline or licence name without calling the county health department.</div>';
 $("extra").innerHTML = extra;
 $("stateLink").innerHTML = '<a href="/inspection/' + d.slug + '/"><b>Open full ' + esc(d.name) + ' compliance page &rarr;</b></a>';

 const lKey = (tx === "refi") ? "Refinance" : fin;
 const l = lm[lKey] || lm[fin];
 if (l) {{
  $("lenderOut").innerHTML = '<p style="margin-top:0"><b>' + esc(l.loanType) + ':</b> ' + esc(l.requirement) + '</p>' +
   '<ul>' +
   '<li><b>Program baseline:</b> ' + esc(l.programBaseline) + '</li>' +
   '<li><b>When an inspection is triggered:</b> ' + esc(l.triggerCondition) + '</li>' +
   '<li><b>Who decides:</b> ' + esc(l.whoDecides) + '</li>' +
   '<li><b>Primary guidance:</b> <a href="' + esc(l.sourceUrl) + '" target="_blank" rel="noopener noreferrer">' + esc(l.sourceLabel) + '</a></li>' +
   '</ul>' +
   '<p style="margin-bottom:0;font-size:13px"><a href="/inspection/lender-overlay/">Compare all 6 financing tiers &rarr;</a></p>';
 }}
}}

sel.addEventListener("change", render);
txSel.addEventListener("change", render);
finSel.addEventListener("change", render);
renderTable();
render();
</script>"""

    write_file("inspection/lookup/index.html", render_page(
        "Do you need a septic inspection to sell? 50 states, verified",
        "Interactive 50-state septic inspection checklist separating state/local mandates, lender & appraiser triggers, and buyer due diligence. No registration required.",
        "/inspection/lookup/", body, wide=True, extra_head=extra_head, extra_script=script
    ))

# ============================================================ 4. STATE PAGES (50)
def state_title(r):
    st = r["stateName"]
    c = r["class"]
    if r["state"] == "FL":
        return "Florida Prohibits Point-of-Sale Septic Inspections. Here's the Statute."
    if c in ("STATEWIDE", "EFFECTIVE_2027"):
        return f"Septic Inspection When Selling in {st}: Required ({YEAR})"
    if c == "LOCAL_OVERLAY":
        return f"Septic Inspection When Selling in {st}: Your County Decides"
    if c == "CESSPOOL_ONLY":
        return f"Septic Inspection When Selling in {st}: Cesspools Only ({YEAR})"
    return f"Septic Inspection When Selling in {st}: Not Required by State Law"

def build_state_pages():
    for r in INSPECTION:
        same_class = [x for x in INSPECTION if x["class"] == r["class"] and x["state"] != r["state"]][:3]
        related_html = "".join(
            f'<li><a href="/inspection/{x["slug"]}/">{esc(x["stateName"])} ({x["state"]})</a> &mdash; {esc(x["verdictSub"])} {conf_badge(x["confidence"], short=True)}</li>'
            for x in same_class
        )
        disc = DISCLOSURE.get(r["state"], "")
        prim_urls, _ = split_sources(r["sources"])
        inline_cite = ""
        if r["citation"]:
            link_part = f' &mdash; <a href="{esc(prim_urls[0])}" target="_blank" rel="noopener noreferrer">Official text / agency source &rarr;</a>' if prim_urls else ""
            inline_cite = f"""<div class="cite-box">
 <b>Authority scope:</b> {esc(authority_scope_label(r["class"]))}<br>
 <b>Citation:</b> {esc(r["citation"])}{link_part}<br>
 <b>Verification:</b> {conf_badge(r["confidence"])} &middot; Verified <time datetime="{VERIFIED_ON}">{VERIFIED_ON}</time>
</div>"""

        c_warn = f'<div class="warn-c">{conf_badge("C")}<br>{CONF_WARN}</div>' if r["confidence"] == "C" else ""
        st_conflicts = CONFLICTS_BY_CODE.get(r["state"], [])
        conflict_box = ""
        if st_conflicts:
            items = "".join(f'<li><b>{esc(c["field"])}:</b> {esc(c["sourceA"])} <i>vs.</i> {esc(c["sourceB"])}</li>' for c in st_conflicts)
            conflict_box = f'<div class="warn-c"><b>Open source conflict (unresolved):</b><ul>{items}</ul></div>'

        local_box = ""
        if r["state"] in LOCAL_BY_CODE:
            lo = LOCAL_BY_CODE[r["state"]]
            local_box = f'<div class="warn"><b>Local permitting authority:</b> Rules live at {esc(lo["whereTheRuleLives"])}. Verify permit history and local ordinances directly with the local health or permitting office (<a href="{EPA_FAQ_URL}" target="_blank" rel="noopener noreferrer">EPA FAQ</a>).</div>'

        summary_rows = f"""
  <tr><th>Rule scope</th><td>{esc(authority_scope_label(r["class"]))}</td></tr>
  <tr><th>Requirement</th><td>{esc(r["classLabel"])}</td></tr>
  <tr><th>Citation</th><td>{esc(r["citation"]) if r["citation"] else "Not independently verified at statute level."}</td></tr>
  <tr><th>Who may inspect</th><td>{esc(r["whoMayInspect"]) if r["whoMayInspect"] else "Not published. Call the county health department."}</td></tr>
  <tr><th>Validity</th><td>{esc(r["validity"]) if r["validity"] else "Not published. Call the county health department."}</td></tr>
  <tr><th>Disclosure form</th><td>{esc(disc) if disc else "Not published."}</td></tr>
  <tr><th>Verification</th><td>{conf_badge(r["confidence"])} &middot; Verified <time datetime="{VERIFIED_ON}">{VERIFIED_ON}</time> &middot; Next review {NEXT_REVIEW}</td></tr>
"""
        if r["depth"] == "DEEP":
            faqs = [
                (f"Does {r['stateName']} require a septic inspection to sell a house?",
                 f"{r['verdictSub']} {r['triggerWindow']}"),
                (f"Who is allowed to perform a septic inspection in {r['stateName']}?",
                 r["whoMayInspect"] or "Confirm with the local health department."),
                (f"How long is a septic inspection valid in {r['stateName']}?",
                 r["validity"] or "Not fixed by state statute."),
                (f"What happens if the septic system fails inspection in {r['stateName']}?",
                 r["ifItFails"] or "Handled by contract negotiation or local health authority."),
                (f"How much does a septic inspection cost in {r['stateName']}?",
                 r["typicalFee"] or "Not published. Call a local licensed inspector."),
                (f"Will an FHA, VA, or USDA lender automatically require a septic inspection in {r['stateName']}?",
                 "Not as a blanket agency mandate. FHA, VA, and USDA require an inspection when the appraiser observes failure/MPR issues, when state or local law mandates it, or when the individual lender imposes an overlay.")
            ]
            deep_sections = f"""
<h2>1. Legal &amp; local mandate: Does {esc(r["stateName"])} require a septic inspection?</h2>
<p><strong>{esc(r["verdictSub"])}</strong> {esc(r["triggerWindow"])}</p>
{inline_cite}
{c_warn}
{conflict_box}
{local_box}

<h2>Who is allowed to perform it (and who is NOT valid)</h2>
<p>{esc(r["whoMayInspect"])}</p>
<p>See the cross-state <a href="/inspection/who-can-inspect/">Who Can Inspect licence matrix</a> to check where a general home inspector's report is legally invalid.</p>

<h2>How long the report stays valid</h2>
<p>{esc(r["validity"]) if r["validity"] else "Not fixed by statute."}</p>
<p>Compare with other states in <a href="/inspection/how-long-valid/">How Long Is a Septic Inspection Valid?</a></p>

<h2>What happens if it fails</h2>
<p>{esc(r["ifItFails"]) if r["ifItFails"] else "Not specified at the state level."}</p>

<h2>Exemptions and traps</h2>
<p>{esc(r["exemptionsAndTraps"])}</p>
"""
        else:
            faqs = [
                (f"Does {r['stateName']} require a septic inspection to sell a house?",
                 f"{r['verdictSub']} {r['exemptionsAndTraps']}"),
                (f"Will an FHA, VA, or USDA lender require a septic inspection in {r['stateName']}?",
                 "Not automatically under federal program baselines, but an inspection can be triggered by appraiser observations of failure/MPR concerns, local ordinances, or lender-specific overlays."),
                (f"What seller disclosure form applies in {r['stateName']}?",
                 disc or "Confirm with the local real estate board or attorney.")
            ]
            deep_sections = f"""
<h2>1. Legal &amp; local mandate: Does {esc(r["stateName"])} require a septic inspection?</h2>
<p><strong>{esc(r["verdictSub"])}</strong> {esc(r["exemptionsAndTraps"])}</p>
{c_warn}
{local_box}

<h2>What we have not verified</h2>
<p>We classified {esc(r["stateName"])} from a 50-state compilation that states it checked the primary text. We have not independently re-read the statute. For {esc(r["stateName"])} the practical answer is <em>{esc(r["verdictSub"])}</em>, and a call to the county health department takes about ten minutes. We would rather tell you that than print a deadline or fee we cannot stand behind.</p>
"""

        faq_html = "".join(f'<div class="faq-q">{esc(q)}</div><p class="faq-a">{esc(a)}</p>' for q, a in faqs)
        lender_rows = "".join(
            f'<tr><td><b>{esc(l["loanType"])}</b></td><td>{esc(l["programBaseline"])}</td><td>{esc(l["triggerCondition"])} '
            f'<a href="{esc(l["sourceUrl"])}" target="_blank" rel="noopener noreferrer">[Primary source]</a></td></tr>'
            for l in LENDERS[:3]
        )

        body = f"""
<div class="kicker"><a href="/inspection/">All 50 States</a> &rsaquo; {esc(r["stateName"])}</div>
<h1>Septic Inspection When Selling in {esc(r["stateName"])}</h1>
{verified_line()}

<div class="verdict" style="background:{r["color"]}">
 <div class="vl">{esc(r["stateName"].upper())} &mdash; {esc(r["classLabel"])}</div>
 <div class="v">{esc(r["verdict"])}</div>
 <div class="vs">{esc(r["verdictSub"])}</div>
</div>

<table class="sum-tbl"><tbody>{summary_rows}</tbody></table>

{deep_sections}

<h2>2. Buyer due diligence (separate from legal mandates)</h2>
<div class="diligence">
 <b>&ldquo;No legal mandate&rdquo; does not mean &ldquo;skip the inspection.&rdquo;</b>
 Even when {esc(r["stateName"])} law and local ordinances do not require a transfer inspection, the US EPA recommends that homebuyers hire a qualified septic professional before closing to review permit/maintenance records and inspect the tank, plumbing connections, and drainfield.
 <a href="{EPA_BUYER_GUIDE_URL}" target="_blank" rel="noopener noreferrer">EPA Homebuyer's Guide to Septic Systems (PDF) &rarr;</a>
</div>

<h2>3. Financing &amp; appraiser triggers (FHA, VA, USDA)</h2>
<p>Federal loan programmes do <strong>not</strong> impose a single blanket septic inspection mandate on every home. Instead, inspections depend on four distinct layers: <strong>program baseline</strong>, <strong>state/local law</strong>, <strong>appraiser site findings</strong>, and <strong>lender overlays</strong>:</p>
<table>
 <thead><tr><th>Loan type</th><th>Program baseline</th><th>When an inspection is triggered</th></tr></thead>
 <tbody>{lender_rows}</tbody>
</table>
<p><a href="/inspection/lender-overlay/">See all 6 loan types &amp; primary agency documents &rarr;</a></p>

<h2>Frequently asked questions</h2>
{faq_html}

<h2>Sources</h2>
{render_sources_section(r["sources"], r["confidence"])}

<h2>Other states with the same rule</h2>
<ul>{related_html}</ul>
"""
        t = state_title(r)
        desc = f"{r['stateName']}: {r['verdictSub']} {r['citation'] or r['classLabel']}. Verified {VERIFIED_ON}."
        write_file(f"inspection/{r['slug']}/index.html", render_page(t, desc, f"/inspection/{r['slug']}/", body, faqs=faqs))

# ============================================================ 5. WAVE 1 MYTH BUSTERS & ANGLE PAGES
def build_wave1():
    deep_links = " &middot; ".join(
        f'<a href="/inspection/{r["slug"]}/">{r["state"]}</a>' for r in INSPECTION if r["depth"] == "DEEP"
    )

    # 5a. Florida Prohibited (with direct official Florida Statutes links inline)
    fl = BY_CODE["FL"]
    fl_381_0065 = "https://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0300-0399/0381/Sections/0381.0065.html"
    fl_381_00651 = "https://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0300-0399/0381/Sections/0381.00651.html"
    fl_body = f"""
<div class="kicker">Statute Verification &middot; Florida</div>
<h1>Florida prohibits point-of-sale septic inspections</h1>
{verified_line()}
<div class="verdict" style="background:{fl["color"]}">
 <div class="vl">FLORIDA &mdash; {esc(fl["classLabel"])}</div>
 <div class="v">{esc(fl["verdict"])}</div>
 <div class="vs">{esc(fl["verdictSub"])}</div>
</div>

<h2>The short answer</h2>
<p>Florida does not merely decline to require a septic inspection when a house sells. <strong>Florida state statute prohibits cities and counties from mandating one at the point of sale</strong> (subject to a narrow consolidated-government carve-out).</p>

<h2>The statutes (primary links)</h2>
<div class="cite-box">
 <b>Scope:</b> State statute preempting local point-of-sale inspection ordinances<br>
 <b>Primary statutory text:</b>
 <a href="{fl_381_0065}" target="_blank" rel="noopener noreferrer">Florida Statutes &sect;381.0065</a> (subsection (4)(x), as amended by ch. 2026-62 / HB 589, signed 2026-05-06) &nbsp;&middot;&nbsp;
 <a href="{fl_381_00651}" target="_blank" rel="noopener noreferrer">Florida Statutes &sect;381.00651</a> (periodic evaluation programme rules &amp; timing restrictions)<br>
 <b>Verification:</b> {conf_badge("A")} &middot; Verified <time datetime="{VERIFIED_ON}">{VERIFIED_ON}</time>
</div>
<blockquote>Under s. 381.0065(4)(x), Florida Statutes, a governmental entity may not mandate an onsite sewage treatment and disposal system inspection at the point of sale in a real estate transaction. Separate periodic evaluation rules and statutory timing limits for local evaluation programmes are governed by s. 381.00651.</blockquote>

<h2>What changed in 2026 (ch. 2026-62)</h2>
<p>Chapter 2026-62 (HB 589, signed May 6, 2026) reinforced the preemption and also barred cities and counties from requiring a septic construction permit before issuing a building or plumbing permit for a single-family home if the applicant shows the septic application was submitted.</p>

<h2>What the other 50-state tables say</h2>
<p>Several widely-cited 50-state tables list Florida as simply having &ldquo;no state requirement&rdquo;. That misses the legal distinction: in a &ldquo;no requirement&rdquo; state, a county can pass an ordinance tomorrow. In Florida, local governments are barred from doing so.</p>

<h2>What still triggers an inspection in Florida (and buyer due diligence)</h2>
<ul>
 <li><strong>Buyer's contract contingency:</strong> A buyer can still make the sale contingent on a private septic inspection. See the <a href="{EPA_BUYER_GUIDE_URL}" target="_blank" rel="noopener noreferrer">EPA Homebuyer's Guide (PDF)</a>.</li>
 <li><strong>Appraiser / lender triggers:</strong> FHA, VA, and USDA do not impose a blanket mandate, but an appraiser noting signs of malfunction or a lender overlay can require an inspection. See <a href="/inspection/lender-overlay/">Lender &amp; Appraiser Rules</a>.</li>
 <li><strong>Property insurance:</strong> Insurers may ask for system age or condition.</li>
 <li><strong>Johnson v. Davis disclosure duty:</strong> Sellers must disclose known material facts affecting property value, which survives &ldquo;as is&rdquo; contracts.</li>
</ul>

<h2>Sources</h2>
{render_sources_section(fl["sources"], fl["confidence"])}
<p style="font-size:13px;color:var(--mute)">Deep-verified states: {deep_links}</p>
"""
    write_file("inspection/florida-prohibited/index.html", render_page(
        "Florida Prohibits Point-of-Sale Septic Inspections. Here's the Statute.",
        "A Florida city or county may not require a septic inspection when a home sells. Direct links to Florida Statutes §381.0065 and §381.00651. Verified " + VERIFIED_ON + ".",
        "/inspection/florida-prohibited/", fl_body
    ))

    # 5b. Virginia HB 2671
    va = BY_CODE["VA"]
    va_body = f"""
<div class="kicker">Statute Verification &middot; Virginia</div>
<h1>Virginia HB 2671 did not make septic inspections mandatory</h1>
{verified_line()}
<div class="verdict" style="background:{va["color"]}">
 <div class="vl">VIRGINIA &mdash; {esc(va["classLabel"])}</div>
 <div class="v">{esc(va["verdict"])}</div>
 <div class="vs">{esc(va["verdictSub"])}</div>
</div>

<h2>The short answer</h2>
<p>Widely-published articles claim Virginia HB 2671 (2025 Acts ch.103, effective July 1, 2025) made septic inspections mandatory before every home sale &ldquo;with no exceptions&rdquo;. <strong>That is false.</strong></p>

<h2>What the statute actually says</h2>
<div class="cite-box">
 <b>Scope:</b> State statute setting minimum standards for <em>requested</em> inspections (not a point-of-sale mandate)<br>
 <b>Citation:</b> Va. Code &sect;&sect;59.1-310.7 to 59.1-310.10 (HB 2671, 2025 Acts ch.103, effective 2025-07-01)<br>
 <b>Verification:</b> {conf_badge("A")} &middot; Verified <time datetime="{VERIFIED_ON}">{VERIFIED_ON}</time>
</div>
<blockquote>Va. Code &sect;&sect;59.1-310.7 to 59.1-310.10 defines a septic inspection as an examination <strong>requested</strong> by a lender, realtor, buyer, or other party as a condition of sale, refinance, or transfer.</blockquote>
<p>Nothing in HB 2671 requires anyone to request an inspection. What changed is the <strong>minimum standard</strong> once an inspection is requested:</p>
<ul>
 <li><strong>Who may inspect:</strong> DPOR-licensed onsite sewage system operator, installer, or onsite soil evaluator. A general home inspector is not qualified.</li>
 <li><strong>No surface walk-overs:</strong> Written scope agreement required; no pass/fail grades; no artificial hydraulic load tests.</li>
 <li><strong>Bedroom count check:</strong> The inspector must compare the advertised bedroom count against the designed system size in health department records.</li>
 <li><strong>Report deadline:</strong> Delivered to the client within 10 business days.</li>
</ul>

<h2>Sources</h2>
{render_sources_section(va["sources"], va["confidence"])}
<p style="font-size:13px;color:var(--mute)">Deep-verified states: {deep_links}</p>
"""
    write_file("inspection/virginia-hb2671/index.html", render_page(
        "Virginia HB 2671 Did Not Make Septic Inspections Mandatory",
        "Va. Code 59.1-310.7 sets a minimum standard for requested septic inspections; it does not mandate one at every sale. Verified " + VERIFIED_ON + ".",
        "/inspection/virginia-hb2671/", va_body
    ))

    # 5c. New Jersey Protocol
    nj = BY_CODE["NJ"]
    nj_body = f"""
<div class="kicker">Statute Verification &middot; New Jersey</div>
<h1>New Jersey has no statewide septic inspection mandate &mdash; and no inspector licence</h1>
{verified_line()}
<div class="verdict" style="background:{nj["color"]}">
 <div class="vl">NEW JERSEY &mdash; {esc(nj["classLabel"])}</div>
 <div class="v">{esc(nj["verdict"])}</div>
 <div class="vs">{esc(nj["verdictSub"])}</div>
</div>

<h2>The short answer</h2>
<p>Several 50-state tables list New Jersey as &ldquo;statewide mandatory&rdquo;. In reality, <strong>New Jersey has no statewide point-of-sale mandate and does not license septic inspectors at all.</strong></p>

<h2>What N.J.A.C. 7:9A-12.6 actually governs</h2>
<div class="cite-box">
 <b>Scope:</b> State regulation (inspection protocol only); local municipal ordinances decide whether an inspection is required<br>
 <b>Primary regulation:</b> <a href="https://www.law.cornell.edu/regulations/new-jersey/N-J-A-C-7-9A-12-6" target="_blank" rel="noopener noreferrer">N.J.A.C. 7:9A-12.6</a><br>
 <b>Verification:</b> {conf_badge("A")} &middot; Verified <time datetime="{VERIFIED_ON}">{VERIFIED_ON}</time>
</div>
<p>N.J.A.C. 7:9A-12.6 sets the <strong>protocol</strong> that a real-estate transfer inspection must follow when one is performed. NJDEP maintains a voluntary self-certifying registry, not a state licence. Local township ordinances carry the actual legal force.</p>

<h2>Two traps most buyers and agents miss</h2>
<ul>
 <li><strong>Forbidden words:</strong> Inspectors are forbidden from writing &ldquo;failure&rdquo;, &ldquo;malfunctioning&rdquo;, or &ldquo;non-compliant&rdquo;. Only the administrative authority or NJDEP may classify a system that way. Read the full condition description, not just the summary.</li>
 <li><strong>Reporting deadlines:</strong> Initial report due within 24 hours when certain conditions are observed; Appendix F form within 10 business days. Inspections within 48 hours of rain or snowmelt must include a written precipitation analysis.</li>
</ul>

<h2>Sources</h2>
{render_sources_section(nj["sources"], nj["confidence"])}
<p style="font-size:13px;color:var(--mute)">Deep-verified states: {deep_links}</p>
"""
    write_file("inspection/new-jersey-protocol/index.html", render_page(
        "New Jersey Septic Inspection at Sale: Protocol Only, No State Mandate",
        "N.J.A.C. 7:9A-12.6 sets the inspection protocol, not a statewide mandate. Townships decide, and NJ has no inspector licence. Verified " + VERIFIED_ON + ".",
        "/inspection/new-jersey-protocol/", nj_body
    ))

    # 5d. Pennsylvania Local
    pa = BY_CODE["PA"]
    pa_body = f"""
<div class="kicker">Statute Verification &middot; Pennsylvania</div>
<h1>Pennsylvania Act 537 is not a statewide point-of-sale mandate</h1>
{verified_line()}
<div class="verdict" style="background:{pa["color"]}">
 <div class="vl">PENNSYLVANIA &mdash; {esc(pa["classLabel"])}</div>
 <div class="v">{esc(pa["verdict"])}</div>
 <div class="vs">{esc(pa["verdictSub"])}</div>
</div>

<h2>The short answer</h2>
<p>Multiple published tables list Pennsylvania as &ldquo;statewide mandatory&rdquo; alongside Massachusetts. <strong>It is not.</strong> Act 537 (Sewage Facilities Act) is enforced township by township and borough by borough.</p>

<div class="cite-box">
 <b>Scope:</b> Local township/borough ordinances under Act 537; statewide seller disclosure under 68 Pa.C.S. &sect;7301-7315<br>
 <b>Verification:</b> {conf_badge("A")} &middot; Verified <time datetime="{VERIFIED_ON}">{VERIFIED_ON}</time>
</div>

<h2>What actually drives inspections in Pennsylvania</h2>
<ul>
 <li><strong>Township ordinances:</strong> Vary block by block. Always call the township office.</li>
 <li><strong>Appraiser &amp; lender triggers:</strong> When an appraiser flags a system concern or a lender applies an overlay, financing conditions closing on an inspection. See <a href="/inspection/lender-overlay/">Lender &amp; Appraiser Rules</a>.</li>
 <li><strong>Seller disclosure:</strong> Required under 68 Pa.C.S. &sect;7301-7315 regardless of local ordinance.</li>
 <li><strong>Cost split reversal:</strong> In most PA transactions, the buyer pays for the inspection and the seller pays for the pump-out.</li>
 <li><strong>Delaware County note:</strong> Took over permitting and enforcement from townships on 2023-06-01; historic permits live at the county level.</li>
</ul>

<h2>Sources</h2>
{render_sources_section(pa["sources"], pa["confidence"])}
<p style="font-size:13px;color:var(--mute)">Deep-verified states: {deep_links}</p>
"""
    write_file("inspection/pennsylvania-local/index.html", render_page(
        "Pennsylvania Septic Inspection at Sale: Township Ordinances, Not Statewide",
        "Act 537 is enforced locally by townships and boroughs, not as a statewide point-of-sale mandate. Verified " + VERIFIED_ON + ".",
        "/inspection/pennsylvania-local/", pa_body
    ))

    # 5e. Who Can Inspect
    who_body = f"""
<div class="kicker">Licence &amp; Qualification Matrix</div>
<h1>Who is allowed to perform a septic inspection?</h1>
<div class="sub">Order the wrong person and the report is legally invalid. Below are six key states; the full 50-state licence column is in the <a href="/matrix/">$79 Matrix</a>.</div>
{verified_line()}

<table>
 <thead><tr><th>State</th><th>Who is legally allowed</th><th>Home inspector valid?</th></tr></thead>
 <tbody>
  <tr><td><a href="/inspection/massachusetts/"><b>MA</b></a></td><td>MassDEP-approved System Inspector only. <em>&ldquo;System inspections conducted by any other individual are not valid for compliance with Title 5.&rdquo;</em></td><td style="color:var(--red);font-weight:700">NO</td></tr>
  <tr><td><a href="/inspection/delaware/"><b>DE</b></a></td><td>Class H System Inspector only (Class F hauler for pump-out). <em>&ldquo;No other license class covers this transaction requirement.&rdquo;</em></td><td style="color:var(--red);font-weight:700">NO</td></tr>
  <tr><td><a href="/inspection/north-carolina/"><b>NC</b></a></td><td>NCOWCICB-certified inspector. A Grade III installer is not automatically qualified.</td><td style="color:var(--red);font-weight:700">NO</td></tr>
  <tr><td><a href="/inspection/virginia/"><b>VA</b></a></td><td>DPOR-licensed onsite sewage operator, installer, or onsite soil evaluator.</td><td style="color:var(--red);font-weight:700">NO</td></tr>
  <tr><td><a href="/inspection/new-jersey/"><b>NJ</b></a></td><td>No state licence exists. Voluntary NJDEP registry; must follow N.J.A.C. 7:9A-12.6 protocol.</td><td style="color:var(--amber);font-weight:700">TECHNICALLY</td></tr>
  <tr><td><a href="/inspection/pennsylvania/"><b>PA</b></a></td><td>Township-named; no state POS licence. Check whether the township accepts a home-inspector add-on.</td><td style="color:var(--amber);font-weight:700">SOMETIMES</td></tr>
 </tbody>
</table>
"""
    write_file("inspection/who-can-inspect/index.html", render_page(
        "Who is allowed to perform a septic inspection? 14 states, by licence",
        "Check where a general home inspector's septic report is legally invalid. Massachusetts Title 5, Delaware Class H, NC, VA, NJ, and PA. Verified " + VERIFIED_ON + ".",
        "/inspection/who-can-inspect/", who_body
    ))

    # 5f. How Long Valid
    valid_rows = "".join(
        f'<tr><td><a href="/inspection/{r["slug"]}/"><b>{esc(r["stateName"])}</b></a></td><td>{esc(r["validity"])}</td><td>{conf_badge(r["confidence"])}</td></tr>'
        for r in INSPECTION if r["depth"] == "DEEP" and r["validity"] and r["validity"] != "n/a"
    )
    valid_body = f"""
<div class="kicker">Report Validity Windows</div>
<h1>How long is a septic inspection valid?</h1>
<div class="sub">Every state where we verified the validity window against primary or county-level rules.</div>
{verified_line()}
<table>
 <thead><tr><th>State</th><th>Validity window</th><th>Verification level</th></tr></thead>
 <tbody>{valid_rows}</tbody>
</table>
"""
    write_file("inspection/how-long-valid/index.html", render_page(
        "How long is a septic inspection valid? Every state we could verify",
        "Septic inspection validity windows by state: MA (2-3 years), DE (36 months), WA Snohomish (12 months), MN CoC (3-5 years), WI (3 years). Verified " + VERIFIED_ON + ".",
        "/inspection/how-long-valid/", valid_body
    ))

    # 5g. Lender Overlay (Rewritten to align with HUD 2025-18, USDA RD Part 4, VA May 2026 MPR guidance)
    l_rows = "".join(
        f'<tr>'
        f'<td><b>{esc(l["loanType"])}</b><br><span style="font-size:12px;color:var(--mute)">{esc(l["requirement"])}</span></td>'
        f'<td>{esc(l["programBaseline"])}</td>'
        f'<td>{esc(l["triggerCondition"])}</td>'
        f'<td>{esc(l["whoDecides"])}</td>'
        f'<td><a href="{esc(l["sourceUrl"])}" target="_blank" rel="noopener noreferrer">{esc(l["sourceLabel"])}</a></td>'
        f'</tr>'
        for l in LENDERS
    )
    lender_body = f"""
<div class="kicker">Financing &amp; Appraiser Rules</div>
<h1>Lender septic inspection rules (FHA, VA, USDA, Conventional)</h1>
<div class="sub">Do not treat FHA, VA, or USDA as a single blanket inspection mandate. Separate four layers: <strong>program baseline</strong>, <strong>state/local law</strong>, <strong>appraiser findings</strong>, and <strong>lender overlays</strong>.</div>
{verified_line()}

<div class="blue">
 <b>Why this distinction matters:</b> Many real-estate summaries claim FHA, VA, and USDA universally require a septic inspection on every transaction. Official federal guidance is narrower: program rules focus on appraiser observation of malfunction/MPR compliance, while state/local law or individual lender overlays can still require an inspection.
</div>

<table>
 <thead>
  <tr>
   <th>Loan type</th>
   <th>Program baseline</th>
   <th>When an inspection is triggered</th>
   <th>Who decides</th>
   <th>Primary source</th>
  </tr>
 </thead>
 <tbody>{l_rows}</tbody>
</table>

<h2>The 4-layer check before closing</h2>
<ol>
 <li><strong>Program baseline:</strong> Check whether the loan agency requires an inspection absent visible defects (FHA, VA, and USDA generally do not impose a blanket mandate on functioning existing systems).</li>
 <li><strong>State &amp; local mandate:</strong> State statutes (e.g., MA, DE, WA from 2027-02-01) and county/township ordinances apply regardless of loan type. Use the <a href="/inspection/lookup/">50-State Lookup</a>.</li>
 <li><strong>Appraiser site findings:</strong> Under <a href="https://www.hud.gov/sites/dfiles/OCHCO/documents/2025-18hsgml.pdf" target="_blank" rel="noopener noreferrer">HUD Mortgagee Letter 2025-18</a> (FHA) and <a href="https://www.benefits.va.gov/HOMELOANS/training/appraiser/" target="_blank" rel="noopener noreferrer">VA MPR guidance</a> (updated May 2026), visible signs of failure or property-requirement issues trigger a required inspection.</li>
 <li><strong>Lender overlay:</strong> Individual banks and mortgage companies may require a septic inspection under their own underwriting guidelines even when federal baselines do not.</li>
</ol>

<div class="diligence">
 <b>Separate from lender rules:</b> Even when a loan closes without a required septic inspection (or on a cash purchase), the US EPA advises buyers to order a private pre-purchase inspection of permit records, tank, piping, and drainfield.
 <a href="{EPA_BUYER_GUIDE_URL}" target="_blank" rel="noopener noreferrer">EPA Homebuyer's Guide (PDF) &rarr;</a>
</div>
"""
    write_file("inspection/lender-overlay/index.html", render_page(
        "Lender Septic Inspection Rules: FHA, VA, USDA & Conventional (Primary Sources)",
        "FHA, VA, and USDA septic inspection requirements separated into program baseline, appraiser triggers, state/local law, and lender overlays. Verified " + VERIFIED_ON + ".",
        "/inspection/lender-overlay/", lender_body, wide=True
    ))

    # 5h. Local Overlay
    lo_rows = "".join(
        f'<tr><td><a href="/inspection/{BY_CODE[x["state"]]["slug"]}/"><b>{esc(BY_CODE[x["state"]]["stateName"])}</b> ({x["state"]})</a></td><td>{esc(x["whereTheRuleLives"])}</td></tr>'
        for x in LOCAL_OVERLAY
    )
    lo_body = f"""
<div class="kicker">County &amp; Township Rules</div>
<h1>States where your county or town decides</h1>
<div class="sub">In these 12 states, a &ldquo;no&rdquo; at the state level tells you nothing. Check the local permitting authority before closing (<a href="{EPA_FAQ_URL}" target="_blank" rel="noopener noreferrer">EPA FAQ on local septic authorities</a>).</div>
{verified_line()}
<table>
 <thead><tr><th>State</th><th>Where the rule lives</th></tr></thead>
 <tbody>{lo_rows}</tbody>
</table>
<p>The exact phone-call question scripts for each of these 12 jurisdictions are included in the <a href="/matrix/">$79 50-State Compliance Matrix</a> (Sheet 7: Local Overlay).</p>
"""
    write_file("inspection/local-overlay/index.html", render_page(
        "Local Overlay States: Where Counties and Towns Require Septic Inspections",
        "12 US states with no statewide mandate where county or township ordinances require a septic inspection at sale. Verified " + VERIFIED_ON + ".",
        "/inspection/local-overlay/", lo_body
    ))

    # 5i. Disclosure Forms
    d_rows = "".join(
        f'<tr><td><a href="/inspection/{r["slug"]}/"><b>{esc(r["stateName"])}</b> ({r["state"]})</a></td><td>{esc(DISCLOSURE.get(r["state"], ""))}</td></tr>'
        for r in INSPECTION
    )
    disc_body = f"""
<div class="kicker">Seller Disclosures</div>
<h1>50-State Septic Seller Disclosure Forms</h1>
<div class="sub">A disclosure form is not an inspection. Twenty-one states require only seller disclosure at the state level.</div>
{verified_line()}
<table>
 <thead><tr><th>State</th><th>Disclosure form / rule</th></tr></thead>
 <tbody>{d_rows}</tbody>
</table>
"""
    write_file("inspection/disclosure-forms/index.html", render_page(
        "50-State Septic Seller Disclosure Forms (Not Inspections)",
        "Statutory seller disclosure forms and rules for septic systems across all 50 US states. Verified " + VERIFIED_ON + ".",
        "/inspection/disclosure-forms/", disc_body
    ))

# ============================================================ 6. FINANCIAL ASSISTANCE
def build_finance():
    fin_states = [
        ("WA", "washington", "Washington", "Primarily loans (Craft3 Clean Water Loan: 3.49% / 6.49%, $25,000 unsecured cap) plus select county rebates."),
        ("NY", "new-york", "New York", "State Septic System Replacement Fund (SSRP): 50% up to $10,000 (standard) or 75% up to $25,000 (enhanced); Suffolk County up to $45,000."),
        ("MN", "minnesota", "Minnesota", "County-by-county patchwork: Dakota (50% up to $10,000 + tax assessment loan), Murray (75% up to $15,000), Pine (0% forgivable), Mille Lacs."),
        ("MO", "missouri", "Missouri", "H2Ozarks Onsite Wastewater Grant opening January 1, 2027: 100% up to $40,000 or 80% up to $32,000 across 33 watersheds / 30 counties.")
    ]
    cards = "".join(
        f'<a class="grid-card" href="/financial-assistance/{slug}/"><b>{name} ({code})</b><br><span style="font-size:12.5px;color:var(--mute)">{summary}</span></a>'
        for code, slug, name, summary in fin_states
    )
    hub_body = f"""
<div class="kicker">Septic Financial Assistance</div>
<h1>Septic Replacement Grants &amp; Low-Interest Loans (WA, NY, MN, MO)</h1>
<div class="sub">Verified programmes across four states. Read the <a href="/financial-assistance/apply-in-this-order/">application order guide</a> before you call a contractor.</div>
{verified_line()}
<div class="warn"><b>The #1 cause of denial in all four states:</b> Starting design or construction before written approval. Do not call the contractor first.</div>
<div class="grid">{cards}</div>
"""
    write_file("financial-assistance/index.html", render_page(
        "Septic Financial Assistance: Grants & Loans in WA, NY, MN, MO",
        "Primary-source verified septic replacement grants and low-interest loans in Washington, New York, Minnesota, and Missouri. Verified " + VERIFIED_ON + ".",
        "/financial-assistance/", hub_body
    ))

    order_body = f"""
<div class="kicker">Application Order</div>
<h1>Apply in this order: do not call the contractor yet</h1>
<div class="sub">In WA, NY, MN, and MO, starting work before approval disqualifies the project outright.</div>
{verified_line()}

<h2>New York (SSRP)</h2>
<ol>
 <li>Confirm the property is in a participating county and within 250 ft of a priority waterbody.</li>
 <li>Sign the participation consent form with the county <strong>before any design work begins</strong>.</li>
 <li>Engage the designer and contractor only after consent is signed.</li>
 <li>Pay in full and claim reimbursement (or arrange direct contractor payment where offered).</li>
</ol>

<h2>Washington (Craft3 Clean Water Loan)</h2>
<ol>
 <li>Confirm eligibility trigger (system 25+ years old, failing, health department notice, or repair order).</li>
 <li>Get a cost estimate from a <strong>local health jurisdiction-approved contractor</strong>.</li>
 <li>Allow ~30 days for Washington Dept. of Ecology cultural resources review.</li>
 <li>Close the loan, then start work. Completed projects are excluded.</li>
</ol>

<h2>Minnesota (County Programmes)</h2>
<ol>
 <li>Ask the county whether a compliance inspection is required and what the escrow rule is.</li>
 <li>Apply to the county programme <strong>before construction</strong>.</li>
 <li>Collect 2&ndash;3 estimates from MPCA-licensed contractors (Mille Lacs requires two).</li>
</ol>

<h2>Missouri (H2Ozarks &mdash; Opens 2027-01-01)</h2>
<ol>
 <li>Contact H2Ozarks before anything else ($3.1M fund over 3 years for ~100&ndash;110 systems).</li>
 <li>Obtain the failing inspection certificate, soil evaluation, and system design.</li>
 <li>Collect three quotes from qualified contractors.</li>
 <li>Apply, receive approval, then build. Reimbursement arrives 6&ndash;8 weeks after completion and inspection.</li>
</ol>
"""
    write_file("financial-assistance/apply-in-this-order/index.html", render_page(
        "Septic Grant Application Order: Do Not Call the Contractor First",
        "Exact step-by-step application order for septic grants and loans in NY, WA, MN, and MO to avoid automatic disqualification. Verified " + VERIFIED_ON + ".",
        "/financial-assistance/apply-in-this-order/", order_body
    ))

    for code, slug, name, summary in fin_states:
        progs = [p for p in FINANCE if p["state"] == code]
        rows = "".join(
            f'<tr><td><b>{esc(p["program_name"])}</b><br><span style="font-size:12px;color:var(--mute)">{esc(p["admin_org"])}</span></td>'
            f'<td>{esc(p["max_amount_usd"] or "Not published")}</td>'
            f'<td>{esc(p["status_2026"])}</td>'
            f'<td>{conf_badge(p["confidence"], short=True)}</td></tr>'
            for p in progs
        )
        mo_warn = f'<div class="warn-c">{conf_badge("C", short=True)} <b>Income ceiling conflict:</b> H2Ozarks page lists $70,702 while two local papers (Dec 2026) report $53,691.75 (100% tier) / $71,589 (80% tier). Call H2Ozarks at 417-249-1031 before quoting.</div>' if code == "MO" else ""
        st_body = f"""
<div class="kicker"><a href="/financial-assistance/">Financial Assistance</a> &rsaquo; {name}</div>
<h1>{name} Septic Replacement Grants &amp; Loans ({YEAR})</h1>
<div class="sub">{esc(summary)}</div>
{verified_line()}
{mo_warn}
<table>
 <thead><tr><th>Programme</th><th>Max USD</th><th>Status</th><th>Confidence</th></tr></thead>
 <tbody>{rows}</tbody>
</table>
<p>See <a href="/financial-assistance/apply-in-this-order/">Apply in this order</a> and the <a href="/financial-matrix/">$49 Financial Assistance Matrix</a> for all 20 programmes across WA, NY, MN, and MO.</p>
"""
        write_file(f"financial-assistance/{slug}/index.html", render_page(
            f"{name} Septic Grants & Loans ({YEAR})",
            f"{name} septic replacement grants and low-interest loans. {summary} Verified {VERIFIED_ON}.",
            f"/financial-assistance/{slug}/", st_body
        ))

# ============================================================ 7. PRODUCT PAGES
def build_products():
    ma = BY_CODE["MA"]
    matrix_body = f"""
<div class="kicker">Data Product &middot; Edition {META["version"]}</div>
<h1>The 50-State Point-of-Sale Septic Inspection Matrix</h1>
<div class="sub">&ldquo;A $79 spreadsheet, or a blown closing.&rdquo;</div>
{verified_line()}

<blockquote>Massachusetts: an inspection by anyone other than a MassDEP-approved System Inspector is not valid. Delaware: no other licence class satisfies the requirement, and the deed does not record without the report.</blockquote>

<div class="price-grid">
 <div class="price-card featured">
  <div>
   <div class="kicker">SKU A &middot; One-Time</div>
   <div class="price-num">$79</div>
   <p>50-State Inspection Matrix (.xlsx, 10 sheets) + flat CSV.</p>
  </div>
  <a class="btn" href="{esc(GUMROAD_A)}" target="_blank" rel="noopener noreferrer">Buy Matrix ($79) &rarr;</a>
 </div>
 <div class="price-card">
  <div>
   <div class="kicker">SKU AB &middot; Bundle</div>
   <div class="price-num">$99</div>
   <p>Both Matrix A ($79) + Financial Assistance Matrix B ($49).</p>
  </div>
  <a class="btn" href="{esc(GUMROAD_BUNDLE)}" target="_blank" rel="noopener noreferrer">Buy Bundle ($99) &rarr;</a>
 </div>
 <div class="price-card">
  <div>
   <div class="kicker">Pro &middot; Annual</div>
   <div class="price-num">$149<span style="font-size:14px;font-weight:400">/yr</span></div>
   <p>Both workbooks + 4 quarterly updates + correction alerts.</p>
  </div>
  <a class="btn" href="{esc(GUMROAD_BUNDLE)}" target="_blank" rel="noopener noreferrer">Subscribe Pro &rarr;</a>
 </div>
</div>

<h2>Sample row preview (1 of 14 primary-verified states: Massachusetts)</h2>
<p>Every DEEP state row carries statute citations, trigger windows, validity rules, explicit inspector disqualifications, fees, failure consequences, and primary source URLs:</p>
<table class="sum-tbl">
 <tbody>
  <tr><th>State / Depth</th><td><b>MA (Massachusetts)</b> &middot; DEEP &middot; {conf_badge("A")}</td></tr>
  <tr><th>Citation</th><td>{esc(ma["citation"])}</td></tr>
  <tr><th>Trigger window</th><td>{esc(ma["triggerWindow"])}</td></tr>
  <tr><th>Validity</th><td>{esc(ma["validity"])}</td></tr>
  <tr><th>Who may inspect</th><td>{esc(ma["whoMayInspect"])}</td></tr>
  <tr><th>Typical fee</th><td>{esc(ma["typicalFee"])}</td></tr>
  <tr><th>If it fails</th><td>{esc(ma["ifItFails"])}</td></tr>
 </tbody>
</table>

<h2>Verification boundary (read before buying)</h2>
<ul>
 <li><strong>14 states (DEEP):</strong> Verified directly against statutes, regulations, or agency pages ({conf_badge("A", short=True)} / {conf_badge("B", short=True)}, with MD and NY flagged {conf_badge("C", short=True)} where county rules conflict).</li>
 <li><strong>36 states (CLASSIFICATION):</strong> Classified into the 7 buckets from secondary 50-state compilations ({conf_badge("B", short=True)} / {conf_badge("C", short=True)}). Blank columns are left blank rather than guessed.</li>
 <li><strong>Primary sources:</strong> Every source URL and verification date is logged on Sheet 10 (Sources).</li>
</ul>

<h2>What is inside (10 sheets)</h2>
<ol>
 <li><strong>START HERE</strong> &mdash; Scope, methodology, and honest limits.</li>
 <li><strong>50-State Classification</strong> &mdash; All 50 states in one filterable sheet across the 7 buckets.</li>
 <li><strong>Deep Dive States</strong> &mdash; 14 states verified to primary text (citation, window, validity, licence, fee, failure consequence, exemptions).</li>
 <li><strong>Who May Inspect</strong> &mdash; The licence column that prevents an invalid report.</li>
 <li><strong>Myth Busters</strong> &mdash; 7 widely-published errors with the primary citation that refutes each one.</li>
 <li><strong>Lender Overlay</strong> &mdash; FHA, VA, USDA, conventional, cash, and refinance rules.</li>
 <li><strong>Local Overlay</strong> &mdash; 12 local-rule states with the exact phone question to ask each office.</li>
 <li><strong>Disclosure Forms</strong> &mdash; Seller disclosure form or rule for all 50 states.</li>
 <li><strong>Verify First</strong> &mdash; Every source conflict we found and did not paper over.</li>
 <li><strong>Sources</strong> &mdash; Primary URLs and verification dates.</li>
</ol>

<h2>What it is not</h2>
<ul>
 <li>It is <strong>not legal advice</strong>. Confirm with the authority named on the row before relying on it in a transaction.</li>
 <li>It is <strong>not</strong> a 3,000-county ordinance database. Thirty-six states are classification-grade and clearly marked as such.</li>
</ul>

<h2>Updates, archive policy, refund &amp; licence</h2>
<ul>
 <li><strong>Quarterly updates &amp; archive:</strong> Each quarterly release is published as a new dated filename (e.g., <code>-2026-12.xlsx</code> &rarr; <code>-2027-03.xlsx</code>), while previous editions remain available in your download library for audit trails. See the public <a href="/corrections/">Corrections Log</a>.</li>
 <li><strong>No-time-limit accuracy refund:</strong> If a verified figure in this workbook turns out to be wrong when you call the authority, email us and we refund 100% of your purchase price.</li>
 <li><strong>Licence:</strong> Personal and internal company use permitted. Redistribution or resale prohibited.</li>
</ul>
"""
    write_file("matrix/index.html", render_page(
        "50-State Septic Inspection Matrix — 50 states, 10 sheets",
        "A $79 spreadsheet, or a blown closing. 50 states classified, 14 deep-dived to primary statutes, 10 Excel sheets + CSV. Verified " + VERIFIED_ON + ".",
        "/matrix/", matrix_body, include_cta=False
    ))

    fin_matrix_body = f"""
<div class="kicker">Data Product &middot; SKU B</div>
<h1>Septic Financial Assistance Matrix (WA / NY / MN / MO)</h1>
<div class="sub">20 verified programmes across 4 sheets, including exact application order and programmes homeowners cannot use.</div>
{verified_line()}
<div class="card">
 <div class="price-num">$49</div>
 <p>Includes <code>septic-financial-assistance-matrix-{META["version"]}.xlsx</code> (4 sheets: START HERE, Programmes, Apply In This Order, Verify First).</p>
 <p><a class="btn" href="{esc(GUMROAD_B)}" target="_blank" rel="noopener noreferrer">Buy Financial Matrix ($49) &rarr;</a> &nbsp; <a href="/bundle/">Or get both in the $99 Bundle &rarr;</a></p>
</div>
<h2>Refund policy &amp; licence</h2>
<p>Full refund with no time limit if a verified figure is wrong. Internal company use permitted; redistribution prohibited.</p>
"""
    write_file("financial-matrix/index.html", render_page(
        "Septic Financial Assistance Matrix (WA, NY, MN, MO) — $49",
        "20 verified septic grant and loan programmes across WA, NY, MN, and MO with exact application order. Verified " + VERIFIED_ON + ".",
        "/financial-matrix/", fin_matrix_body, include_cta=False
    ))

    bundle_body = f"""
<div class="kicker">Data Product &middot; SKU AB</div>
<h1>Septic Compliance Bundle (Inspection + Financial Assistance)</h1>
<div class="sub">Both workbooks for $99 (save $29). Built for full-service contractors, installers, designers, and real-estate professionals.</div>
{verified_line()}
<div class="card">
 <div class="price-num">$99</div>
 <ul>
  <li><b>SKU A:</b> 50-State Point-of-Sale Septic Inspection Matrix (10 sheets + CSV)</li>
  <li><b>SKU B:</b> Septic Financial Assistance Matrix for WA / NY / MN / MO (4 sheets)</li>
 </ul>
 <p><a class="btn" href="{esc(GUMROAD_BUNDLE)}" target="_blank" rel="noopener noreferrer">Buy Bundle ($99) &rarr;</a></p>
</div>
"""
    write_file("bundle/index.html", render_page(
        "Septic Compliance Bundle — Inspection Matrix + Financial Matrix ($99)",
        "Get both the 50-State Septic Inspection Matrix ($79) and the Financial Assistance Matrix ($49) for $99. Verified " + VERIFIED_ON + ".",
        "/bundle/", bundle_body, include_cta=False
    ))

# ============================================================ 8. TRUST PAGES
def build_trust_pages():
    about_body = f"""
<div class="kicker">About</div>
<h1>About Septic Compliance</h1>
{verified_line()}
<p><strong>What the state actually requires, and who is allowed to certify it.</strong></p>
<p>Septic Compliance publishes statute-verified point-of-sale septic inspection rules and financial assistance data for US real-estate professionals, title companies, inspectors, and contractors. We sell structured spreadsheets; we do not sell leads or run sponsored rankings.</p>
"""
    write_file("about/index.html", render_page(
        "About Septic Compliance",
        "Statute-verified point-of-sale septic inspection rules and financial assistance data for US real estate and septic professionals.",
        "/about/", about_body
    ))

    meth_body = f"""
<div class="kicker">Methodology</div>
<h1>Verification &amp; Confidence Grading</h1>
{verified_line()}
<p>Every state row carries an explicit confidence grade displayed consistently across the home page, directory, lookup tool, state pages, and paid workbooks. We do not invent fees, deadlines, or licence names where we have not read the primary text.</p>
<table>
 <thead><tr><th>Grade</th><th>Definition</th><th>Count</th></tr></thead>
 <tbody>
  <tr><td>{conf_badge("A")}</td><td>{esc(META["confidenceScale"]["A"])}</td><td>{META["counts"]["confidence"]["A"]}</td></tr>
  <tr><td>{conf_badge("B")}</td><td>{esc(META["confidenceScale"]["B"])}</td><td>{META["counts"]["confidence"]["B"]}</td></tr>
  <tr><td>{conf_badge("C")}</td><td>{esc(META["confidenceScale"]["C"])}</td><td>{META["counts"]["confidence"]["C"]}</td></tr>
 </tbody>
</table>
<h2>Quarterly review &amp; archive protocol</h2>
<p>All pages and workbooks are reviewed every 90 days. Every page displays its verification date and next scheduled review date. When a workbook is updated, it is released under a new dated filename while prior versions remain archived for reference.</p>
"""
    write_file("methodology/index.html", render_page(
        "Methodology & Confidence Grading — Septic Compliance",
        "How we verify septic inspection statutes and assign Confidence A, B, and C grades across all 50 US states.",
        "/methodology/", meth_body
    ))

    conflict_rows = "".join(
        f'<tr><td><b>{esc(c["state"])}</b></td><td>{esc(c["field"])}</td><td>{esc(c["sourceA"])}</td><td>{esc(c["sourceB"])}</td></tr>'
        for c in CONFLICTS
    )
    changelog_rows = "".join(
        f'<tr><td>{esc(ch["date"])}</td><td>{esc(ch["page"])}</td><td>{esc(ch["whatWeSaid"])}</td><td>{esc(ch["whatIsCorrect"])}</td><td>{esc(ch["source"])}</td></tr>'
        for ch in CHANGELOG
    )
    corr_body = f"""
<div class="kicker">Corrections Log &amp; Bounty</div>
<h1>Corrections Log</h1>
{verified_line()}
<p>If you call a state or county authority and find that any figure on this site is outdated or incorrect, email <a href="mailto:{esc(CORRECTIONS_EMAIL)}">{esc(CORRECTIONS_EMAIL)}</a>. We pay <strong>$20 &mdash; or one year of Pro</strong> &mdash; for any verifiable correction, and we publish it below with the date.</p>

<h2>Turnaround &amp; version policy</h2>
<ul>
 <li><strong>Verification &amp; publishing turnaround:</strong> Submitted corrections are reviewed against primary statutory or agency sources within <strong>5 business days</strong>. Verified fixes are published to the site immediately and logged below.</li>
 <li><strong>Handling of prior editions:</strong> Paid workbooks are never silently overwritten. Each quarterly or major revision is added with a new dated filename while prior editions stay accessible for reference.</li>
</ul>

<h2>Published corrections &amp; change log</h2>
<table>
 <thead><tr><th>Date</th><th>Page</th><th>What we said</th><th>What is correct</th><th>Source</th></tr></thead>
 <tbody>
  {changelog_rows}
  <tr><td>{VERIFIED_ON}</td><td>Initial release</td><td>Edition {META["version"]} published</td><td>50 states classified; 14 deep-dived</td><td>Primary statutes &amp; agency pages</td></tr>
 </tbody>
</table>

<h2>Open source conflicts (Verify First)</h2>
<p>These {len(CONFLICTS)} items have conflicting published sources. We list them openly rather than guessing:</p>
<table>
 <thead><tr><th>State</th><th>Field</th><th>Source A</th><th>Source B</th></tr></thead>
 <tbody>{conflict_rows}</tbody>
</table>
"""
    write_file("corrections/index.html", render_page(
        "Corrections Log & $20 Accuracy Bounty — Septic Compliance",
        "Public corrections log, turnaround SLA, version archive policy, and open source conflicts for Septic Compliance.",
        "/corrections/", corr_body
    ))

    not_found = """<h1>Page not found</h1><p>Use the <a href="/inspection/lookup/">50-State Lookup Tool</a> or browse <a href="/inspection/">all 50 states</a>.</p>"""
    write_file("404.html", render_page("Page Not Found — Septic Compliance", "Page not found.", "/404.html", not_found))

# ============================================================ 9. SITEMAP, ROBOTS, HEADERS
def build_infra():
    urls_xml = "\n".join(
        f"  <url><loc>{esc(SITE_URL + u)}</loc><lastmod>{VERIFIED_ON}</lastmod></url>"
        for u in sorted(set(ALL_URLS))
    )
    write_file("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls_xml}\n</urlset>\n')
    write_file("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
    write_file("_headers", "/*\n  X-Content-Type-Options: nosniff\n  X-Frame-Options: DENY\n  Referrer-Policy: strict-origin-when-cross-origin\n")

def main():
    os.makedirs(DIST_DIR, exist_ok=True)
    build_home()
    build_inspection_hub()
    build_lookup()
    build_state_pages()
    build_wave1()
    build_finance()
    build_products()
    build_trust_pages()
    build_infra()
    print(f"Built {len(set(ALL_URLS))} pages into {DIST_DIR}")

if __name__ == "__main__":
    main()
