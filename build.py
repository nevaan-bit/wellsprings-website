#!/usr/bin/env python3
"""
Wellspring Water Filtration — static site builder.

Why a builder: the header, nav, footer, schema markup and the 10 city landing
pages are identical on every page. Editing them in 23 places by hand is how
sites drift. Edit them once here, run `python3 build.py`, and every page in the
site is regenerated.

The OUTPUT is plain static HTML with no dependencies — you can host it anywhere
(GoHighLevel, Netlify, Vercel, cPanel, S3) and hand-edit the built files later
if you want to stop using this script.

  python3 build.py            # build every page
  python3 build.py --serve    # build, then serve at http://localhost:8000
"""

import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, "content")

# ---------------------------------------------------------------------------
# BUSINESS FACTS — single source of truth. Change here, rebuild, done.
# ---------------------------------------------------------------------------
SITE = {
    "name": "Wellspring Water Filtration of St. Louis",
    "short_name": "Wellspring Water Filtration",
    "legal_name": "Wellspring Water Filtration LC",
    "slogan": "Premium Water. Honest Price.",
    "phone_display": "(636) 204-6233",
    "phone_href": "+16362046233",
    "email": "contact@wellspringswaters.com",
    "domain": "https://wellspringswaters.com",   # <- see README: singular vs plural decision
    "street": "2319 Eagles Glen Ct",             # <- NOT published on the site (service-area business)
    "city": "Chesterfield",
    "state": "MO",
    "zip": "63005",
    "hours": "24 hours a day, 7 days a week",
    "founded": "2026",
    "typical_price": "$3,000",
    "big_brand_price": "$10,000",
    "radius_miles": 30,
    "installers": 3,
    "install_hours": 2,
}

# The 10 published locations from the business summary.
CITIES = [
    {"slug": "chesterfield", "name": "Chesterfield", "county": "St. Louis County",
     "note": "Home base. Most Chesterfield homes are on Missouri American city water — hard, chlorinated, and rough on fixtures.",
     "water": "city", "neighbors": "Wildwood, Town and Country, Ballwin"},
    {"slug": "ballwin", "name": "Ballwin", "county": "St. Louis County",
     "note": "Ballwin homes see the same West County hardness. Scale on the water heater and spotty glassware are the usual first complaints.",
     "water": "city", "neighbors": "Ellisville, Manchester, Chesterfield"},
    {"slug": "ellisville", "name": "Ellisville", "county": "St. Louis County",
     "note": "A short drive from our Chesterfield base — same-day installs are routine here.",
     "water": "city", "neighbors": "Ballwin, Wildwood, Manchester"},
    {"slug": "wildwood", "name": "Wildwood", "county": "St. Louis County",
     "note": "Wildwood has a real mix of city water and private wells. Iron staining and sulfur smell are common on the well side.",
     "water": "mixed", "neighbors": "Chesterfield, Ellisville, Eureka"},
    {"slug": "manchester", "name": "Manchester", "county": "St. Louis County",
     "note": "Older housing stock means older plumbing — a whole-home filter protects what is already in the walls.",
     "water": "city", "neighbors": "Ballwin, Des Peres, Kirkwood"},
    {"slug": "town-and-country", "name": "Town and Country", "county": "St. Louis County",
     "note": "Larger homes usually need the XL system — 2 cu ft of media instead of 1.5 — to keep flow up across multiple baths.",
     "water": "city", "neighbors": "Chesterfield, Des Peres, Creve Coeur"},
    {"slug": "des-peres", "name": "Des Peres", "county": "St. Louis County",
     "note": "Quick access off Manchester Road. Most installs here wrap in about two hours.",
     "water": "city", "neighbors": "Kirkwood, Manchester, Town and Country"},
    {"slug": "creve-coeur", "name": "Creve Coeur", "county": "St. Louis County",
     "note": "City water with chlorine or chloramine — the catalytic carbon upgrade is worth asking about here.",
     "water": "city", "neighbors": "Town and Country, Maryland Heights, Ladue"},
    {"slug": "kirkwood", "name": "Kirkwood", "county": "St. Louis County",
     "note": "Beautiful older homes, and plenty of them still on original galvanized or copper runs.",
     "water": "city", "neighbors": "Des Peres, Webster Groves, Sunset Hills"},
    {"slug": "st-charles", "name": "St. Charles", "county": "St. Charles County",
     "note": "Across the river and well inside our radius. Both city water and well properties are common here.",
     "water": "mixed", "neighbors": "St. Peters, O'Fallon, Chesterfield"},
]

# Extra towns inside the drivable radius — listed, not given their own page yet.
EXTRA_TOWNS = ["Fenton", "Eureka", "Valley Park", "Clayton", "Ladue", "Webster Groves",
               "Sunset Hills", "Maryland Heights", "St. Peters", "O'Fallon"]

# ---------------------------------------------------------------------------
# Inline SVG icons (stroke-based, currentColor)
# ---------------------------------------------------------------------------
def _svg(paths, extra=""):
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"%s>%s</svg>' % (extra, paths))

