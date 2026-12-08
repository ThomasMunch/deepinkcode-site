"""Generate the home, app and support pages of deepinkcode.com in all languages.

Usage:  python3 _src/build.py      (run from the repo root or anywhere)
Text lives in _src/content.py. Privacy pages are hand-written; this script only
updates their language switcher and stylesheet link (also in 404.html).
Jekyll ignores this folder (leading underscore).
"""
import hashlib, json, os, re, sys
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from content import LANG_ORDER, LANGS, HOME, SUPPORT, FEATURES, PRIVACY_FAQ, PRICE_FAQ, APP_ORDER, APPS, GAFFERGRID, GAFFERGRID_APP_STORE, GAFFERGRID_STORE_COUNTRY
from wordlists import WORDLISTS, WWF_WORDLIST, WWF_WORDLIST_PATH, WWF_WORDLIST_LINK, WWF_CROSSLINK_EN

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://deepinkcode.com"
WORDLIST_PATH = "wordfeud-words/"
WORDLIST_DATA = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wordlist_data.json"), encoding="utf-8"))
YEAR = "2026"
SHOT_W = {"wordfeud": 462, "wwf": 462, "scrabble": 460}
# Cache-busting: the query changes whenever style.css changes (line endings normalised so Windows and Linux agree).
_css = open(os.path.join(ROOT, "assets", "style.css"), "rb").read().replace(b"\r\n", b"\n")
CSS_HREF = "/assets/style.css?v=" + hashlib.md5(_css).hexdigest()[:8]
# App Store Connect provider token (App Analytics → Sources → Campaigns → Generate link, the "pt=" value).
# Empty = App Store links are left untagged.
APPLE_PT = "126958435"

def e(s):
    return escape(s, quote=True)

def url(lang, path):
    return f"{LANGS[lang]['prefix']}/{path}"

def lang_switch(cur, paths):
    """paths: lang -> site path for that language version."""
    links = []
    for l in LANG_ORDER:
        cur_attr = ' aria-current="true"' if l == cur else ""
        links.append(f'<a href="{paths[l]}" hreflang="{LANGS[l]["html"]}" lang="{LANGS[l]["html"]}" '
                     f'title="{LANGS[l]["name"]}"{cur_attr}>{l.upper()}</a>')
    return '<span class="langs">' + "".join(links) + "</span>"

def head(lang, title, desc, path, image, ld=None, app_store=None, langs=None):
    """langs: the languages this page exists in (default: all)."""
    L = LANGS[lang]
    alts = "".join(f'<link rel="alternate" hreflang="{LANGS[l]["html"]}" href="{BASE}{url(l, path)}">\n'
                   for l in (langs or LANG_ORDER))
    alts += f'<link rel="alternate" hreflang="x-default" href="{BASE}{url("en", path)}">\n'
    out = f"""<!doctype html>
<html lang="{L['html']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{BASE}{url(lang, path)}">
{alts}<meta property="og:type" content="website">
<meta property="og:site_name" content="DeepInkCode">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{BASE}{url(lang, path)}">
<meta property="og:image" content="{BASE}{image}">
<meta property="og:locale" content="{L['og']}">
<meta name="twitter:card" content="summary_large_image">
"""
    if app_store:
        # Safari's Smart App Banner on iPhone
        out += f'<meta name="apple-itunes-app" content="app-id={re.search(r"id(\d+)", app_store).group(1)}">\n'
    if ld:
        out += '<script type="application/ld+json">\n' + json.dumps(ld, ensure_ascii=False, indent=1) + "\n</script>\n"
    out += f"""<link rel="stylesheet" href="{CSS_HREF}">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/assets/img/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
</head>
<body>
"""
    return out

