"""Cierre SEO de Dr. Alejandro Torrico (idempotente: se puede volver a correr si se regeneran páginas).

- og:image / twitter:image absolutos (imgur) + og:url + canonical + twitter:title/description
- links internos a URLs limpias (/estudio, /areas#penal, /#contacto)
- datos estructurados: LegalService (index), Person (sobre-mi), FAQPage (preguntas), BreadcrumbList (internas)
- 404 con rutas absolutas a assets (se sirve en cualquier profundidad de URL)
- sitemap.xml, robots.txt, .htaccess
"""
import html, json, os, re, shutil
from datetime import date

D = r"C:\Users\axeli\Desktop\laburo\Desarrollo Web\bocetos-estudios\Alejandro Torrico"
BAK = r"C:\Users\axeli\AppData\Local\Temp\claude\s\224459871560\scratchpad\tor_pre_seo"
DOM = "https://abogadolp.com.ar"
OG = "https://i.imgur.com/ZaB8mnH.png"  # v4 (29/12), imgur de Axel
HOY = date.today().isoformat()
os.chdir(D)
os.makedirs(BAK, exist_ok=True)

PAGES = {  # archivo: (ruta limpia, nombre para breadcrumb, prioridad sitemap)
    "index.html": ("/", "Inicio", "1.0"),
    "privacidad.html": ("/privacidad", "Política de privacidad", "0.3"),
}

def clean_links(s):
    s = s.replace('href="./index.html#', 'href="/#').replace('href="./index.html"', 'href="/"')
    s = re.sub(r'href="\./([a-z0-9-]+)\.html(#[^"]*)?"', lambda m: f'href="/{m.group(1)}{m.group(2) or ""}"', s)
    return s

def set_meta(s, attr, key, value):
    """Reemplaza o inserta <meta attr="key" content="value"> antes de </head>."""
    pat = re.compile(r'<meta %s="%s" content="[^"]*">' % (attr, re.escape(key)))
    tag = f'<meta {attr}="{key}" content="{value}">'
    if pat.search(s):
        return pat.sub(lambda m: tag, s, count=1)
    return s.replace("</head>", tag + "\n</head>", 1)

def set_link(s, rel, href):
    pat = re.compile(r'<link rel="%s" href="[^"]*">' % rel)
    tag = f'<link rel="{rel}" href="{href}">'
    return pat.sub(lambda m: tag, s, count=1) if pat.search(s) else s.replace("</head>", tag + "\n</head>", 1)

def add_jsonld(s, ident, data):
    block = f'<script type="application/ld+json" id="{ident}">\n{json.dumps(data, ensure_ascii=False, indent=2)}\n</script>'
    pat = re.compile(r'<script type="application/ld\+json" id="%s">.*?</script>' % ident, re.S)
    return pat.sub(lambda m: block, s) if pat.search(s) else s.replace("</head>", block + "\n</head>", 1)