ICONS = {
    "check": _svg('<path d="M20 6 9 17l-5-5"/>'),
    "check-circle": _svg('<circle cx="12" cy="12" r="9"/><path d="M8.5 12.2l2.4 2.4 4.6-4.8"/>'),
    "phone": _svg('<path d="M21.5 16.9v2.6a1.8 1.8 0 0 1-2 1.8 17.6 17.6 0 0 1-7.7-2.7 17.3 17.3 0 0 1-5.3-5.3A17.6 17.6 0 0 1 3.8 5.5a1.8 1.8 0 0 1 1.8-2h2.6a1.8 1.8 0 0 1 1.8 1.5c.1.9.3 1.7.6 2.6a1.8 1.8 0 0 1-.4 1.9l-1.1 1.1a14 14 0 0 0 5.3 5.3l1.1-1.1a1.8 1.8 0 0 1 1.9-.4c.8.3 1.7.5 2.6.6a1.8 1.8 0 0 1 1.5 1.9z"/>'),
    "mail": _svg('<rect x="2.5" y="4.5" width="19" height="15" rx="2.5"/><path d="m3 7 9 6 9-6"/>'),
    "pin": _svg('<path d="M20 10.5c0 6-8 11.5-8 11.5s-8-5.5-8-11.5a8 8 0 0 1 16 0z"/><circle cx="12" cy="10.2" r="2.8"/>'),
    "clock": _svg('<circle cx="12" cy="12" r="9"/><path d="M12 7v5.2l3.2 2"/>'),
    "drop": _svg('<path d="M12 2.7s6.5 6.2 6.5 10.8a6.5 6.5 0 0 1-13 0C5.5 8.9 12 2.7 12 2.7z"/>'),
    "shield": _svg('<path d="M12 22s8-3.6 8-9.6V5.6L12 2.6 4 5.6v6.8C4 18.4 12 22 12 22z"/><path d="m8.8 12.1 2.2 2.2 4.3-4.4"/>'),
    "wallet": _svg('<path d="M3 7.5A2.5 2.5 0 0 1 5.5 5H19a2 2 0 0 1 2 2v10a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17z"/><path d="M16.5 12.5h1.5"/><path d="M3 8.5h18"/>'),
    "wrench": _svg('<path d="M14.6 6.4a4.5 4.5 0 0 0 5.9 5.8l-8.3 8.3a2.6 2.6 0 0 1-3.7-3.7z"/><path d="M14.6 6.4 17.4 3.6"/>'),
    "flask": _svg('<path d="M9.5 3v6.2L4.8 17a2.4 2.4 0 0 0 2 3.6h10.4a2.4 2.4 0 0 0 2-3.6l-4.7-7.8V3"/><path d="M8.4 3h7.2"/><path d="M7.3 14.5h9.4"/>'),
    "home": _svg('<path d="M3.5 10.4 12 3.5l8.5 6.9"/><path d="M5.5 12v7.5a1.5 1.5 0 0 0 1.5 1.5h10a1.5 1.5 0 0 0 1.5-1.5V12"/>'),
    "leaf": _svg('<path d="M4 20c0-9 6-14 16-14 0 10-5 15-13 15H4z"/><path d="M9 15c2.5-3 5-4.6 8-5.6"/>'),
    "sun": _svg('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.2 4.2l1.5 1.5M18.3 18.3l1.5 1.5M2 12h2M20 12h2M4.2 19.8l1.5-1.5M18.3 5.7l1.5-1.5"/>'),
    "star": _svg('<path d="m12 3.5 2.7 5.5 6 .9-4.3 4.2 1 6-5.4-2.8-5.4 2.8 1-6L3.3 9.9l6-.9z"/>'),
    "badge": _svg('<circle cx="12" cy="9" r="6"/><path d="m8.5 14.2-1 7 4.5-2.6 4.5 2.6-1-7"/>'),
    "truck": _svg('<path d="M2.5 6.5h11v10h-11z"/><path d="M13.5 10h3.6l2.9 3v3.5h-6.5z"/><circle cx="7" cy="18.5" r="1.8"/><circle cx="16.5" cy="18.5" r="1.8"/>'),
    "bolt": _svg('<path d="M13.5 2.5 4.8 13.2h6l-1.3 8.3 8.7-10.7h-6z"/>'),
    "calendar": _svg('<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 9.8h17M8.5 3v4M15.5 3v4"/>'),
    "refresh": _svg('<path d="M20.5 12a8.5 8.5 0 1 1-2.6-6.1"/><path d="M20.5 4v5h-5"/>'),
    "chat": _svg('<path d="M20.5 12.5a7.5 7.5 0 0 1-7.5 7.5 8 8 0 0 1-3.4-.7L4.5 21l1.7-4.6A7.5 7.5 0 1 1 20.5 12.5z"/>'),
    "chevron": _svg('<path d="m6 9 6 6 6-6"/>'),
    "arrow": _svg('<path d="M5 12h14M13 6l6 6-6 6"/>'),
}

# ---------------------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------------------
SERVICES = [
    ("whole-home-filtration.html", "Whole-Home Filtration", "City water — the main system"),
    ("well-water-treatment.html", "Well Water Treatment", "Iron, sulfur, air &amp; peroxide injection"),
    ("water-softeners.html", "Water Softeners", "Hard water, scale and spotting"),
    ("salt-free-conditioners.html", "Salt-Free Conditioners", "Scale control without salt"),
    ("drinking-water.html", "Reverse Osmosis Drinking Water", "Free with every whole-home install"),
    ("uv-purification.html", "UV Purification", "Bacteria and virus protection"),
    ("free-water-test.html", "Free Water Test", "Know what is in your water first"),
]

