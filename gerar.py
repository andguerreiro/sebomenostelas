#!/usr/bin/env python3
import csv, hashlib, html, json, re, shutil, unicodedata, urllib.parse as up
from pathlib import Path

BASE = "https://sebomenostelas.com.br"
OUT, MAP = Path("docs"), Path(".urlmap.json")
ND = {"nd", "n/d", "na", "n/a", "sem isbn"}
COLS = ["ISBN", "Autor", "Titulo", "Editora", "Ano", "Estante", "Preco", "Peso", "Idioma", "Capa", "Paginas", "Dimensoes"]
LABELS = [("Título", "Titulo"), ("Autor", "Autor"), ("Editora", "Editora"), ("Ano", "Ano"), ("ISBN", "ISBN"), ("Estante", "Estante"),
          ("Idioma", "Idioma"), ("Capa", "Capa"), ("Páginas", "Paginas"), ("Dimensões", "Dimensoes"), ("Peso", "Peso")]
CSS = '''*{box-sizing:border-box}:root{color-scheme:light dark}body{max-width:760px;margin:0 auto;padding:28px 16px 40px;font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#222;background:#fff;line-height:1.5}a{color:inherit}.voltar{display:inline-block;margin-bottom:24px}h1{margin:0 0 4px;font-size:clamp(1.5rem,6vw,2.2rem);line-height:1.2}.autor{margin:0 0 20px;font-weight:650}.preco{font-size:1.25rem;font-weight:750;margin:0 0 20px}table{width:100%;border-collapse:collapse}th,td{padding:9px 0;border-bottom:1px solid #ddd;text-align:left;vertical-align:top}th{width:36%;font-weight:650}.acao{display:block;margin-top:24px;padding:13px 16px;border-radius:6px;background:#222;color:#fff;text-align:center;text-decoration:none;font-weight:700}footer{margin-top:36px;padding-top:18px;border-top:1px solid #ddd;color:#666;font-size:.9rem;text-align:center}@media(prefers-color-scheme:dark){body{color:#eee;background:#111}th,td,footer{border-color:#333}.acao{background:#eee;color:#111}footer{color:#aaa}}'''

esc = lambda v: html.escape(str(v or ""), quote=True)
norm = lambda v: " ".join("".join(c for c in unicodedata.normalize("NFKD", str(v or "")) if not unicodedata.combining(c)).lower().split())
slug = lambda v: re.sub(r"[^a-z0-9]+", "-", norm(v).replace("&", " e ")).strip("-")
suffix = lambda k: hashlib.sha1(k.encode()).hexdigest()[:8]


def price(v):
    try:
        return f"R$ {float(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except ValueError:
        return str(v)


with open("catalogo.csv", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    if set(COLS) - set(reader.fieldnames or []):
        raise SystemExit("Colunas ausentes no CSV: " + ", ".join(set(COLS) - set(reader.fieldnames or [])))
    rows = [{c: (r.get(c) or "").strip() for c in COLS} for r in reader]
if not rows:
    raise SystemExit("CSV vazio.")

urlmap = json.loads(MAP.read_text(encoding="utf-8")) if MAP.exists() else {}
used = set()
for r in rows:
    r["ISBN"] = r["ISBN"] or "ND"
    key = "isbn:" + norm(r["ISBN"]) if norm(r["ISBN"]) not in ND else "bib:" + "|".join(norm(r[c]) for c in ("Titulo", "Autor", "Editora", "Ano"))
    if key not in urlmap:
        parts = ([slug(r["ISBN"])] if norm(r["ISBN"]) not in ND else []) + [slug(r[c]) for c in ("Titulo", "Autor", "Editora", "Ano")]
        s = "-".join(p for p in parts if p) + "-" + suffix(key)
        if s in used or s in urlmap.values():
            s += "-" + suffix(key + str(len(urlmap)))
        urlmap[key] = s
    r["_slug"] = urlmap[key]
    used.add(r["_slug"])
MAP.write_text(json.dumps(urlmap, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

(OUT / "livro").mkdir(parents=True, exist_ok=True)
(OUT / "dados").mkdir(exist_ok=True)
for p in (OUT / "livro").glob("*.html"):
    p.unlink()

keys = {"isbn": "ISBN", "autor": "Autor", "titulo": "Titulo", "editora": "Editora", "ano": "Ano", "estante": "Estante", "preco": "Preco", "peso": "Peso", "idioma": "Idioma", "slug": "_slug"}
(OUT / "dados" / "catalogo.json").write_text(json.dumps([{k: r[v] for k, v in keys.items()} for r in rows], ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

for r in rows:
    url = f"{BASE}/livro/{r['_slug']}"
    wa = "https://wa.me/5511981350566?text=" + up.quote(f"Olá! Gostaria de receber fotos detalhadas deste exemplar:\n\n{r['Titulo']}, {r['Autor']} — {price(r['Preco'])}")
    ld = json.dumps({"@context": "https://schema.org", "@type": "Book", "name": r["Titulo"], "author": {"@type": "Person", "name": r["Autor"]}, "publisher": {"@type": "Organization", "name": r["Editora"]},
                     "isbn": r["ISBN"] if r["ISBN"] != "ND" else None, "datePublished": r["Ano"] if r["Ano"].isdigit() else None, "inLanguage": r["Idioma"],
                     "numberOfPages": int(r["Paginas"]) if r["Paginas"].isdigit() else None, "url": url}, ensure_ascii=False, separators=(",", ":"))
    tabela = "".join(f"<tr><th>{l}</th><td>{esc(r[k])}{' g' if k == 'Peso' else ''}</td></tr>" for l, k in LABELS)
    (OUT / "livro" / f"{r['_slug']}.html").write_text(f'''<!doctype html><html lang="pt-BR"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(r["Titulo"])} — {esc(r["Autor"])} | Sebo Menos Telas</title>
<meta name="description" content="{esc(r["Titulo"])} — {esc(r["Autor"])}, {esc(r["Editora"])}, {esc(r["Ano"])}. Exemplar usado disponível no Sebo Menos Telas.">
<meta name="robots" content="index,follow"><link rel="canonical" href="{esc(url)}">
<link rel="icon" href="/favicon.png" type="image/png">
<script type="application/ld+json">{ld}</script>
<style>{CSS}</style>
</head><body><a class="voltar" href="/">← Garimpar outros livros</a><main><h1>{esc(r["Titulo"])}</h1><p class="autor">{esc(r["Autor"])}</p><p class="preco">{esc(price(r["Preco"]))}</p><table><tbody>{tabela}</tbody></table><a class="acao" href="{esc(wa)}" target="_blank" rel="noopener noreferrer nofollow">Pedir fotos detalhadas pelo WhatsApp</a></main><footer>Desde 2017 · São Paulo, SP · Sebo Menos Telas</footer></body></html>''', encoding="utf-8")

for nome in ("index.html", "sobre.html", "404.html", "favicon.png", "logo.png"):
    shutil.copy2(nome, OUT / nome)

(OUT / ".nojekyll").write_text("")
(OUT / "CNAME").write_text(up.urlparse(BASE).netloc + "\n")
urls = [f"{BASE}/", f"{BASE}/sobre"] + [f"{BASE}/livro/{r['_slug']}" for r in rows]
(OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(f"  <url><loc>{esc(u)}</loc></url>" for u in urls) + "\n</urlset>\n", encoding="utf-8")
(OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
print(f"Gerado: {OUT.resolve()} ({len(rows)} livros)")
