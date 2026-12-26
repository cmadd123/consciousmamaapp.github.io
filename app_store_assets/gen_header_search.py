"""
Build the App Store "Header and Search Results" assets (added to App Store
Connect Oct 2026) from the existing screenshots in this folder.

Outputs (header_search/):
- universal_16x9_5244x2950.png  one asset for both slots
- header_21x9_3840x1646.png     product-page header (crops top/bottom)
- search_3x2_3840x2560.png      search-results asset (crops sides)

All text and phones sit inside the area both crops keep. No Learning Path UI
(feature removed 2026-12); the calendar shot is avoided (its "Learning" chip).
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "header_search")
W, H = 5244, 2950
TOP, BOT = (215, 242, 235), (255, 233, 225)
TEAL, SUB = (42, 111, 103), (74, 98, 95)
BOLD, REG = r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\segoeui.ttf"


def meal_screen():
    """Phone screen inside ios_6.7_marketing/03_meal_plan.png (regen_screenshots.py math)."""
    cw, ch = 1290, 2796
    hs = int(cw * 0.068)
    font = ImageFont.truetype(BOLD, hs)
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    th = lambda t: d.textbbox((0, 0), t, font=font)[3] - d.textbbox((0, 0), t, font=font)[1]
    top = int(ch * 0.055) + th("Plan the week.") + int(hs * 0.18) + th("Hit the budget.") + int(ch * 0.045)
    tw = int(cw * 0.78)
    left = (cw - tw) // 2
    return Image.open(os.path.join(HERE, "ios_6.7_marketing", "03_meal_plan.png")).convert("RGB").crop(
        (left, top, left + tw, top + int(2796 * tw / 1290)))


def phone(img, h):
    w = round(h * img.width / img.height)
    im = img.convert("RGBA").resize((w, h), Image.LANCZOS)
    r = int(w * 0.075)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([(0, 0), (w - 1, h - 1)], radius=r, fill=255)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(im, (0, 0), m)
    b = 60
    sh = Image.new("RGBA", (w + 4 * b, h + 4 * b), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([(2 * b, 2 * b), (2 * b + w, 2 * b + h)], radius=r, fill=(0, 0, 0, 70))
    return out, sh.filter(ImageFilter.GaussianBlur(b)), b


def main():
    os.makedirs(OUT, exist_ok=True)
    grad = Image.linear_gradient("L").resize((W, H))          # smooth top -> bottom
    canvas = Image.composite(Image.new("RGB", (W, H), BOT), Image.new("RGB", (W, H), TOP), grad).convert("RGBA")
    shots = [  # back phones first, front last
        (Image.open(os.path.join(HERE, "ios_6.7", "07_grocery_instacart.png")), 2600, 620, 1780),
        (Image.open(os.path.join(HERE, "ios_6.7", "04_milestones.png")), 3880, 620, 1780),
        (meal_screen(), 3170, 470, 2080),
    ]
    for img, x, y, h in shots:
        ph, sh, b = phone(img, h)
        canvas.alpha_composite(sh, (x - 2 * b + 12, y - 2 * b + 24))
        canvas.alpha_composite(ph, (x, y))
    d = ImageDraw.Draw(canvas)
    hf, sf = ImageFont.truetype(BOLD, 330), ImageFont.truetype(REG, 132)
    x, y = 600, 880
    for t in ["Mom life,", "simplified."]:
        d.text((x, y), t, font=hf, fill=TEAL)
        y += d.textbbox((0, 0), t, font=hf)[3] + 40
    y += 70
    for t in ["Meals, milestones, and the", "family calendar in one place."]:
        d.text((x, y), t, font=sf, fill=SUB)
        y += d.textbbox((0, 0), t, font=sf)[3] + 22
    u = canvas.convert("RGB")
    u.save(os.path.join(OUT, "universal_16x9_5244x2950.png"), optimize=True)
    hh = round(W * 9 / 21)
    u.crop((0, (H - hh) // 2, W, (H - hh) // 2 + hh)).resize((3840, 1646), Image.LANCZOS).save(
        os.path.join(OUT, "header_21x9_3840x1646.png"), optimize=True)
    sw = round(H * 1.5)
    u.crop(((W - sw) // 2, 0, (W - sw) // 2 + sw, H)).resize((3840, 2560), Image.LANCZOS).save(
        os.path.join(OUT, "search_3x2_3840x2560.png"), optimize=True)
    print("wrote", sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