def header(lang, path, current, paths=None):
    """paths: lang -> link target in the language switcher (default: the same page in each language)."""
    L = LANGS[lang]
    cur = lambda k: ' aria-current="page"' if k == current else ""
    paths = paths or {l: url(l, path) for l in LANG_ORDER}
    return f"""<header class="site-header">
  <div class="wrap">
    <a class="brand" href="{url(lang, '')}"><img src="/assets/img/logo-wide.svg" alt="DeepInkCode" width="222" height="58"></a>
    <nav class="nav">
      <a href="{url(lang, '#apps')}"{cur('apps')}>{L['nav_apps']}</a>
      <a href="{url(lang, WORDLIST_PATH)}"{cur('words')}>{L['nav_words']}</a>
      <a href="{GAFFERGRID[lang]['url']}" rel="noopener">GafferGrid</a>
      <a href="{url(lang, 'support/')}"{cur('support')}>{L['nav_support']}</a>
      <a href="{L['privacy_url']}">{L['nav_privacy']}</a>
      {lang_switch(lang, paths)}
    </nav>
  </div>
</header>
"""

def footer(lang, script=False):
    L = LANGS[lang]
    s = '<script src="/assets/site.js" defer></script>\n' if script else ""
    return f"""<footer class="site-footer">
  <div class="wrap">
    <span>© {YEAR} DeepInkCode · CVR 45115666 · {L['country']}</span>
    <span><a href="mailto:support@deepinkcode.com">support@deepinkcode.com</a> · <a href="{L['privacy_url']}">{L['nav_privacy']}</a></span>
  </div>
</footer>
{s}</body>
</html>
"""

def store_links(lang, app, page):
    """Store URLs tagged with the language and page type, e.g. campaign "nl-app".
    Google Play: see Play Console → Statistics → User acquisition (UTM).
    App Store: see App Analytics → Sources → Campaigns; only works once APPLE_PT is set."""
    campaign = f"{lang}-{page}"
    gp = app["gp"] + f"&referrer=utm_source%3Ddeepinkcode.com%26utm_medium%3Dwebsite%26utm_campaign%3D{campaign}"
    as_ = app["as"]
    if as_ and APPLE_PT:
        as_ += f"?pt={APPLE_PT}&ct=web-{campaign}&mt=8"
    return gp, as_

def badges(lang, app, page):
    L = LANGS[lang]
    f, alt, w = L["gp_badge"]
    gp, as_ = store_links(lang, app, page)
    out = (f'<a class="badge badge-gp" href="{e(gp)}" rel="noopener"><img src="/assets/img/badges/{f}" '
           f'alt="{e(alt)}" width="{w}" height="40"></a>')
    if as_:
        out += (f'<a class="badge badge-as" href="{e(as_)}" rel="noopener"><img src="/assets/img/badges/app-store.svg" '
                f'alt="{e(L["as_alt"])}" width="120" height="40"></a>')
    return f'<div class="stores">{out}</div>'

def write(lang, path, html):
    p = os.path.join(ROOT, LANGS[lang]["prefix"].strip("/"), path, "index.html")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(html)