NAV = [
    {"type": "menu", "label": "Systems", "items": SERVICES + [("systems.html", "All Systems &amp; Equipment", "The full catalog")]},
    {"type": "link", "label": "Why Wellspring", "href": "why-wellspring.html"},
    {"type": "link", "label": "Our Story", "href": "our-story.html"},
    {"type": "link", "label": "Service Areas", "href": "service-areas.html"},
    {"type": "link", "label": "FAQ", "href": "faq.html"},
]


def rel(depth):
    return "../" * depth


def build_nav(depth, current):
    b = rel(depth)
    out = ['<nav class="nav" id="site-nav" aria-label="Main">']
    for entry in NAV:
        if entry["type"] == "menu":
            open_items = "".join(
                '<a href="%s%s">%s<span>%s</span></a>' % (b, href, label, sub)
                for href, label, sub in entry["items"]
            )
            out.append(
                '<div class="nav__item">'
                '<button class="nav__link" type="button" aria-expanded="false">%s'
                '<svg class="nav__caret" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" '
                'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>'
                '</button><div class="nav__menu">%s</div></div>' % (entry["label"], open_items)
            )
        else:
            aria = ' aria-current="page"' if entry["href"] == current else ""
            out.append('<a class="nav__link" href="%s%s"%s>%s</a>' % (b, entry["href"], aria, entry["label"]))
    out.append(
        '<div class="mobile-cta">'
        '<a class="btn btn--primary" href="%scontact.html">Book a Free Water Test</a>'
        '<a class="btn btn--ghost" href="tel:%s">Call %s</a>'
        '</div>' % (b, SITE["phone_href"], SITE["phone_display"])
    )
    out.append("</nav>")
    return "".join(out)


def build_header(depth, current):
    b = rel(depth)
    return """<div class="topbar">
  <div class="wrap">
    <span><strong>Serving West St. Louis County</strong> &amp; St. Charles</span>
    <span class="dot hide-sm">&bull;</span>
    <span class="hide-sm">Open 24/7 &mdash; same-day installs available</span>
    <span class="dot hide-sm">&bull;</span>
    <span><a href="tel:{phone_href}">{phone_display}</a></span>
  </div>
</div>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="{b}index.html" aria-label="{name} home">
      <img class="brand__mark" src="{b}assets/img/logo.svg" alt="" width="46" height="46">
      <span class="brand__text">
        <span class="brand__name">Wellspring Water</span>
        <span class="brand__sub">Filtration &bull; St. Louis</span>
      </span>
    </a>
    {nav}
    <div class="header-cta">
      <a class="header-phone" href="tel:{phone_href}">{phone_icon}{phone_display}</a>
      <a class="btn btn--primary btn--sm" href="{b}contact.html">Free Water Test</a>
    </div>
    <button class="nav-toggle" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="site-nav"><span></span></button>
  </div>
</header>""".format(
        b=b, nav=build_nav(depth, current), name=SITE["name"],
        phone_href=SITE["phone_href"], phone_display=SITE["phone_display"],
        phone_icon=ICONS["phone"],
    )


def build_footer(depth):
    b = rel(depth)
    service_links = "".join('<li><a href="%s%s">%s</a></li>' % (b, h, l) for h, l, _ in SERVICES)
    area_links = "".join('<li><a href="%sareas/%s.html">%s</a></li>' % (b, c["slug"], c["name"]) for c in CITIES[:6])
    return """<footer class="site-footer">
  <div class="wrap">
    <div class="footer-grid">
      <div>
        <div class="footer-brand">
          <img src="{b}assets/img/logo-mono-white.svg" alt="" width="44" height="44" style="width:44px">
          <span class="brand__text">
            <span class="brand__name">Wellspring Water</span>
            <span class="brand__sub">Filtration &bull; St. Louis</span>
          </span>
        </div>
        <p>Whole-home water filtration, softeners, well water treatment and reverse osmosis drinking water for West St.&nbsp;Louis County. The same NSF-certified equipment the national brands install &mdash; without the commission-driven price tag.</p>
        <p class="tiny" style="margin-top:14px;opacity:.7">{legal_name} &bull; Licensed plumbers on every install &bull; Residential only</p>
      </div>
      <div>
        <h4>Systems</h4>
        <ul>{service_links}<li><a href="{b}systems.html">All equipment</a></li></ul>
      </div>
      <div>
        <h4>Company</h4>
        <ul>
          <li><a href="{b}why-wellspring.html">Why Wellspring</a></li>
          <li><a href="{b}our-story.html">Our story</a></li>
          <li><a href="{b}service-areas.html">Service areas</a></li>
          <li><a href="{b}faq.html">FAQ</a></li>
          <li><a href="{b}contact.html">Book a free water test</a></li>
        </ul>
        <h4 style="margin-top:26px">Areas</h4>
        <ul>{area_links}<li><a href="{b}service-areas.html">See all 10 &rarr;</a></li></ul>
      </div>
      <div>
        <h4>Get in touch</h4>
        <div class="footer-contact">
          <div>{phone_icon}<a href="tel:{phone_href}"><strong>{phone_display}</strong></a></div>
          <div>{mail_icon}<a href="mailto:{email}">{email}</a></div>
          <div>{pin_icon}<span>Chesterfield, MO &mdash; mobile service across a {radius}-mile radius</span></div>
          <div>{clock_icon}<span>Open {hours}</span></div>
        </div>
        <a class="btn btn--accent btn--sm" href="{b}contact.html" style="margin-top:20px">Book a Free Water Test</a>
      </div>
    </div>
    <div class="footer-bottom">
      <span>&copy; <span data-year>2026</span> {legal_name}. All rights reserved.</span>
      <span>{slogan}</span>
    </div>
  </div>
</footer>
<div class="callbar">
  <a href="tel:{phone_href}">{phone_icon}Call Now</a>
  <a href="{b}contact.html">{flask_icon}Free Water Test</a>
</div>""".format(
        b=b, service_links=service_links, area_links=area_links,
        legal_name=SITE["legal_name"], slogan=SITE["slogan"],
        phone_icon=ICONS["phone"], mail_icon=ICONS["mail"], pin_icon=ICONS["pin"],
        clock_icon=ICONS["clock"], flask_icon=ICONS["flask"],
        phone_href=SITE["phone_href"], phone_display=SITE["phone_display"],
        email=SITE["email"], hours=SITE["hours"], radius=SITE["radius_miles"],
    )


