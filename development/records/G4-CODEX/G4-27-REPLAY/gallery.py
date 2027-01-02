from pathlib import Path
import json
import ezdxf
from PIL import Image, ImageDraw, ImageFont
from fit import source

folder = Path(__file__).resolve().parent
root = folder.parent
cases = [root/"G4-16-VISUAL/A1200", folder/"B1200-compound",
         root/"G4-15/matrix/C-1200x1200", root/"G4-15/matrix/D-1200x1200",
         root/"G4-15/matrix-extra/E-1200x1200"]
font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 26)
sheet = Image.new("RGB",(1930,5*640),"#f2f4f5")
draw = ImageDraw.Draw(sheet)
for row, (style, case) in enumerate(zip("ABCDE", cases, strict=True)):
    layout = json.loads(next(case.rglob("layout.json")).read_bytes())
    request = json.loads(next(case.rglob("request.json")).read_bytes())
    print(style,case.name,request["seed"],request["size"],request["area"],len(layout["faces"]),len(layout["deviations"]))
    original, digest = source(style)
    assert request["reference"] == digest
    y = row*640
    for j, title in enumerate((style+"  ·  登记原图","实测全图  ·  "+str(len(layout["faces"]))+" 块","中心局部  ·  4 × 3.33 m")):
        x = 12 + 640*j
        draw.rectangle((x,y+6,x+625,y+631),fill="white")
        draw.text((x+16,y+16),title,font=font,fill="#18463e")
    src = Image.open(original).convert("RGB")
    src.thumbnail((600,540),Image.Resampling.LANCZOS)
    sheet.paste(src,(325-src.width//2,y+344-src.height//2))
    lines = [list(e.get_points("xy")) for e in ezdxf.readfile(case/"plan.dxf").modelspace().query("LWPOLYLINE") if e.dxf.layer=="OF-填充"]
    assert lines
    for j,scale in enumerate((.05,.15)):
        tile = Image.new("RGB",(1800,1500),"white")
        pen = ImageDraw.Draw(tile)
        for line in lines:
            pen.line([(900+(x-6000)*scale*3,750-(v-5000)*scale*3) for x,v in line],fill="#14282a",width=4 if j else 3)
        pen.rectangle((0,0,1799,1499),outline="#637274",width=3)
        sheet.paste(tile.resize((600,500),Image.Resampling.LANCZOS),(665+640*j,y+94))
    sheet.crop((0,y,1930,y+640)).save(folder/f"{style}.png")
sheet.save(folder/"ABCDE.png")
sheet.thumbnail((700,1200))
sheet.save(folder/"overview.png")
