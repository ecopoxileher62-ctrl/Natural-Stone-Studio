from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from fit import source

root = Path("development/records")
folder = root/"G4-CODEX/G4-23-ACDE-VISUAL"
rows = ("C", "D", "E")
image = Image.new("RGB", (1800, 1740), "#f0f2f3")
draw = ImageDraw.Draw(image)
regular = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 25)
small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
for i, style in enumerate(rows):
    y = 20 + 575*i
    original, _ = source(style)
    wb = root/f"G4-WORKBUDDY/G4-03-VISUAL-ACCEPTANCE-20261218/five-style-120m2/style-{style}/sample.png"
    codex = next((root/"G4-CODEX/G4-15").glob(f"matrix*/{style}-1200x1200/**/sample.png"))
    for j, (label, path) in enumerate(zip(
        (f"{style} · G0 登记原图", "WorkBuddy · 120㎡ 历史样板", "Codex · 120㎡ / 1200×1200 mm"),
        (original, wb, codex), strict=True)):
        x = 20 + j*595
        draw.rounded_rectangle((x,y,x+570,y+550),radius=12,fill="white")
        draw.text((x+14,y+10),label,font=regular,fill="#172531")
        with Image.open(path) as opened:
            tile = opened.convert("RGB")
            tile.thumbnail((542,470),Image.Resampling.LANCZOS)
            image.paste(tile,(x+(570-tile.width)//2,y+60+(470-tile.height)//2))
image.save(folder/"CDE-comparison.png")
