"""Build the forwarding site for the old Hebrew domain (מסגרייתיונהלוי.com → yonalevi.com).

GitHub Pages can't answer with a 301, so every page the old site had gets a small page that sends the visitor on at
once (location.replace + an instant meta refresh, which Google treats as a permanent redirect) and carries the same
title, description and share card, so a link shared before the move still previews. Any other path lands on 404.html,
which forwards to the same path on the new domain.

usage: python -I make_redirect_site.py <live_pages.txt> <out dir> <gbp jpg dir>
"""
import html
import pathlib
import re
import shutil
import sys
import urllib.request

OLD = "https://xn--6dbecbraadzn1ag6g4a.com"
NEW = "https://yonalevi.com"
pages_file, out_dir, gbp_dir = (pathlib.Path(a) for a in sys.argv[1:4])
out = out_dir
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)

FORWARD_JS = f'location.replace("{NEW}"+location.pathname+location.search+location.hash)'
KEEP = re.compile(
    r'<meta\s+(?:property|name)="(?:description|og:[a-z_:]+|twitter:[a-z_:]+)"[^>]*>', re.I
)


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "yona-move/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def stub(url: str) -> str:
    page = fetch(url)
    path = url[len(OLD):] or "/"
    new_url = NEW + path
    lang = "en" if path.startswith("/en/") or path == "/en" else "he"
    title_m = re.search(r"<title>(.*?)</title>", page, re.S)
    title = title_m.group(1).strip() if title_m else "Yona Levi Ironworks"
    metas = [m.replace(OLD, NEW) for m in KEEP.findall(page)]
    # og:url must name the new address even if the old page wrote it differently
    metas = [re.sub(r'(property="og:url"\s+content=")[^"]*', rf"\g<1>{new_url}", m) for m in metas]
    moved = (
        f'האתר עבר לכתובת <a href="{new_url}">yonalevi.com</a>'
        if lang == "he"
        else f'This site has moved to <a href="{new_url}">yonalevi.com</a>'
    )
    return "\n".join(
        [
            "<!DOCTYPE html>",
            f'<html lang="{lang}" dir="{"rtl" if lang == "he" else "ltr"}">',
            "<head>",
            '<meta charset="utf-8">',
            f"<title>{title}</title>",
            f'<link rel="canonical" href="{new_url}">',
            f'<meta http-equiv="refresh" content="0; url={new_url}">',
            f"<script>{FORWARD_JS}</script>",
            *metas,
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            "</head>",
            f'<body style="font-family:system-ui,sans-serif;padding:2rem">{moved}</body>',
            "</html>",
            "",
        ]
    )


urls = [u.strip() for u in pages_file.read_text(encoding="utf-8").splitlines() if u.strip()]
for url in urls:
    assert url.startswith(OLD + "/"), url
    rel = url[len(OLD) + 1:]
    target = out / rel / "index.html" if rel else out / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(stub(url), encoding="utf-8", newline="\n")
    print("page", "/" + rel)

(out / "404.html").write_text(
    "\n".join(
        [
            "<!DOCTYPE html>",
            '<html lang="he" dir="rtl">',
            "<head>",
            '<meta charset="utf-8">',
            "<title>מסגריית יונה לוי · yonalevi.com</title>",
            f"<script>{FORWARD_JS}</script>",
            f'<noscript><meta http-equiv="refresh" content="0; url={NEW}/"></noscript>',
            '<meta name="robots" content="noindex">',
            "</head>",
            f'<body style="font-family:system-ui,sans-serif;padding:2rem">האתר עבר לכתובת <a href="{NEW}/">yonalevi.com</a></body>',
            "</html>",
            "",
        ]
    ),
    encoding="utf-8",
    newline="\n",
)

# the Google Business Profile's live posts show these photos from the old address
(out / "gbp").mkdir()
for jpg in sorted(gbp_dir.glob("*.jpg")):
    shutil.copy2(jpg, out / "gbp" / jpg.name)
    print("photo", "/gbp/" + jpg.name)

(out / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8", newline="\n")
(out / ".nojekyll").write_text("", encoding="utf-8")
(out / "CNAME").write_text("xn--6dbecbraadzn1ag6g4a.com\n", encoding="utf-8", newline="\n")
(out / "README.md").write_text(
    "\n".join(
        [
            "# yona-hebrew-domain",
            "",
            "The company's Hebrew domain, מסגרייתיונהלוי.com (xn--6dbecbraadzn1ag6g4a.com), served by GitHub Pages so that",
            "every address on it keeps working after the site moved to **https://yonalevi.com** (6.12.2026).",
            "",
            "- Every page the old site had forwards to the same page on yonalevi.com at once (script + instant meta",
            "  refresh, with a canonical link) and keeps its title and share card.",
            "- Any other path lands on 404.html, which forwards to the same path on yonalevi.com.",
            "- `gbp/` holds the photos that the Google Business Profile's posts load from the old address.",
            "",
            "The site itself lives in israelvaday/yona-ironworks. Built by make_redirect_site.py from the old sitemap.",
            "If the domain's DNS ever moves to a host that can send real 301s (Squarespace forwarding, Cloudflare),",
            "this repository can go.",
            "",
        ]
    ),
    encoding="utf-8",
    newline="\n",
)
print("done:", len(urls), "pages")