def build_home(lang):
    H, L = HOME[lang], LANGS[lang]
    ld = {"@context": "https://schema.org", "@type": "Organization", "name": "DeepInkCode",
          "url": BASE + "/", "logo": BASE + "/assets/img/logo.png", "email": "support@deepinkcode.com"}
    cards = ""
    for slug in APP_ORDER:
        a = APPS[slug]
        card_extra = ""
        if slug == "wordfeud-solver":
            card_extra = f'\n    <a class="more more-sub" href="{url(lang, WORDLIST_PATH)}">{e(WORDLISTS[lang]["link"])}</a>'
        elif slug == "words-with-friends-solver" and lang == "en":
            card_extra = f'\n    <a class="more more-sub" href="/{WWF_WORDLIST_PATH}">{e(WWF_WORDLIST["home_link"])}</a>'
        cards += f"""  <article class="card card-{a['cls']}">
    <div class="card-head"><img src="/assets/img/apps/{a['img']}-icon.webp" alt="" width="64" height="64"><h2>{a['name']}</h2></div>
    <p>{e(a[lang]['tagline'])}</p>
    {badges(lang, a, "home")}
    <a class="more" href="{url(lang, slug + '/')}">{L['read_more']}</a>{card_extra}
  </article>
"""
    tiles = "".join(f'<span class="tile">{ch}<sub>{pt}</sub></span>' for ch, pt in
                    [("S", 1), ("O", 1), ("L", 1), ("V", 4), ("E", 1), ("R", 1)])
    chips = "".join(f"<li>{e(c)}</li>" for c in H["chips"])
    G = GAFFERGRID[lang]
    gg_chips = "".join(f"<li>{e(c)}</li>" for c in G["chips"])
    gaffergrid = f"""<section class="gg" id="gaffergrid" aria-labelledby="gg-title">
  <div class="gg-text">
    <p class="gg-eyebrow">{e(G['eyebrow'])}</p>
    <div class="gg-head"><img src="/assets/img/apps/gaffergrid-icon.svg" alt="" width="56" height="56"><h2 id="gg-title">GafferGrid</h2></div>
    <p class="gg-tagline">{e(G['tagline'])}</p>
    <p class="gg-body">{e(G['text'])}</p>
    <ul class="gg-chips">{gg_chips}</ul>
    <div class="gg-actions">
      <a class="badge badge-mas" href="{e(GAFFERGRID_APP_STORE.format(country=GAFFERGRID_STORE_COUNTRY[lang]))}" rel="noopener"><img src="/assets/img/badges/mac-app-store.svg" alt="{e(G['badge_alt'])}" width="156" height="40"></a>
      <a class="gg-cta" href="{G['url']}" rel="noopener">{e(G['cta'])} <span aria-hidden="true">↗</span></a>
    </div>
    <p class="gg-status">{e(G['status'])}</p>
  </div>
  <div class="gg-visual" aria-hidden="true">
    <svg viewBox="0 0 480 300" width="480" height="300">
      <defs><linearGradient id="gg-beam" x1="0" x2="1"><stop offset="0" stop-color="#b4a386" stop-opacity=".75"/><stop offset="1" stop-color="#b4a386" stop-opacity="0"/></linearGradient></defs>
      <rect x="6" y="6" width="468" height="288" rx="3" fill="#101114" stroke="#e8e8ea" stroke-width="4"/>
      <path d="M92 150 L474 8 V292 Z" fill="url(#gg-beam)"/>
      <circle cx="92" cy="150" r="110" fill="none" stroke="#fff" stroke-opacity=".14" stroke-dasharray="2 6"/>
      <circle cx="92" cy="150" r="220" fill="none" stroke="#fff" stroke-opacity=".14" stroke-dasharray="2 6"/>
      <path d="M66 134 H90 V166 H66 Z M90 150 L104 134 V166 Z" fill="#101114" stroke="#fff" stroke-width="2.5" stroke-linejoin="round"/>
      <ellipse cx="312" cy="150" rx="13" ry="22" fill="none" stroke="#fff" stroke-width="2"/>
      <circle cx="312" cy="150" r="10" fill="none" stroke="#fff" stroke-width="2"/>
    </svg>
  </div>
</section>
"""
    html = head(lang, H["title"], H["desc"], "", "/assets/img/og-image.png", ld) + header(lang, "", "apps") + f"""<main class="wrap">
<section class="hero">
  <div class="hero-bg" aria-hidden="true"></div>
  <div class="hero-text">
  <div class="tiles" aria-hidden="true">{tiles}</div>
  <h1>{e(H['h1a'])} <span class="grad">{e(H['h1b'])}</span></h1>
  <p>{e(H['lead'])}</p>
  <ul class="chips">{chips}</ul>
  <a class="cta" href="#apps">{e(H['cta'])} <span aria-hidden="true">↓</span></a>
  </div>
  <div class="hero-visual">
    <span class="float-tile ft1" aria-hidden="true">W<sub>4</sub></span>
    <span class="float-tile ft2" aria-hidden="true">S<sub>1</sub></span>
    <span class="float-tile ft3" aria-hidden="true">Q<sub>10</sub></span>
    <img class="hero-img" src="/assets/img/phone.webp" alt="{e(H['hero_alt'])}" width="360" height="360">
  </div>
</section>
<section class="apps" id="apps">
{cards}</section>
{gaffergrid}</main>
""" + footer(lang, script=True)
    write(lang, "", html)

