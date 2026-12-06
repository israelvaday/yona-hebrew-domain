"""Check the live site after the move to yonalevi.com: links on the new domain, forwarding from the old ones.

usage: python -I -X utf8 tools/live_move_check.py   (exit 0 = every check passed)
"""
import json
import re
import sys
import urllib.error
import urllib.request

NEW = "https://yonalevi.com"
OLD = "https://xn--6dbecbraadzn1ag6g4a.com"
VERIFY = '<meta name="google-site-verification" content="hEtZlJhZtyw8QRVkMihw7-aWXq49dv8RiENbaHjXHRA">'
UA = {"User-Agent": "Mozilla/5.0 (move-check)"}
fails = []


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


raw = urllib.request.build_opener(NoRedirect)


def get(url, follow=True):
    req = urllib.request.Request(url, headers=UA)
    try:
        r = (urllib.request.urlopen if follow else raw.open)(req, timeout=30)
        return r.status, r.headers, r.read().decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode("utf-8", "replace"), url


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def page(path):
    st, h, body, final = get(NEW + path)
    check(st == 200, f"{path} -> {st}")
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', body)
    ogurl = re.search(r'property="og:url" content="([^"]+)"', body)
    ogimg = re.search(r'property="og:image" content="([^"]+)"', body)
    alts = re.findall(r'<link rel="alternate" hrefLang="([^"]+)" href="([^"]+)"', body)
    check(bool(canon) and canon.group(1).startswith(NEW + "/"), f"{path} canonical {canon and canon.group(1)}")
    check(bool(ogurl) and ogurl.group(1).startswith(NEW + "/"), f"{path} og:url {ogurl and ogurl.group(1)}")
    check(bool(ogimg) and ogimg.group(1).startswith(NEW + "/"), f"{path} og:image {ogimg and ogimg.group(1)[:80]}")
    check(alts and all(u.startswith(NEW + "/") for _, u in alts), f"{path} hreflang {len(alts)} links")
    stray = sorted(set(re.findall(r"https?://(?:www\.)?(?:xn--6dbecbraadzn1ag6g4a\.com|israelvaday\.github\.io)[^\"'<\s]*", body)))
    check(not stray, f"{path} no old-domain links ({len(stray)}: {stray[:3]})")
    ld = re.findall(r'<script type="application/ld\+json">(.*?)</script>', body, re.S)
    urls = set()
    for blob in ld:
        urls |= set(re.findall(r'"(https?://[^"]+)"', blob))
    site_urls = [u for u in urls if "yonalevi.com" in u or "xn--" in u or "github.io" in u]
    check(site_urls and all(u.startswith(NEW) for u in site_urls), f"{path} JSON-LD urls {len(site_urls)} on yonalevi.com")
    return body


page("/")
page("/en/")
page("/projects/")

# http -> https, www -> apex
st, h, _, _ = get("http://yonalevi.com/", follow=False)
check(st in (301, 308) and h.get("Location", "").startswith("https://yonalevi.com"), f"http -> {st} {h.get('Location')}")
st, h, _, _ = get("https://www.yonalevi.com/", follow=False)
check(st in (301, 308) and h.get("Location", "").startswith("https://yonalevi.com"), f"www -> {st} {h.get('Location')}")

# sitemap, robots, AI files
st, _, sm, _ = get(NEW + "/sitemap.xml")
locs = re.findall(r"<loc>([^<]+)</loc>", sm)
check(st == 200 and locs and all(u.startswith(NEW + "/") for u in locs), f"sitemap {len(locs)} urls, all on yonalevi.com")
st, _, rb, _ = get(NEW + "/robots.txt")
check(f"Sitemap: {NEW}/sitemap.xml" in rb, "robots.txt names the new sitemap")
st, _, llms, _ = get(NEW + "/llms.txt")
line = next((l for l in llms.splitlines() if "Website" in l), "")
check("https://yonalevi.com/" in line, f"llms.txt: {line[:140]}")
st, _, ai, _ = get(NEW + "/ai.txt")
check(st == 200 and "yonalevi.com" in ai, "ai.txt names yonalevi.com")

# old Hebrew domain: every path forwards to the same path on the new one
for path in ["/", "/en/", "/projects/", "/en/projects/", "/no-such-page/"]:
    st, h, body, _ = get(OLD + path)
    m = re.search(r'http-equiv="refresh" content="0; url=([^"]+)"', body)
    js = "location.replace(\"https://yonalevi.com\"+location.pathname" in body
    target = m.group(1) if m else ("(404 script)" if js else None)
    ok = js and (m is None or m.group(1) == NEW + path or path == "/no-such-page/")
    check(ok, f"old {path} -> {st} forwards to {target}")
    if path != "/no-such-page/":  # Search Console's Change of Address needs the old property verified (~180 days)
        check(VERIFY in body, f"old {path} keeps the Search Console tag hEtZ…")
st, _, _, _ = get(OLD + "/gbp/cw-done-day.jpg")
check(st == 200, f"old /gbp/cw-done-day.jpg -> {st}")

# github.io project address
st, h, _, _ = get("https://israelvaday.github.io/yona-ironworks/", follow=False)
check(st == 301 and "yonalevi.com" in h.get("Location", ""), f"github.io -> {st} {h.get('Location')}")

print("\nFAILS:", len(fails))
for f in fails:
    print("  ", f)
sys.exit(1 if fails else 0)