# ---------------------------------------------------------------------------
# Structured data
# ---------------------------------------------------------------------------
def local_business_schema(area_name=None):
    """LocalBusiness JSON-LD. Address is intentionally city/region only —
    the business runs as a service-area business and the street address must
    stay unpublished (see README launch checklist)."""
    data = {
        "@context": "https://schema.org",
        "@type": "HomeAndConstructionBusiness",
        "@id": SITE["domain"] + "/#business",
        "name": SITE["name"],
        "legalName": SITE["legal_name"],
        "slogan": SITE["slogan"],
        "url": SITE["domain"] + "/",
        "telephone": SITE["phone_display"],
        "email": SITE["email"],
        "image": SITE["domain"] + "/assets/img/logo.svg",
        "logo": SITE["domain"] + "/assets/img/logo.svg",
        "priceRange": "$$",
        "address": {
            "@type": "PostalAddress",
            "addressLocality": SITE["city"],
            "addressRegion": SITE["state"],
            "postalCode": SITE["zip"],
            "addressCountry": "US",
        },
        "openingHoursSpecification": [{
            "@type": "OpeningHoursSpecification",
            "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
            "opens": "00:00", "closes": "23:59",
        }],
        "areaServed": [{"@type": "City", "name": c["name"], "addressRegion": "MO"} for c in CITIES],
        "hasOfferCatalog": {
            "@type": "OfferCatalog",
            "name": "Water filtration services",
            "itemListElement": [
                {"@type": "Offer", "itemOffered": {"@type": "Service", "name": label}}
                for _, label, _ in SERVICES
            ],
        },
    }
    if area_name:
        data["@id"] = SITE["domain"] + "/#business-" + area_name.lower().replace(" ", "-")
        data["areaServed"] = [{"@type": "City", "name": area_name, "addressRegion": "MO"}]
    return data


def faq_schema(pairs):
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in pairs
        ],
    }


def breadcrumb_schema(trail):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name,
             "item": SITE["domain"] + "/" + href}
            for i, (name, href) in enumerate(trail)
        ],
    }


def jsonld(obj):
    return '<script type="application/ld+json">%s</script>' % json.dumps(obj, separators=(",", ":"))


# ---------------------------------------------------------------------------
# Page shell
# ---------------------------------------------------------------------------
PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{canonical}">
<meta name="theme-color" content="#1D3E6E">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="geo.region" content="US-MO">
<meta name="geo.placename" content="Chesterfield, Missouri">

<meta property="og:type" content="website">
<meta property="og:site_name" content="{site_name}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{domain}/assets/img/og-image.png">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{description}">
<meta name="twitter:image" content="{domain}/assets/img/og-image.png">

<link rel="icon" href="{b}assets/img/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{b}assets/img/favicon.svg">