def text(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()

def meta_value(s, attr, key):
    m = re.search(r'<meta %s="%s" content="([^"]*)">' % (attr, re.escape(key)), s)
    return m.group(1) if m else ""

for f in sorted(os.listdir(".")):
    if not f.endswith(".html"):
        continue
    shutil.copy(f, os.path.join(BAK, f))
    s = open(f, encoding="utf8").read()
    s = clean_links(s)
    s = set_meta(s, "property", "og:image", OG)
    s = set_meta(s, "name", "twitter:image", OG)
    s = set_meta(s, "property", "og:site_name", "Dr. Alejandro Torrico")
    t = meta_value(s, "property", "og:title") or text(re.search(r"<title>(.*?)</title>", s, re.S).group(1))
    d = meta_value(s, "property", "og:description") or meta_value(s, "name", "description")
    s = set_meta(s, "name", "twitter:title", t)
    s = set_meta(s, "name", "twitter:description", d)

    if f == "404.html":
        # se sirve en cualquier URL inexistente (ej. /algo/otra): assets con ruta absoluta
        s = re.sub(r'(href|src)="\./', r'\1="/', s)
        s = re.sub(r'(href|src)="(favicon\.png|styles\.css|og\.png|main\.js)"', r'\1="/\2"', s)
        open(f, "w", encoding="utf8").write(s); print("ok", f); continue

    path, name, _ = PAGES[f]
    url = DOM + path
    s = set_meta(s, "property", "og:url", url)
    s = set_link(s, "canonical", url)

    if f == "index.html":
        m = re.search(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', s, re.S)
        if m:
            data = json.loads(m.group(1))
            data.update({"@id": DOM + "/#estudio", "url": DOM + "/", "logo": DOM + "/favicon.png", "image": OG})
            s = s.replace(m.group(0), '<script type="application/ld+json">\n' + json.dumps(data, ensure_ascii=False, indent=2) + "\n</script>")
        s = add_jsonld(s, "ld-website", {"@context": "https://schema.org", "@type": "WebSite", "name": "Dr. Alejandro Torrico", "url": DOM + "/", "inLanguage": "es-AR"})
    else:
        s = add_jsonld(s, "ld-breadcrumb", {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Inicio", "item": DOM + "/"},
            {"@type": "ListItem", "position": 2, "name": name, "item": url}]})

    if f == "sobre-mi.html":
        s = add_jsonld(s, "ld-person", {"@context": "https://schema.org", "@type": "Person",
            "name": "Carlos Alberto Boco", "honorificPrefix": "Dr.", "jobTitle": "Abogado y fundador",
            "alumniOf": {"@type": "CollegeOrUniversity", "name": "Universidad de Buenos Aires"},
            "worksFor": {"@type": "LegalService", "@id": DOM + "/#estudio", "name": "Boco & Asociados"},
            "image": DOM + "/abogado.jpg", "url": url, "sameAs": ["https://www.instagram.com/dr.carlosboco/"]})

    if f == "preguntas-frecuentes.html":
        qa = []
        for item in re.findall(r'<div class="faq-item">(.*?)</div>\s*</div>\s*</div>', s, re.S):
            q = re.search(r'<span class="t">(.*?)</span>', item, re.S)
            a = re.search(r'<div class="faq-a"><div><p>(.*?)</p>', item, re.S)
            if q and a:
                qa.append({"@type": "Question", "name": text(q.group(1)), "acceptedAnswer": {"@type": "Answer", "text": text(a.group(1))}})
        s = add_jsonld(s, "ld-faq", {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": qa})
        print("   preguntas en FAQPage:", len(qa))

    open(f, "w", encoding="utf8").write(s)
    print("ok", f)

# ---------------- sitemap / robots / .htaccess ----------------
urls = "\n".join(f"  <url>\n    <loc>{DOM}{p}</loc>\n    <lastmod>{HOY}</lastmod>\n    <priority>{pr}</priority>\n  </url>" for p, _, pr in PAGES.values())
open("sitemap.xml", "w", encoding="utf8").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n')
open("robots.txt", "w", encoding="utf8").write(f"User-agent: *\nAllow: /\nDisallow: /_v1/\nDisallow: /_v2-dic/\nDisallow: /_v3-descartada/\nDisallow: /_subir/\nDisallow: /_descartadas/\nDisallow: /_scripts/\nDisallow: /proximamente/\nDisallow: /brief.pdf\n\nSitemap: {DOM}/sitemap.xml\n")
open(".htaccess", "w", encoding="utf8", newline="\n").write(r'''# ============================================================
#  Dr. Alejandro Torrico — abogadolp.com.ar
# ============================================================
Options -Indexes -MultiViews
DirectoryIndex index.html
ErrorDocument 404 /404.html

<IfModule mod_rewrite.c>
RewriteEngine On

# 1) HTTPS y dominio sin www (versión canónica)
RewriteCond %{HTTPS} off [OR]
RewriteCond %{HTTP_HOST} ^www\. [NC]
RewriteRule ^ https://abogadolp.com.ar%{REQUEST_URI} [L,R=301]

# 2) /index.html y /index -> /
RewriteCond %{THE_REQUEST} \s/+index(\.html)?[\s?#] [NC]
RewriteRule ^ / [L,R=301]

# 3) /pagina.html -> /pagina (los links viejos o compartidos redirigen a la URL limpia)
RewriteCond %{THE_REQUEST} \s/+([^\s?]+?)\.html[\s?] [NC]
RewriteRule ^ /%1 [L,R=301]

# 4) /pagina sirve pagina.html sin mostrar la extensión
RewriteCond %{REQUEST_FILENAME} !-d
RewriteCond %{REQUEST_FILENAME}.html -f
RewriteRule ^(.+?)/?$ $1.html [L]
</IfModule>

# Archivos que no deben quedar públicos
<FilesMatch "^(brief\.pdf|\.htaccess)$">
  Require all denied
</FilesMatch>
RedirectMatch 404 ^/(_v1|_v2-dic|_v3-descartada|_subir|_descartadas|_scripts|video)(/.*)?$

# Compresión
<IfModule mod_deflate.c>
  AddOutputFilterByType DEFLATE text/html text/css application/javascript text/javascript application/json image/svg+xml text/xml application/xml text/plain
</IfModule>

# Caché del navegador
<IfModule mod_expires.c>
  ExpiresActive On
  ExpiresDefault "access plus 1 week"
  ExpiresByType text/html "access plus 0 seconds"
  ExpiresByType text/css "access plus 1 month"
  ExpiresByType application/javascript "access plus 1 month"
  ExpiresByType image/png "access plus 6 months"
  ExpiresByType image/jpeg "access plus 6 months"
  ExpiresByType image/svg+xml "access plus 6 months"
  ExpiresByType image/x-icon "access plus 1 year"
</IfModule>

# Cabeceras de seguridad básicas
<IfModule mod_headers.c>
  Header always set X-Content-Type-Options "nosniff"
  Header always set X-Frame-Options "SAMEORIGIN"
  Header always set Referrer-Policy "strict-origin-when-cross-origin"
  Header always set Permissions-Policy "camera=(), microphone=(), geolocation=()"
</IfModule>
''')
print("ok sitemap.xml, robots.txt, .htaccess")
