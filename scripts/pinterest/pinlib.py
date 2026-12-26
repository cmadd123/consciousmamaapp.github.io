"""
Shared helpers for the MomRise Pinterest pipeline.

Legal posture (see README.md):
- Pin images are MomRise-designed cards rendered from recipe FACTS only
  (name, times, servings, ingredient list). No third-party photos, ever.
  The curated recipes' image_url fields point at food bloggers' own
  copyrighted photos; this module never downloads or reuses them.
- Every card and pin description credits the source site ("Recipe adapted
  from <domain>"), matching the attribution on the recipe page itself.
- Font: Andika New Basic (SIL Open Font License), shipped in assets/fonts.
"""
import json
import os
import re
import html as htmlmod
from PIL import Image, ImageDraw, ImageFont

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RDIR = os.path.join(REPO, "r")
SITE = "https://momrise.app"
FONT_R = os.path.join(REPO, "assets", "fonts", "AndikaNewBasic-R.ttf")
FONT_B = os.path.join(REPO, "assets", "fonts", "AndikaNewBasic-B.ttf")
ICON = os.path.join(REPO, "app_store_assets", "brand", "momrise-icon-square-512.png")

TOP, BOT = (215, 242, 235), (255, 233, 225)
TEAL, INK, MUTED, WHITE = (42, 111, 103), (40, 52, 50), (98, 112, 110), (255, 255, 255)
PIN_W, PIN_H = 1000, 1500          # Pinterest's recommended 2:3


# ── catalog ──────────────────────────────────────────────────────────────
def _iso_minutes(v):
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?", v or "")
    return (int(m.group(1) or 0) * 60 + int(m.group(2) or 0)) if m else 0


def load_recipe(slug):
    path = os.path.join(RDIR, slug, "index.html")
    s = open(path, encoding="utf-8").read()
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        d = json.loads(block)
        if d.get("@type") == "Recipe":
            author = d.get("author") or {}
            return {
                "slug": slug,
                "name": htmlmod.unescape(d.get("name", "")).strip(),
                "category": d.get("recipeCategory") or "",
                "total_min": _iso_minutes(d.get("totalTime")) or _iso_minutes(d.get("cookTime")),
                "yield": d.get("recipeYield") or "",
                "ingredients": [re.sub(r"\s+", " ", i).strip() for i in d.get("recipeIngredient", [])],
                "source_domain": author.get("name", ""),
                "source_url": author.get("url", ""),
                "url": f"{SITE}/r/{slug}/",
            }
    return None


def catalog():
    out = []
    for slug in sorted(os.listdir(RDIR)):
        if os.path.isfile(os.path.join(RDIR, slug, "index.html")):
            r = load_recipe(slug)
            if r and r["name"]:
                out.append(r)
    return out


# ── copy ─────────────────────────────────────────────────────────────────
def fmt_time(m):
    if not m:
        return ""
    h, mm = divmod(m, 60)
    return f"{h} hr {mm} min" if h and mm else (f"{h} hr" if h else f"{mm} min")


def short_name(name):
    """Drop SEO subtitles ("Crockpot Ravioli Lasagna: A Hands-Off ...")."""
    head = name.split(":")[0].strip()
    return head if len(head.split()) >= 2 else name


def fmt_time_short(m):
    if not m:
        return ""
    h, mm = divmod(m, 60)
    return f"{h}h {mm}m" if h and mm else (f"{h} hr" if h else f"{mm} min")


def pin_text(r, board=""):
    """Title / description / alt text / link for one pin (Pinterest limits respected)."""
    t = fmt_time(r["total_min"])
    title = short_name(r["name"])[:100]
    bits = [b for b in [t, r["yield"], f'{len(r["ingredients"])} ingredients'] if b]
    desc = (f'{r["name"]}: {" · ".join(bits)}. '
            f'Save it to your weekly meal plan and grocery list in the free MomRise app. '
            f'Recipe adapted from {r["source_domain"]}.') if r["source_domain"] else \
           (f'{r["name"]}: {" · ".join(bits)}. Save it to your weekly meal plan and grocery list in the free MomRise app.')
    alt = f'Recipe card for {r["name"]}' + (f', {t}' if t else '') + f', with its ingredient list.'
    q = "src=pinterest" + (f"&board={board}" if board else "")
    return {"title": title, "description": desc[:500], "alt_text": alt[:500], "link": f'{r["url"]}?{q}'}