<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600;9..144,700&family=Inter:wght@400..800&display=swap">
<link rel="stylesheet" href="{b}assets/css/style.css">
{schema}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{header}
<main id="main">
{body}
</main>
{footer}
<script src="{b}assets/js/main.js" defer></script>
</body>
</html>
"""


def render_page(*, out_path, title, description, body, schema_objs=None, current=""):
    depth = out_path.count("/")
    b = rel(depth)
    canonical = SITE["domain"] + "/" + ("" if out_path == "index.html" else out_path)
    schema = "\n".join(jsonld(o) for o in (schema_objs or []))
    html = PAGE.format(
        title=title, description=description, canonical=canonical,
        site_name=SITE["name"], domain=SITE["domain"], b=b,
        schema=schema, header=build_header(depth, current),
        body=body, footer=build_footer(depth),
    )
    full = os.path.join(ROOT, out_path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(html)
    return out_path


# ---------------------------------------------------------------------------
# Content fragments: content/<name>.html with a small front-matter block
# ---------------------------------------------------------------------------
FM_RE = re.compile(r"^---\n(.*?)\n---\n", re.S)


def load_fragment(name):
    path = os.path.join(CONTENT, name + ".html")
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    m = FM_RE.match(raw)
    meta = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        raw = raw[m.end():]
    return meta, raw


TOKENS = {
    "{{PHONE}}": SITE["phone_display"],
    "{{PHONE_HREF}}": SITE["phone_href"],
    "{{EMAIL}}": SITE["email"],
    "{{SLOGAN}}": SITE["slogan"],
    "{{HOURS}}": SITE["hours"],
    "{{TYPICAL_PRICE}}": SITE["typical_price"],
    "{{BIG_PRICE}}": SITE["big_brand_price"],
    "{{RADIUS}}": str(SITE["radius_miles"]),
    "{{INSTALLERS}}": str(SITE["installers"]),
    "{{INSTALL_HOURS}}": str(SITE["install_hours"]),
}


def expand(html):
    for k, v in TOKENS.items():
        html = html.replace(k, v)
    for key, svg in ICONS.items():
        html = html.replace("{{icon:%s}}" % key, svg)
    return html


# ---------------------------------------------------------------------------
# Shared FAQ content (used on faq.html, home page and for schema)
# ---------------------------------------------------------------------------
FAQS = [
    ("How much does a whole-house water filtration system cost in St. Louis?",
     "Most whole-home installs land around $3,000 fully installed. A comparable system from a national brand with a commissioned salesperson typically quotes $8,000 to $10,000 for the same NSF-certified, grade-one equipment. We give you the exact number after a free in-home water test — no pressure, no sitting through a two-hour presentation."),
    ("Why are you so much cheaper than Culligan or Kinetico?",
     "There is no trick and no lesser equipment. The difference is our cost structure: we pay no sales commissions, run no branded truck fleet, and carry no corporate overhead. A commissioned rep can take 20 to 30 percent of a job on their own. We removed that layer and passed it to you. Think of it as the Honda to their Lamborghini — same reliability, honest price."),
    ("Do I really get a reverse osmosis drinking water system for free?",
     "Yes. Every whole-house filtration install includes an under-sink reverse osmosis drinking water system at no extra charge, installed at the same visit. It is not a coupon or a rebate — it is included."),
    ("How long does the installation take?",
     "About two hours for a typical whole-home system. We can usually book and install the same day. You do not need to take a full day off work."),
    ("Do I have to pay a deposit?",
     "No. You pay nothing up front. Payment is due after the work is done and you have seen it working. Financing is available if you would rather spread it out."),
    ("What if I do not like it?",
     "You have 30 days. If you are not satisfied in the first month, we refund you in full. Very few companies in this trade will put that in writing — we do."),
    ("Is the equipment actually NSF certified?",
     "Yes. We install NSF-certified, grade-one equipment from a BBB-accredited manufacturer — the same class of components the national brands use. We will show you the certifications during the free water test."),
    ("Do you work on well water?",
     "Yes. Well water is a specialty. We handle iron, sulfur smell and staining with air injection (AIO) systems, Katalox media, and for the heaviest cases a hydrogen peroxide injection system."),
    ("Do you service systems another company installed?",
     "No. We service the systems we install, and we back them. We do not take over another company's equipment."),
    ("Do you deliver salt?",
     "No. Softener salt is inexpensive and available at any hardware or grocery store, so customers buy their own rather than paying a delivery markup."),
    ("Do you do commercial work or general plumbing?",
     "No. We are residential water filtration only. No water heaters, no drain work, no commercial buildings. Doing one thing is how we stay good at it."),
    ("What areas do you serve?",
     "We are based in Chesterfield and serve a 30-mile radius across West St. Louis County and St. Charles County — including Ballwin, Ellisville, Wildwood, Manchester, Town and Country, Des Peres, Creve Coeur, Kirkwood and St. Charles."),
    ("How is the water test free — what is the catch?",
     "There isn't one. We test your water in your home, show you the results, and tell you what you actually need — which is sometimes less than you expected. If you want a system, we quote it. If you don't, we shake hands and leave."),
    ("Who actually does the installation?",
     "Licensed plumbers. All three of our installers are licensed and they do every job. You will never be handed off to a commissioned salesperson who has never touched a pipe."),
]


def faq_block(items, limit=None):
    rows = items[:limit] if limit else items
    out = ['<div class="faq">']
    for q, a in rows:
        out.append('<details><summary>%s</summary><div><p>%s</p></div></details>' % (q, a))
    out.append("</div>")
    return "".join(out)


# ---------------------------------------------------------------------------
# City landing pages
# ---------------------------------------------------------------------------
CITY_BODY = """
<section class="pagehero">
  <div class="wrap">
    <p class="crumbs"><a href="../index.html">Home</a><span>/</span><a href="../service-areas.html">Service Areas</a><span>/</span>{name}</p>
    <h1>Water Filtration in {name}, MO</h1>
    <p class="lede">Whole-home filtration, water softeners, well water treatment and reverse osmosis drinking water for {name} homeowners &mdash; installed by licensed plumbers, usually the same day, for around {typical} instead of the {big} the national brands quote.</p>
    <div class="btn-row">
      <a class="btn btn--onnavy btn--lg" href="../contact.html">Book a Free Water Test</a>
      <a class="btn btn--onnavy-ghost btn--lg" href="tel:{phone_href}">{phone_icon}{phone}</a>
    </div>
  </div>
