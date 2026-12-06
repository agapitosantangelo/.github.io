#!/usr/bin/env python3
"""Post-render SEO: canonical + hreflang su ogni pagina delle tre lingue,
e pulizia del sitemap (via la root di redirect, la 404 e gli stub alias).

I tre alberi it/en/es sono pagine parallele con lo stesso nome file:
senza hreflang reciproci Google può servire la lingua sbagliata e
trattare it/es come near-duplicate.
"""
import os
import re
import glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "_site")
BASE = "https://agapitosantangelo.github.io"
LANGS = ["it", "en", "es"]
X_DEFAULT = "en"
OG_LOCALE = {"it": "it_IT", "en": "en_GB", "es": "es_ES"}


def pretty(lang, page):
    """URL canonico senza index.html finale."""
    return f"{BASE}/{lang}/" if page == "index.html" else f"{BASE}/{lang}/{page}"


def head_tags(lang, page):
    tags = [f'<link rel="canonical" href="{pretty(lang, page)}">']
    for l in LANGS:
        tags.append(f'<link rel="alternate" hreflang="{l}" href="{pretty(l, page)}">')
    tags.append(f'<link rel="alternate" hreflang="x-default" href="{pretty(X_DEFAULT, page)}">')
    # anteprime social: indirizzo, tipo e lingua (Quarto mette solo titolo, testo e immagine)
    tags.append(f'<meta property="og:url" content="{pretty(lang, page)}">')
    tags.append(f'<meta property="og:type" content="{"profile" if page == "index.html" else "website"}">')
    tags.append(f'<meta property="og:locale" content="{OG_LOCALE[lang]}">')
    tags += [f'<meta property="og:locale:alternate" content="{OG_LOCALE[l]}">' for l in LANGS if l != lang]
    return "\n".join(tags) + "\n"


def is_redirect_stub(html):
    return "<title>Redirect</title>" in html


def main():
    injected = 0
    for lang in LANGS:
        for path in glob.glob(os.path.join(SITE, lang, "*.html")):
            page = os.path.basename(path)
            with open(path) as f:
                html = f.read()
            if is_redirect_stub(html) or "rel=\"canonical\"" in html:
                continue
            if page == "index.html":
                # nelle anteprime della home deve comparire il nome
                html = re.sub(r'(<meta property="og:title" content=")(?!Agapito)',
                              r"\1Agapito E. Santangelo · ", html, count=1)
            html = html.replace("</head>", head_tags(lang, page) + "</head>", 1)
            with open(path, "w") as f:
                f.write(html)
            injected += 1

    # sitemap: via la root di redirect, la 404 e gli stub conferences.html
    sm_path = os.path.join(SITE, "sitemap.xml")
    if os.path.exists(sm_path):
        with open(sm_path) as f:
            sm = f.read()
        # via la root di redirect, la 404 e gli stub alias (idempotente);
        # le home di lingua restano, in forma /xx/ come i canonical
        drop = re.compile(
            r"\s*<url>\s*<loc>[^<]*(?:github\.io/(?:index\.html)?|/404\.html|/conferences\.html|/jmp\.html|/contact\.html)</loc>.*?</url>",
            re.S)
        sm, dropped = drop.subn("", sm)
        sm = re.sub(r"(<loc>[^<]*/(?:it|en|es)/)index\.html(</loc>)", r"\1\2", sm)
        with open(sm_path, "w") as f:
            f.write(sm)
        print(f"[postprocess_seo] sitemap: {dropped} voci rimosse")

    print(f"[postprocess_seo] canonical+hreflang su {injected} pagine")


if __name__ == "__main__":
    main()