# ── render ───────────────────────────────────────────────────────────────
def _font(path, size):
    return ImageFont.truetype(path, size)


def _wrap(draw, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _ellipsize(draw, text, font, width):
    if draw.textlength(text, font=font) <= width:
        return text
    while text and draw.textlength(text + "…", font=font) > width:
        text = text[:-1]
    return text.rstrip() + "…"


def render_card(r, out_path):
    grad = Image.linear_gradient("L").resize((PIN_W, PIN_H))
    img = Image.composite(Image.new("RGB", (PIN_W, PIN_H), BOT), Image.new("RGB", (PIN_W, PIN_H), TOP), grad)
    d = ImageDraw.Draw(img)
    M = 70

    # category pill
    pill = " · ".join(b for b in [r["category"].upper(), fmt_time(r["total_min"]).upper()] if b)
    y = 80
    if pill:
        f = _font(FONT_B, 34)
        w = d.textlength(pill, font=f)
        d.rounded_rectangle([M, y, M + w + 56, y + 64], radius=32, fill=TEAL)
        d.text((M + 28, y + 9), pill, font=f, fill=WHITE)
        y += 104

    # title: largest size that fits in 4 lines
    for size in (96, 88, 80, 72, 64, 58):
        f = _font(FONT_B, size)
        lines = _wrap(d, short_name(r["name"]), f, PIN_W - 2 * M)
        if len(lines) <= 4:
            break
    lines = lines[:4]
    for ln in lines:
        d.text((M, y), ln, font=f, fill=INK)
        y += int(size * 1.15)
    y += 55

    # facts row
    facts = [(fmt_time_short(r["total_min"]) or "—", "total"),
             (re.sub(r"\s*servings?", "", r["yield"]) or "—", "servings"),
             (str(len(r["ingredients"])), "ingredients")]
    fw = (PIN_W - 2 * M - 2 * 24) // 3
    fv, fl = _font(FONT_B, 46), _font(FONT_R, 30)
    for i, (v, lab) in enumerate(facts):
        x0 = M + i * (fw + 24)
        d.rounded_rectangle([x0, y, x0 + fw, y + 150], radius=28, fill=WHITE)
        v = _ellipsize(d, v, fv, fw - 30)
        d.text((x0 + (fw - d.textlength(v, font=fv)) / 2, y + 26), v, font=fv, fill=TEAL)
        d.text((x0 + (fw - d.textlength(lab, font=fl)) / 2, y + 90), lab, font=fl, fill=MUTED)
    y += 190

    # ingredients card
    card_bottom = PIN_H - 250
    d.rounded_rectangle([M, y, PIN_W - M, card_bottom], radius=36, fill=WHITE)
    fh, fi = _font(FONT_B, 42), _font(FONT_R, 36)
    d.text((M + 44, y + 36), "What you'll need", font=fh, fill=INK)
    iy = y + 110
    room = (card_bottom - 20 - iy) // 54
    ings = r["ingredients"]
    show = ings[:room - 1] if len(ings) > room else ings[:room]
    for ing in show:
        d.ellipse([M + 48, iy + 17, M + 62, iy + 31], fill=TEAL)
        d.text((M + 84, iy), _ellipsize(d, ing, fi, PIN_W - 2 * M - 130), font=fi, fill=INK)
        iy += 54
    if len(ings) > len(show):
        d.text((M + 84, iy), f"+ {len(ings) - len(show)} more on the recipe page", font=fi, fill=MUTED)

    # footer: brand + attribution
    icon = Image.open(ICON).convert("RGBA").resize((96, 96), Image.LANCZOS)
    mask = Image.new("L", (96, 96), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, 95, 95], radius=22, fill=255)
    fy = PIN_H - 205
    img.paste(icon, (M, fy), mask)
    d.text((M + 120, fy + 2), "MomRise", font=_font(FONT_B, 48), fill=TEAL)
    d.text((M + 120, fy + 58), "Plan it. Shop it. Done.", font=_font(FONT_R, 32), fill=MUTED)
    if r["source_domain"]:
        a = f'Recipe adapted from {r["source_domain"]}'
        fa = _font(FONT_R, 28)
        d.text(((PIN_W - d.textlength(a, font=fa)) / 2, PIN_H - 70), a, font=fa, fill=MUTED)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, optimize=True)
    return out_path
