#!/usr/bin/env python3
"""Builds the treatment pages, 404 page and sitemap from index.html + tools/treatments.py.

Run from the site folder:  python3 tools/build.py
The homepage (index.html) is the source for the shared header, footer and icons.
"""
import html, json, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from treatments import TREATMENTS

SITE = "https://agarwaldentalcentre.in"
TODAY = datetime.date.today().isoformat()
WA_NUM = "918595511832"
BY_SLUG = {t["slug"]: t for t in TREATMENTS}

def plain(s):  # strip tags + entities, for meta/schema
    return html.unescape(re.sub(r"<[^>]+>", "", s))

def wa(msg):
    from urllib.parse import quote
    return f"https://wa.me/{WA_NUM}?text={quote(msg)}"

home_path = os.path.join(ROOT, "index.html")
home = open(home_path, encoding="utf-8").read()

# ---------- 1. keep homepage links + footer list in sync (idempotent) ----------
foot_list = "\n".join(f'          <li><a href="/{t["slug"]}/">{t["short"]}</a></li>' for t in TREATMENTS)
foot_block = ("<!-- treatments-list -->\n      <div>\n        <h4>Treatments</h4>\n        <ul class=\"foot-treat\">\n"
              + foot_list + "\n        </ul>\n      </div>\n      <!-- /treatments-list -->")
if "<!-- treatments-list -->" in home:
    home = re.sub(r"<!-- treatments-list -->.*?<!-- /treatments-list -->", foot_block, home, flags=re.S)
else:  # insert after the brand column
    home = re.sub(r'(<div class="foot-brand">.*?</div>\n)', r"\1      " + foot_block.replace("\\", "\\\\") + "\n", home, count=1, flags=re.S)

# homepage service cards -> "Learn more" links (card h3 text -> page)
CARD_TO_SLUG = {
    "Preventive Care": "teeth-cleaning", "Fillings &amp; Root Canal": "root-canal-treatment",
    "Crowns &amp; Bridges": "dental-crowns-and-bridges", "Dental Implants": "dental-implants",
    "Dentures": "dentures", "Cosmetic Dentistry": "teeth-whitening", "Braces &amp; Aligners": "braces-and-aligners",
    "Gum Care": "gum-treatment", "Oral Surgery": "tooth-extraction", "Children's Dentistry": "kids-dentist",
    "Emergency Care": "emergency-dentist",
}
def link_card(m):
    block = m.group(0)
    h3 = re.search(r"<h3>(?:<a [^>]*>)?(.*?)(?:</a>)?</h3>", block).group(1)
    slug = CARD_TO_SLUG.get(h3)
    if not slug:
        return block
    block = re.sub(r"<h3>(?:<a [^>]*>)?(.*?)(?:</a>)?</h3>", rf'<h3><a href="/{slug}/">\1</a></h3>', block, count=1)
    if 'class="svc-more"' not in block:
        block = re.sub(r'(\s*)(<a class="svc-link")',
                       rf'\1<div class="svc-actions"><a class="svc-more" href="/{slug}/">Learn more →</a>\2', block, count=1)
        block = re.sub(r'(Ask about this</a>)', r"\1</div>", block, count=1)
    return block
home = re.sub(r'<article class="svc".*?</article>', link_card, home, flags=re.S)
open(home_path, "w", encoding="utf-8").write(home)

# ---------- 2. shared fragments from the homepage ----------
def grab(start, end):
    i = home.index(start); j = home.index(end, i) + len(end)
    return home[i:j]
ICONS  = grab("<!-- Reusable icons -->", "</svg>\n")
HEADER = grab("<header>", "</header>")
FOOTER = grab("<footer>", "</footer>")
FAB    = grab('<a class="fab"', "</a>")
MBAR   = grab('<nav class="mbar"', "</nav>")
def to_sub(frag):  # in-page anchors -> homepage anchors
    frag = frag.replace('href="#top"', 'href="/"')
    return re.sub(r'href="#([a-z]+)"', r'href="/#\1"', frag)
HEADER, FOOTER = to_sub(HEADER), to_sub(FOOTER)
HEAD_COMMON = """<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="theme-color" content="#0f766e">
<meta name="geo.region" content="IN-DL">
<meta name="geo.placename" content="Dilshad Garden, Delhi">
<link rel="icon" type="image/svg+xml" href="/logo/agarwal-dental-icon-tile.svg">
<link rel="icon" type="image/png" sizes="32x32" href="/logo/favicon-32.png">
<link rel="apple-touch-icon" href="/logo/apple-touch-icon.png">
<link rel="preload" as="font" type="font/woff2" href="/fonts/inter-latin.woff2" crossorigin>
<link rel="preload" as="font" type="font/woff2" href="/fonts/fraunces-latin.woff2" crossorigin>
<link rel="stylesheet" href="/css/site.css">"""
PAGE_JS = """<script>
  const menuBtn=document.getElementById("menuBtn"),navLinks=document.getElementById("navLinks");
  menuBtn.addEventListener("click",()=>{const o=navLinks.classList.toggle("open");menuBtn.setAttribute("aria-expanded",o)});
  document.getElementById("yr").textContent=new Date().getFullYear();
</script>"""
CLINIC_NODE = {
    "@type": "Dentist", "@id": f"{SITE}/#clinic", "name": "Agarwal Dental Centre", "url": f"{SITE}/",
    "telephone": "+91-8595511832", "logo": f"{SITE}/logo/agarwal-dental-logo.png",
    "image": f"{SITE}/images/og-agarwal-dental-centre.jpg",
    "address": {"@type": "PostalAddress", "streetAddress": "A-35/G-3, Dilshad Garden", "addressLocality": "Delhi",
                "addressRegion": "Delhi", "postalCode": "110095", "addressCountry": "IN"},
    "employee": {"@type": "Person", "@id": f"{SITE}/#dr-ashish-agarwal", "name": "Dr. Ashish Agarwal", "jobTitle": "Dentist"},
}