def build_app(lang, slug):
    a, L = APPS[slug], LANGS[lang]
    c = a[lang]
    path = slug + "/"
    ld = {"@context": "https://schema.org", "@type": "MobileApplication", "name": a["name"],
          "url": BASE + url(lang, path), "description": c["desc"], "applicationCategory": "GameApplication",
          "operatingSystem": a["os"], "inLanguage": L["html"], "image": f"{BASE}/assets/img/apps/{a['img']}-icon.webp",
          "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
          "publisher": {"@type": "Organization", "name": "DeepInkCode", "url": BASE + "/"},
          "sameAs": [u for u in (a["gp"], a["as"]) if u]}
    shot_base = a["shots_localized"].get(lang, a["img"])
    gallery = "\n".join(f'    <li><img src="/assets/img/apps/{shot_base}-{i}.webp" alt="{e(alt)}" '
                        f'width="{SHOT_W[a["img"]]}" height="1000" loading="lazy"></li>'
                        for i, alt in enumerate(c["shots"], 1))
    video = ""
    if a["video"]:
        video = f"""
  <section class="app-section">
    <h2>{L['video']}</h2>
    <a class="video" href="https://www.youtube.com/watch?v={a['video']}" data-yt="{a['video']}" data-title="{a['name']}" aria-label="{L['play']}: {a['name']}">
      <img src="/assets/img/apps/{a['img']}-video.webp" alt="" width="480" height="270" loading="lazy">
      <span class="play" aria-hidden="true"></span>
    </a>
    <p class="note">{e(L['video_note'])}</p>
  </section>"""
    steps = "\n".join(f'      <li><span class="num">{i}</span><div><strong>{e(t)}</strong>{e(d)}</div></li>'
                      for i, (t, d) in enumerate(c["steps"], 1))
    feats = "\n".join(f"      <li>{e(f)}</li>" for f in FEATURES[lang])
    faq_items = [(q, a_ if a_ else PRICE_FAQ[lang]) for q, a_ in c["faq"]] + [PRIVACY_FAQ[lang]]
    faq = "\n".join(f'    <div class="faq-item"><h3>{e(q)}</h3><p>{e(ans)}</p></div>' for q, ans in faq_items)
    others = "\n".join(f'      <li><a href="{url(lang, s + "/")}">{APPS[s]["name"]}</a></li>'
                       for s in APP_ORDER if s != slug)
    note = f'\n    <p class="note">{e(c["note"])}</p>' if c["note"] else "\n    "
    wordlist_link = ""
    if slug == "wordfeud-solver":
        wordlist_link = f'<p class="wordlist-link"><a href="{url(lang, WORDLIST_PATH)}">{e(WORDLISTS[lang]["link"])}</a></p>\n'
    elif slug == "words-with-friends-solver":
        wordlist_link = f'<p class="wordlist-link"><a href="/{WWF_WORDLIST_PATH}" hreflang="en">{e(WWF_WORDLIST_LINK[lang])}</a></p>\n'
    html = head(lang, c["title"], c["desc"], path, f"/assets/img/apps/{shot_base}-1.webp", ld, a["as"]) + header(lang, path, None) + f"""<main class="wrap app app-{a['cls']}">
<section class="app-hero">
  <img class="app-icon" src="/assets/img/apps/{a['img']}-icon.webp" alt="{a['name']} {L['icon']}" width="128" height="128">
  <div>
    <h1>{e(c.get('h1', a['name']))}</h1>
    <p class="tagline">{e(c['tagline'])}</p>
    {badges(lang, a, "app")}{note}
  </div>
</section>
<p class="lead app-intro">{e(c['intro'])}</p>
<p class="app-intro">{e(c['extra'])}</p>
{wordlist_link}
<section class="app-section">
  <h2>{L['screenshots']}</h2>
  <ul class="gallery">
{gallery}
  </ul>
</section>
{video}
<div class="app-cols">
  <section class="app-section">
    <h2>{L['how']}</h2>
    <ol class="steps">
{steps}
    </ol>
  </section>
  <section class="app-section">
    <h2>{L['features']}</h2>
    <ul class="checks">
{feats}
    </ul>
  </section>
</div>
<section class="app-section faq">
  <h2>{L['faq']}</h2>
{faq}
</section>
<section class="app-section more-apps">
  <h2>{L['more']}</h2>
    <ul>
{others}
    </ul>
</section>
<p class="note disclaimer">{e(c['disclaimer'])}</p>
</main>
""" + footer(lang, script=True)
    write(lang, path, html)