</section>

<section class="trustbar section--tight">
  <div class="wrap">
    <div class="trustbar__grid">
      <div class="trustbar__item">{ck}<div><strong>Free water test in {name}</strong><span>Before any quote, no obligation</span></div></div>
      <div class="trustbar__item">{ck}<div><strong>~2 hour install</strong><span>Same-day booking available</span></div></div>
      <div class="trustbar__item">{ck}<div><strong>$0 deposit</strong><span>Pay after the work is done</span></div></div>
      <div class="trustbar__item">{ck}<div><strong>Free RO drinking system</strong><span>With every whole-home install</span></div></div>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="split">
      <div>
        <p class="eyebrow">{name} &bull; {county}</p>
        <h2>What we see in {name} water</h2>
        <p>{note}</p>
        <p>{water_copy}</p>
        <p>Every job starts the same way: we come to your {name} home, test the water in front of you, and tell you what you actually need. Sometimes that is a full dual-tank system. Sometimes it is a single tank and a drinking water unit. We would rather sell you the right thing once than the biggest thing available.</p>
        <div class="btn-row" style="margin-top:26px">
          <a class="btn btn--primary" href="../contact.html">Get my free water test</a>
          <a class="textlink" href="../why-wellspring.html">Why we cost less</a>
        </div>
      </div>
      <div>
        <div class="card card--cream">
          <h3>Serving {name} from Chesterfield</h3>
          <ul class="ticks" style="margin-top:18px">
            <li>{ck}<div><b>Minutes away</b><span>{name} sits well inside our {radius}-mile service radius, so same-day install slots are realistic.</span></div></li>
            <li>{ck}<div><b>Licensed plumbers</b><span>All {installers} of our installers are licensed. No commissioned salespeople.</span></div></li>
            <li>{ck}<div><b>Also nearby</b><span>{neighbors}</span></div></li>
            <li>{ck}<div><b>Open 24/7</b><span>Call or book any time &mdash; including evenings and weekends.</span></div></li>
          </ul>
          <a class="btn btn--accent" href="tel:{phone_href}" style="margin-top:24px">Call {phone}</a>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="section section--cream">
  <div class="wrap">
    <div class="section-head center">
      <p class="eyebrow">Systems we install in {name}</p>
      <h2>Pick the problem. We will handle the equipment.</h2>
      <p class="lede">Every whole-home install includes a reverse osmosis drinking water system at the kitchen sink, free.</p>
    </div>
    <div class="grid grid-3">
      <article class="card card--hover">
        <div class="card__icon">{drop}</div>
        <h3>Whole-home filtration</h3>
        <p>Chlorine, chloramine, taste, odour and sediment removed for every tap in the house. City water's main fix.</p>
        <a class="textlink" href="../whole-home-filtration.html">Whole-home systems</a>
      </article>
      <article class="card card--hover">
        <div class="card__icon">{home}</div>
        <h3>Water softeners</h3>
        <p>Ends scale on fixtures, spotting on glassware and the film on your skin after a shower.</p>
        <a class="textlink" href="../water-softeners.html">Softener options</a>
      </article>
      <article class="card card--hover">
        <div class="card__icon">{flask}</div>
        <h3>Well water treatment</h3>
        <p>Iron staining, rotten-egg sulfur smell and bacteria &mdash; air injection, Katalox and peroxide systems.</p>
        <a class="textlink" href="../well-water-treatment.html">Well water systems</a>
      </article>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="section-head center">
      <p class="eyebrow">Honest price</p>
      <h2>What a {name} install actually costs</h2>
      <p class="lede">Same NSF-certified, grade-one equipment. Different cost structure.</p>
    </div>
    <div class="pricestrip">
      <div><div class="big is-them">{big}</div><div class="cap">Typical national-brand quote for a comparable system</div></div>
      <div class="is-us"><div class="big">{typical}</div><div class="cap">Typical Wellspring install, all in</div></div>
      <div><div class="big">$0</div><div class="cap">Deposit &mdash; and the RO drinking system is included</div></div>
    </div>
    <p class="tiny muted center" style="margin-top:18px;max-width:70ch;margin-inline:auto">Figures are typical ranges, not a quote. Final price depends on your water test results, home size and plumbing. You get the exact number in writing before any work starts.</p>
  </div>
</section>

<section class="section section--navy">
  <div class="wrap">
    <div class="section-head center">
      <p class="eyebrow">The guarantee stack</p>
      <h2>Six reasons a new company is safe to hire</h2>
    </div>
    <div class="guarantees">
      <div class="guarantee">{shield}<strong>Warranty on equipment</strong><p>Limited lifetime coverage on tanks and control valves.</p></div>
      <div class="guarantee">{wrench}<strong>1-year labour warranty</strong><p>If our installation work has an issue, we come back and fix it.</p></div>
      <div class="guarantee">{refresh}<strong>30-day money back</strong><p>Not happy in the first month? Full refund. In writing.</p></div>
      <div class="guarantee">{home}<strong>Transferable warranty</strong><p>Sell the house and the coverage goes with it &mdash; a genuine selling point.</p></div>
      <div class="guarantee">{wallet}<strong>No deposit</strong><p>You pay nothing until the system is installed and running.</p></div>
      <div class="guarantee">{flask}<strong>Free water test</strong><p>We test before we quote. You see the numbers we see.</p></div>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap wrap--narrow">
    <div class="section-head center">
      <p class="eyebrow">{name} questions</p>
      <h2>Straight answers</h2>
    </div>
    {faqs}
    <p class="center" style="margin-top:28px"><a class="textlink" href="../faq.html">Read all frequently asked questions</a></p>
  </div>
