"""
Render a MomRise recipe card (r/<slug>/pin.png) for every recipe page and
point each page's images at it instead of the food blogger's photo.

Why: the curated recipes' image_url values hotlink third-party blog photos
(copyrighted by those bloggers). Those photos were showing as the page hero,
og:image (what Pinterest/Facebook/iMessage previews pull) and the schema.org
Recipe image (what Rich Pins use). This replaces all three with a card we
own, and removes the hero <img> (the card repeats the ingredient list, so a
hero is redundant on the page itself).

Idempotent. Run after scripts/generate-recipe-pages.js:
    python scripts/pinterest/make_cards.py
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import pinlib  # noqa: E402

HERO_RE = re.compile(r'\s*<div class="hero"><img [^>]*></div>')
LD_RE = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)


def own_url(slug):
    return f"{pinlib.SITE}/r/{slug}/pin.png"


def fix_page(slug):
    path = os.path.join(pinlib.RDIR, slug, "index.html")
    s = open(path, encoding="utf-8").read()
    old_imgs = set()

    def ld(m):
        try:
            d = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        if d.get("@type") != "Recipe":
            return m.group(0)
        old_imgs.update(i for i in (d.get("image") or []) if i != own_url(slug))
        d["image"] = [own_url(slug)]
        return m.group(1) + "\n" + json.dumps(d, indent=2, ensure_ascii=False) + "\n" + m.group(3)

    s2 = LD_RE.sub(ld, s)
    s2 = re.sub(r'\s*<meta property="og:image:(?:width|height)" content="\d+">', '', s2)
    s2 = re.sub(r'<meta property="og:image" content="[^"]*">',
                f'<meta property="og:image" content="{own_url(slug)}">\n  '
                f'<meta property="og:image:width" content="{pinlib.PIN_W}">\n  '
                f'<meta property="og:image:height" content="{pinlib.PIN_H}">', s2, count=1)
    s2 = HERO_RE.sub("", s2)
    for u in old_imgs:
        s2 = s2.replace(u, own_url(slug))
    if s2 != s:
        open(path, "w", encoding="utf-8", newline="").write(s2)
    return old_imgs


def main():
    recipes = pinlib.catalog()
    replaced = {}
    for r in recipes:
        pinlib.render_card(r, os.path.join(pinlib.RDIR, r["slug"], "pin.png"))
        for u in fix_page(r["slug"]):
            replaced[u] = r["slug"]
    # catalog page thumbnails
    idx = os.path.join(pinlib.RDIR, "index.html")
    if os.path.exists(idx):
        s = open(idx, encoding="utf-8").read()
        s2 = s
        for r in recipes:
            s2 = re.sub(rf'(<a href="/r/{re.escape(r["slug"])}/"><img src=")[^"]*(")',
                        rf'\g<1>/r/{r["slug"]}/pin.png\g<2>', s2)
        if s2 != s:
            open(idx, "w", encoding="utf-8", newline="").write(s2)
    print(f"cards: {len(recipes)}  third-party image refs replaced: {len(replaced)}")


if __name__ == "__main__":
    main()