def chips(words, unit):
    return "\n".join(f'    <li><span class="w">{e(w)}</span><span class="pts">{p}&nbsp;{unit}</span></li>' for w, p in words)

def word_section(sid, h2, words, unit, sub=None, plain=False):
    """One word-list section. plain=True lists bare words (no points) in a compact run."""
    sub_html = f'\n  <p class="note">{e(sub)}</p>' if sub else ""
    if plain:
        body = '  <ul class="wordrun">\n' + "\n".join(f"    <li>{e(w)}</li>" for w in words) + "\n  </ul>"
    else:
        body = f'  <ul class="wordgrid">\n{chips(words, unit)}\n  </ul>'
    return f"""<section class="app-section" id="{sid}">
  <h2>{e(h2)}</h2>{sub_html}
{body}
</section>"""

def toc(label, items):
    """items: (section id, heading)"""
    links = "\n".join(f'    <li><a href="#{sid}">{e(h)}</a></li>' for sid, h in items)
    return f'<nav class="toc" aria-label="{e(label)}">\n  <p>{e(label)}</p>\n  <ul>\n{links}\n  </ul>\n</nav>'

def faq_section(h2, items):
    faq = "\n".join(f'  <div class="faq-item"><h3>{e(q)}</h3><p>{e(a)}</p></div>' for q, a in items)
    return f'<section class="app-section faq" id="faq">\n  <h2>{e(h2)}</h2>\n{faq}\n</section>'