</section>

<section class="section section--tight">
  <div class="wrap">
    <div class="ctaband">
      <div>
        <h2>Find out what is in your {name} water</h2>
        <p>Free in-home test, honest read on what you need, exact price in writing. No deposit, no pressure, no two-hour sales pitch.</p>
      </div>
      <div class="btn-row">
        <a class="btn btn--onnavy btn--lg" href="../contact.html">Book the free test</a>
        <a class="btn btn--onnavy-ghost btn--lg" href="tel:{phone_href}">{phone}</a>
      </div>
    </div>
  </div>
</section>

<section class="section--cream section--tight">
  <div class="wrap center">
    <p class="eyebrow" style="justify-content:center">Also serving</p>
    <div class="arealist" style="justify-content:center">{other_areas}</div>
  </div>
</section>
"""

WATER_COPY = {
    "city": "On city water the usual culprits are chlorine or chloramine used for disinfection, hardness minerals that scale up your water heater and fixtures, and whatever the last few hundred feet of old pipe adds on the way in. A whole-home filter plus softening handles all three at the point where water enters the house, so every tap benefits &mdash; not just the kitchen.",
    "mixed": "Because this area has both city water and private wells, the right system genuinely depends on the address. Well properties often need iron and sulfur treatment before anything else; city-water homes are usually a filtration-plus-softening job. That is exactly why we test first instead of quoting off a price list.",
}


def build_city_pages():
    built = []
    for c in CITIES:
        others = "".join(
            '<a href="%s.html">%s%s</a>' % (o["slug"], ICONS["pin"], o["name"])
            for o in CITIES if o["slug"] != c["slug"]
        )
        city_faqs = [
            ("Do you install water filtration systems in %s?" % c["name"],
             "Yes. %s is inside our %s-mile service radius from Chesterfield, and we book same-day installs there regularly. Whole-home filtration, softeners, well water treatment and reverse osmosis drinking water are all available." % (c["name"], SITE["radius_miles"])),
            ("How much is a whole-house system in %s?" % c["name"],
             "Most %s installs land around %s fully installed, versus roughly %s for a comparable system from a national brand. You get the exact figure after a free in-home water test." % (c["name"], SITE["typical_price"], SITE["big_brand_price"])),
            ("Can you come out same day in %s?" % c["name"],
             "Often, yes. We are open 24/7 for booking and %s is a short drive from our Chesterfield base. A typical install takes about two hours." % c["name"]),
            ("Is the free water test really free in %s?" % c["name"],
             "Yes. We test your water in your home, show you the results and explain what they mean. There is no charge and no obligation to buy anything."),
        ]
        body = CITY_BODY.format(
            name=c["name"], county=c["county"], note=c["note"],
            water_copy=WATER_COPY[c["water"]], neighbors=c["neighbors"],
            typical=SITE["typical_price"], big=SITE["big_brand_price"],
            phone=SITE["phone_display"], phone_href=SITE["phone_href"],
            radius=SITE["radius_miles"], installers=SITE["installers"],
            phone_icon=ICONS["phone"], ck=ICONS["check-circle"], drop=ICONS["drop"],
            home=ICONS["home"], flask=ICONS["flask"], shield=ICONS["shield"],
            wrench=ICONS["wrench"], refresh=ICONS["refresh"], wallet=ICONS["wallet"],
            faqs=faq_block(city_faqs), other_areas=others,
        )
        out = render_page(
            out_path="areas/%s.html" % c["slug"],
            title="Water Filtration in %s, MO | Wellspring Water" % c["name"],
            description="Whole-home water filtration, softeners and well water treatment in %s, MO. Free water test, ~2 hour install, no deposit. Call %s." % (c["name"], SITE["phone_display"]),
            body=body,
            schema_objs=[
                local_business_schema(c["name"]),
                faq_schema(city_faqs),
                breadcrumb_schema([("Home", ""), ("Service Areas", "service-areas.html"), (c["name"], "areas/%s.html" % c["slug"])]),
            ],
        )
        built.append(out)
    return built


# ---------------------------------------------------------------------------
# Page manifest — title/description live here, body lives in content/
# ---------------------------------------------------------------------------
# Titles are kept at or under ~62 characters so Google doesn't truncate them.
PAGES = [
    ("index", "index.html",
     "Water Filtration St. Louis | Whole-House Systems ~$3,000",
     "Whole-house water filtration, softeners and well water treatment for West St. Louis County. Free water test, ~2 hour install, no deposit, free RO system."),
    ("systems", "systems.html",
     "Water Filtration Systems &amp; Equipment | Wellspring St. Louis",
     "Every system we install &mdash; whole-home mixed bed and dual tank, catalytic carbon, well water iron breaker AIO, softeners, salt-free, UV and reverse osmosis."),
    ("whole-home-filtration", "whole-home-filtration.html",
     "Whole House Water Filtration Install | St. Louis | Wellspring",
     "Whole-house water filtration installed in about two hours for around $3,000. NSF-certified media, licensed plumbers, free RO system, 30-day money back."),
    ("well-water-treatment", "well-water-treatment.html",
     "Well Water Treatment St. Louis | Iron &amp; Sulfur Removal",
     "Iron staining, sulfur smell and bacteria in well water &mdash; treated with air injection, Katalox and peroxide systems. Free well water test in St. Louis."),
    ("water-softeners", "water-softeners.html",
     "Water Softener Installation St. Louis | Wellspring",
     "Water softener installation across West St. Louis County. Ends scale, spotting and film from hard water. NSF-certified resin, no deposit, free water test."),
    ("salt-free-conditioners", "salt-free-conditioners.html",
     "Salt-Free Water Conditioners | St. Louis | Wellspring",
     "Salt-free water conditioners for St. Louis homes wanting scale control without sodium, salt or a drain line. Free water test to see if it is the right fit."),
    ("drinking-water", "drinking-water.html",
     "Reverse Osmosis Drinking Water | St. Louis | Wellspring",
     "Under-sink reverse osmosis drinking water &mdash; 5-stage tank and 7-stage tankless with alkaline filter. Free with every whole-house install in St. Louis."),
    ("uv-purification", "uv-purification.html",
     "UV Water Purification Install | St. Louis | Wellspring",
     "UV purification for well water and any home wanting bacteria protection without chemicals. Installed with your filtration system by licensed plumbers."),
    ("free-water-test", "free-water-test.html",
     "Free In-Home Water Test | St. Louis | Wellspring",
     "Free in-home water test across West St. Louis County. We test hardness, chlorine, iron and TDS, show you the results, and tell you what you actually need."),
    ("why-wellspring", "why-wellspring.html",
     "Why We Cost 2-3x Less Than the Big Water Brands | Wellspring",
     "Same NSF-certified grade-one equipment as the national brands, 2-3x cheaper. No sales commissions, no fleet overhead. Here is where the difference comes from."),
    ("our-story", "our-story.html",
     "Our Story | Wellspring Water Filtration of St. Louis",
     "We started Wellspring because the owner was a customer first &mdash; bad water at home, a system installed himself, and a hard look at what the big brands charge."),
    ("service-areas", "service-areas.html",
     "Service Areas | Water Filtration West St. Louis County",
     "Based in Chesterfield, serving a 30-mile radius: Ballwin, Ellisville, Wildwood, Manchester, Town and Country, Des Peres, Creve Coeur, Kirkwood, St. Charles."),
    ("faq", "faq.html",
     "Water Filtration FAQ | Cost, Warranty, Install | Wellspring",
     "Straight answers on cost, why we are cheaper than the national brands, install time, warranties, the 30-day money-back guarantee and well water."),
    ("contact", "contact.html",
     "Book a Free Water Test | Wellspring Water St. Louis",
     "Book a free in-home water test in West St. Louis County. Call (636) 204-6233 any time, or send the form and we will call you back. No deposit, no pressure."),
]


def build_pages():
    built = []
    for frag, out_path, title, desc in PAGES:
        meta, body = load_fragment(frag)
        body = expand(body)
        body = body.replace("{{FAQ_ALL}}", faq_block(FAQS))
        body = body.replace("{{FAQ_HOME}}", faq_block(FAQS, limit=6))
        body = body.replace("{{AREA_LINKS}}", "".join(
            '<a href="areas/%s.html">%s%s</a>' % (c["slug"], ICONS["pin"], c["name"]) for c in CITIES))
        body = body.replace("{{EXTRA_TOWNS}}", ", ".join(EXTRA_TOWNS))

        schemas = [local_business_schema()]
        if frag in ("faq", "index"):
            schemas.append(faq_schema(FAQS if frag == "faq" else FAQS[:6]))
        if out_path != "index.html":
            schemas.append(breadcrumb_schema([("Home", ""), (meta.get("crumb", title.split("|")[0].strip()), out_path)]))

        built.append(render_page(
            out_path=out_path, title=title, description=desc, body=body,
            schema_objs=schemas, current=out_path,
        ))
    return built


# ---------------------------------------------------------------------------
# sitemap.xml + robots.txt
# ---------------------------------------------------------------------------
def build_sitemap(paths):
    urls = []
    for p in paths:
        loc = SITE["domain"] + "/" + ("" if p == "index.html" else p)
        pri = "1.0" if p == "index.html" else ("0.8" if "/" not in p else "0.7")
        urls.append("  <url><loc>%s</loc><changefreq>monthly</changefreq><priority>%s</priority></url>" % (loc, pri))
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
           + "\n".join(urls) + "\n</urlset>\n")
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(xml)

    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE["domain"])


# ---------------------------------------------------------------------------
def main():
    pages = build_pages()
    pages += build_city_pages()
    build_sitemap(pages)
    print("Built %d pages:" % len(pages))
    for p in pages:
        print("  ", p)
    print("   sitemap.xml, robots.txt")

    if "--serve" in sys.argv:
        import http.server, socketserver, functools
        os.chdir(ROOT)
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
        with socketserver.TCPServer(("", 8000), handler) as httpd:
            print("\nServing at http://localhost:8000 — Ctrl+C to stop")
            httpd.serve_forever()


if __name__ == "__main__":
    main()