def page(t):
    url = f'{SITE}/{t["slug"]}/'
    name_plain = plain(t["name"])
    img = t["img"]
    low = html.escape(name_plain if name_plain.startswith("Children") else name_plain.lower())
    nm = html.escape(name_plain)
    msg = f"Hello Agarwal Dental Centre, I would like to know about {name_plain} with Dr. Ashish Agarwal."
    best_q = t.get("best_q") or f"How do I choose the best dentist for {low} in Dilshad Garden?"
    best_a = (f"Look for a dentist with real experience in {low}, who explains your options and the cost honestly before starting, "
              "and who follows strict sterilisation. Many families in Dilshad Garden and East Delhi trust "
              "<b>Dr. Ashish Agarwal</b> at Agarwal Dental Centre for exactly these reasons: experienced hands and genuine advice.")
    t = dict(t, faqs=list(t["faqs"]) + [(best_q, best_a)])
    faqs_html = "\n".join(f"        <details><summary>{q}</summary><p>{a}</p></details>" for q, a in t["faqs"])
    signs = "\n".join(f"          <li>{s}</li>" for s in t["signs"])
    steps = "\n".join(f"          <li><div><b>{h}</b><span>{d}</span></div></li>" for h, d in t["steps"])
    extra = "\n".join(f"          <li>{s}</li>" for s in t["extra"])
    related = "\n".join(f'            <li><a href="/{r}/">{BY_SLUG[r]["name"]}</a></li>' for r in t["related"])
    all_links = "\n".join(f'            <li><a href="/{x["slug"]}/">{x["short"]}</a></li>' for x in TREATMENTS if x["slug"] != t["slug"])
    schema = {"@context": "https://schema.org", "@graph": [
        CLINIC_NODE,
        {"@type": "MedicalWebPage", "@id": url + "#webpage", "url": url, "name": plain(t["title"]),
         "description": plain(t["desc"]), "inLanguage": "en-IN", "lastReviewed": TODAY,
         "about": {"@id": url + "#procedure"}, "mainEntity": {"@id": url + "#procedure"},
         "primaryImageOfPage": f"{SITE}/images/{img}-800.webp",
         "isPartOf": {"@type": "WebSite", "@id": f"{SITE}/#website", "url": f"{SITE}/", "name": "Agarwal Dental Centre"},
         "publisher": {"@id": f"{SITE}/#clinic"}},
        {"@type": "MedicalProcedure", "@id": url + "#procedure", "name": name_plain, "description": plain(t["intro"]),
         "howPerformed": " ".join(f"{plain(h)}: {plain(d)}" for h, d in t["steps"]),
         "availableService": None} ,
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Treatments", "item": f"{SITE}/#services"},
            {"@type": "ListItem", "position": 3, "name": name_plain, "item": url}]},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in t["faqs"]]},
    ]}
    schema["@graph"][2].pop("availableService")
    return f"""<!DOCTYPE html>
<html lang="en-IN">
<head>
{HEAD_COMMON}
<title>{t["title"]}</title>
<meta name="description" content="{t["desc"]}">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:locale" content="en_IN">
<meta property="og:site_name" content="Agarwal Dental Centre">
<meta property="og:title" content="{t["title"]}">
<meta property="og:description" content="{t["desc"]}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/images/og-agarwal-dental-centre.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" as="image" type="image/webp" imagesrcset="/images/{img}-480.webp 480w, /images/{img}-800.webp 800w" imagesizes="(max-width:980px) 100vw, 480px">
<script type="application/ld+json">
{json.dumps(schema, ensure_ascii=False, indent=1)}
</script>
</head>
<body>

{ICONS}
{HEADER}

<main id="top">
  <section class="page-hero">
    <div class="wrap page-hero-grid">
      <div>
        <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a><span aria-hidden="true">›</span><a href="/#services">Treatments</a><span aria-hidden="true">›</span>{t["name"]}</nav>
        <h1>{t["h1"]}</h1>
        <p class="lead">{t["intro"]}</p>
        <div class="hero-actions">
          <a class="btn btn-wa" href="{wa(msg)}" target="_blank" rel="noopener"><svg><use href="#i-wa"/></svg>Ask on WhatsApp</a>
          <a class="btn btn-call" href="tel:+918595511832"><svg><use href="#i-phone"/></svg>Call 85955 11832</a>
        </div>
        <p class="doc-line"><img src="/images/dr-ashish-agarwal-face.webp" alt="" width="40" height="40"><span>Treated by <b>Dr. Ashish Agarwal</b> · Agarwal Dental Centre, Dilshad Garden</span></p>
      </div>
      <img class="page-hero-img" src="/images/{img}-800.webp" srcset="/images/{img}-480.webp 480w, /images/{img}-800.webp 800w" sizes="(max-width:980px) 100vw, 480px" width="800" height="500" alt="{t["alt"]}" fetchpriority="high" decoding="async">
    </div>
  </section>

  <div class="wrap content">
    <article class="prose">
      <h2>{t["signs_h"]}</h2>
      <ul class="ticks">
{signs}
      </ul>

      <h2>{t["steps_h"]}</h2>
      <ol class="process">
{steps}
      </ol>

      <h2>{t["extra_h"]}</h2>
      <ul class="ticks">
{extra}
      </ul>

      <section class="why">
        <img src="/logo/agarwal-dental-icon.svg" alt="" width="56" height="56" loading="lazy">
        <div>
          <h2>Why choose Dr. Ashish Agarwal for {low}?</h2>
          <p>{t["why"]}</p>
        </div>
      </section>

      <section class="faq-wrap" id="faq">
        <h2>{nm}: common questions</h2>
{faqs_html}
      </section>
    </article>

    <aside class="side">
      <div class="side-card">
        <h3>Book a consultation</h3>
        <div class="meta">
          <span><b>Agarwal Dental Centre</b></span>
          <span>A-35/G-3, Dilshad Garden, Delhi 110095</span>
          <span>9:30 am – 1 pm &amp; 5 – 9 pm</span>
          <span>Closed Wed morning &amp; Sun evening</span>
        </div>
        <a class="btn btn-wa" href="{wa(msg)}" target="_blank" rel="noopener"><svg><use href="#i-wa"/></svg>WhatsApp us</a>
        <a class="btn btn-call" href="tel:+918595511832"><svg><use href="#i-phone"/></svg>Call 85955 11832</a>
      </div>
      <div class="side-card">
        <h3>Related treatments</h3>
        <ul>
{related}
        </ul>
      </div>
      <div class="side-card">
        <h3>All treatments</h3>
        <ul>
{all_links}
        </ul>
      </div>
    </aside>
  </div>

  <div class="wrap" style="padding-bottom:72px">
    <div class="band">
      <div>
        <h2>Talk to Dr. Ashish Agarwal about {low if not name_plain.startswith("Children") else "your child's teeth"}</h2>
        <p>Patients visit us from Dilshad Garden, Shahdara, Vivek Vihar, Jhilmil, Seemapuri and Ghaziabad.</p>
      </div>
      <div class="band-actions">
        <a class="btn btn-wa" href="{wa(msg)}" target="_blank" rel="noopener"><svg><use href="#i-wa"/></svg>WhatsApp now</a>
        <a class="btn btn-call" href="tel:+918595511832"><svg><use href="#i-phone"/></svg>Call now</a>
      </div>
    </div>
  </div>
</main>

{FOOTER}

{FAB}

{MBAR}

{PAGE_JS}
</body>
</html>
"""