def build_wordlist(lang):
    T, D, L = WORDLISTS[lang], WORDLIST_DATA[lang], LANGS[lang]
    a, path = APPS["wordfeud-solver"], WORDLIST_PATH
    unit = T["pts"]
    two = sorted(D["two"])
    three = D.get("three", [])
    parts = [("two", T["two_h2"].format(n=len(two)), word_section("two", T["two_h2"].format(n=len(two)), two, unit))]
    if three:
        h = T["three_h2"].format(n=len(three))
        parts.append(("three", h, word_section("three", h, three, unit, T["three_sub"], plain=True)))
    for i, b in enumerate(D["letters"], 1):
        h = T["letter_h2"].format(L=b["letter"], p=b["points"])
        parts.append((f"letter-{i}", h, word_section(f"letter-{i}", h, b["words"], unit, T["letter_sub"].format(m=b["max"]))))
    faq = ""
    if T.get("faq"):
        faq = faq_section(T["faq_h2"], [(q, ans.format(two=len(two), three=len(three))) for q, ans in T["faq"]])
    nav = ""
    if T.get("toc"):
        items = [(sid, h) for sid, h, _ in parts] + ([("faq", T["faq_h2"])] if faq else [])
        nav = toc(T["toc"], items)
    tips = "\n".join(f"      <li>{e(t)}</li>" for t in T["tips"])
    cross = (f'\n<p class="wordlist-link"><a href="/{WWF_WORDLIST_PATH}">{e(WWF_CROSSLINK_EN)}</a></p>'
             if lang == "en" else "")
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": T["h1"], "description": T["desc"],
          "inLanguage": L["html"], "url": BASE + url(lang, path),
          "publisher": {"@type": "Organization", "name": "DeepInkCode", "url": BASE + "/"}}
    shot = a["shots_localized"].get(lang, a["img"])
    html = head(lang, T["title"], T["desc"], path, f"/assets/img/apps/{shot}-1.webp", ld) + header(lang, path, "words") + f"""<main class="wrap app app-{a['cls']} wordlist">
<section class="page">
  <h1>{e(T['h1'])}</h1>
  <p class="lead">{e(T['intro'])}</p>{cross}
</section>
{nav}
{chr(10).join(p for _, _, p in parts)}
<section class="app-section">
  <h2>{e(T['tips_h2'])}</h2>
  <ul class="checks">
{tips}
  </ul>
</section>
<section class="app-section wl-cta">
  <h2>{e(T['cta_h2'])}</h2>
  <div class="card-head"><img src="/assets/img/apps/{a['img']}-icon.webp" alt="" width="56" height="56"><p>{e(T['cta'])}</p></div>
  {badges(lang, a, "wordlist")}
  <p><a href="{url(lang, 'wordfeud-solver/')}">{e(T['cta_link'])}</a></p>
</section>
{faq}
<p class="note disclaimer">{e(T['source'])} {e(a[lang]['disclaimer'])}</p>
</main>
""" + footer(lang)
    write(lang, path, html)

def build_wwf_wordlist():
    """English-only Words With Friends word list. Other languages' switcher links go to their WWF app page."""
    T, D, lang = WWF_WORDLIST, WORDLIST_DATA["wwf"], "en"
    a, path = APPS["words-with-friends-solver"], WWF_WORDLIST_PATH
    unit = T["pts"]
    two = sorted(D["two"])
    parts = [("two", T["two_h2"].format(n=len(two)), two, None),
             ("q-without-u", T["qnou_h2"].format(n=len(D["q_no_u"])), D["q_no_u"], T["qnou_sub"])]
    for i, b in enumerate(D["letters"], 1):
        parts.append((f"letter-{i}", T["letter_h2"].format(L=b["letter"], p=b["points"]), b["words"], T["letter_sub"]))
    sections = "\n".join(word_section(sid, h, ws, unit, sub) for sid, h, ws, sub in parts)
    nav = toc(T["toc"], [(sid, h) for sid, h, _, _ in parts] + [("word-finder", T["finder_h2"])])
    tips = "\n".join(f"      <li>{e(t)}</li>" for t in T["tips"])
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": T["h1"], "description": T["desc"],
          "inLanguage": "en", "url": BASE + url(lang, path),
          "publisher": {"@type": "Organization", "name": "DeepInkCode", "url": BASE + "/"}}
    switch = {l: url(l, path) if l == "en" else url(l, "words-with-friends-solver/") for l in LANG_ORDER}
    html = head(lang, T["title"], T["desc"], path, f"/assets/img/apps/{a['img']}-1.webp", ld, langs=["en"]) + header(lang, path, "words", switch) + f"""<main class="wrap app app-{a['cls']} wordlist">
<section class="page">
  <h1>{e(T['h1'])}</h1>
  <p class="lead">{e(T['intro'])}</p>
</section>
{nav}
{sections}
<section class="app-section">
  <h2>{e(T['tips_h2'])}</h2>
  <ul class="checks">
{tips}
  </ul>
</section>
<section class="app-section wl-cta" id="word-finder">
  <h2>{e(T['finder_h2'])}</h2>
  <div class="card-head"><img src="/assets/img/apps/{a['img']}-icon.webp" alt="" width="56" height="56"><p>{e(T['finder'])}</p></div>
  {badges(lang, a, "wordlist")}
  <p><a href="{url(lang, 'words-with-friends-solver/')}">{e(T['cta_link'])}</a></p>
</section>
<p class="note disclaimer">{e(T['source'])} {e(a[lang]['disclaimer'])}</p>
</main>
""" + footer(lang)
    write(lang, path, html)

