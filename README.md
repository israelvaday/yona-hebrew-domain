# yona-hebrew-domain

The company's Hebrew domain, מסגרייתיונהלוי.com (xn--6dbecbraadzn1ag6g4a.com), served by GitHub Pages so that
every address on it keeps working after the site moved to **https://yonalevi.com** (6.12.2026).

- Every page the old site had forwards to the same page on yonalevi.com at once (script + instant meta
  refresh, with a canonical link) and keeps its title and share card.
- Any other path lands on 404.html, which forwards to the same path on yonalevi.com.
- `gbp/` holds the photos that the Google Business Profile's posts load from the old address.

The site itself lives in israelvaday/yona-ironworks. Built by tools/make_redirect_site.py from the old sitemap;
`python -I -X utf8 tools/live_move_check.py` checks the new domain and this forwarding, live.
Every page also carries the Hebrew-domain property's Google Search Console tag, so that property stays verified.
Search Console's Change of Address (Hebrew property → yonalevi.com) started on 6.12.2026 and runs about 180 days:
keep this repository and that tag on every page until at least June 2027.
After that, if the domain's DNS ever moves to a host that can send real 301s (Squarespace forwarding, Cloudflare),
this repository can go.