for t in TREATMENTS:
    d = os.path.join(ROOT, t["slug"]); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page(t))

# ---------- 3. 404 page ----------
links = "\n".join(f'          <li><a href="/{x["slug"]}/">{x["name"]}</a></li>' for x in TREATMENTS)
open(os.path.join(ROOT, "404.html"), "w", encoding="utf-8").write(f"""<!DOCTYPE html>
<html lang="en-IN">
<head>
{HEAD_COMMON}
<title>Page not found | Agarwal Dental Centre</title>
<meta name="robots" content="noindex">
</head>
<body>
{ICONS}
{HEADER}
<main class="wrap" style="padding:80px 20px">
  <h1 style="font-size:2.4rem;margin-bottom:12px">Sorry, this page doesn't exist.</h1>
  <p style="color:var(--muted);margin-bottom:24px">Go to the <a href="/" style="color:var(--brand);font-weight:600">homepage</a>, or choose a treatment:</p>
  <ul style="list-style:none;display:grid;gap:8px">
{links}
  </ul>
</main>
{FOOTER}
{FAB}
{MBAR}
{PAGE_JS}
</body>
</html>
""")

# ---------- 4. sitemap ----------
urls = [(f"{SITE}/", "1.0")] + [(f'{SITE}/{t["slug"]}/', "0.8") for t in TREATMENTS]
sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
for u, pr in urls:
    sm += f"  <url>\n    <loc>{u}</loc>\n    <lastmod>{TODAY}</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>{pr}</priority>\n  </url>\n"
open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(sm + "</urlset>\n")
print(f"built {len(TREATMENTS)} treatment pages, 404.html, sitemap.xml ({len(urls)} urls)")