def build_support(lang):
    S = SUPPORT[lang]
    items = "\n".join(f"  <li>{e(i)}</li>" for i in S["items"])
    html = head(lang, S["title"], S["desc"], "support/", "/assets/img/og-image.png") + header(lang, "support/", "support") + f"""<main class="wrap">
<article class="page">
<h1>{e(S['h1'])}</h1>
<p class="lead">{e(S['lead'])}</p>
<p><a href="mailto:support@deepinkcode.com">support@deepinkcode.com</a></p>
<h2>{e(S['h2'])}</h2>
<ul class="features">
{items}
</ul>
</article>
</main>
""" + footer(lang)
    write(lang, "support/", html)

def patch_privacy():
    """Hand-written privacy pages exist in en + da only; swap their single language link for the switcher."""
    pages = {"en": "privacy-policy-website/index.html", "da": "da/privatlivspolitik/index.html"}
    paths = {"en": "/privacy-policy-website/", "da": "/da/privatlivspolitik/", "nl": "/nl/", "sv": "/sv/", "no": "/no/"}
    for lang, rel in pages.items():
        p = os.path.join(ROOT, rel)
        html = open(p, encoding="utf-8").read()
        html = re.sub(r'<a class="lang"[^>]*>[^<]*</a>|<span class="langs">.*?</span>', lambda m: lang_switch(lang, paths), html, count=1)
        open(p, "w", encoding="utf-8").write(html)

def patch_css_links():
    """Point the hand-written pages at the current cache-busted stylesheet."""
    for rel in ["404.html", "privacy-policy-website/index.html", "da/privatlivspolitik/index.html", "terms-of-use/index.html"]:
        p = os.path.join(ROOT, rel)
        html = open(p, encoding="utf-8").read()
        html = re.sub(r'href="/assets/style\.css(\?v=[0-9a-f]+)?"', f'href="{CSS_HREF}"', html)
        open(p, "w", encoding="utf-8").write(html)

def build_sitemap():
    paths = [""] + [s + "/" for s in APP_ORDER] + [WORDLIST_PATH, "support/"]
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for p in paths:
        for lang in LANG_ORDER:
            out += ["  <url>", f"    <loc>{BASE}{url(lang, p)}</loc>"]
            out += [f'    <xhtml:link rel="alternate" hreflang="{LANGS[l]["html"]}" href="{BASE}{url(l, p)}"/>' for l in LANG_ORDER]
            out += [f'    <xhtml:link rel="alternate" hreflang="x-default" href="{BASE}{url("en", p)}"/>', "  </url>"]
    out += ["  <url>", f"    <loc>{BASE}/{WWF_WORDLIST_PATH}</loc>",
            f'    <xhtml:link rel="alternate" hreflang="en" href="{BASE}/{WWF_WORDLIST_PATH}"/>',
            f'    <xhtml:link rel="alternate" hreflang="x-default" href="{BASE}/{WWF_WORDLIST_PATH}"/>', "  </url>"]
    out += [f"  <url><loc>{BASE}/privacy-policy-website/</loc></url>",
            f"  <url><loc>{BASE}/da/privatlivspolitik/</loc></url>",
            f"  <url><loc>{BASE}/terms-of-use/</loc></url>", "</urlset>"]
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(out) + "\n")

if __name__ == "__main__":
    for lang in LANG_ORDER:
        build_home(lang)
        build_support(lang)
        build_wordlist(lang)
        for slug in APP_ORDER:
            build_app(lang, slug)
    build_wwf_wordlist()
    patch_privacy()
    patch_css_links()
    build_sitemap()
    print("built", len(LANG_ORDER) * (3 + len(APP_ORDER)) + 1, "pages")
