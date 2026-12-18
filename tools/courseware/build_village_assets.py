from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parents[2]
out = root / 'assets/codecombat/运行素材/新手村场景'
source = out / '四区石板地面_原图_v1.png'
Image.open(source).convert('RGB').resize((1024, 1024), Image.Resampling.LANCZOS).save(out / 'village-floors-v1.png')
# Deterministic crops only; no synthesized pixels or creative retouching.
whales = Image.open(root / 'assets/codecombat/DeepSeek素材/06-用户小蓝鲸三姿态.png').convert('RGBA')
sheet = Image.new('RGBA', (768, 256))
for i in range(3):
    cell = whales.crop((i * 724, 0, (i + 1) * 724, 724))
    crop = cell.crop(cell.getchannel('A').point(lambda a: 255 if a > 20 else 0).getbbox())
    crop.thumbnail((236, 210), Image.Resampling.LANCZOS)
    sheet.alpha_composite(crop, (i * 256 + (256 - crop.width) // 2, 232 - crop.height))
sheet.save(out / 'whale-companion-v1.png')
print('Saved floor atlas and 3 companion poses:', out)
