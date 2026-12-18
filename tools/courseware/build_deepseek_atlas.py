"""Pack approved ImageGen strips; only crop, resize and align (no painted edits)."""
from pathlib import Path
import json
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'assets/codecombat/运行素材/DeepSeek动作'
OUT = SOURCE / '运行图集'
# Source pixels: foot registration was reviewed independently from the weapon bounds.
ROWS = [
    ('move_right', '右向行走四帧_v1.png', .36, [315, 310, 315, 315], 669),
    ('move_left', '左向行走四帧_v1.png', .34, [230, 220, 220, 220], 695),
    ('move_back', '向上行走四帧_v1.png', .34, [275]*4, 700),
    ('move_fore', '向下行走四帧_v1.png', .335, [275]*4, 713),
    ('attack_right', '右向攻击四帧_v3.png', .50, [313, 268, 269, 283], 580),
    ('attack_left', '左向攻击四帧_v2.png', .50, [247, 250, 262, 238], 580),
    ('attack_fore', '向下攻击四帧_v1.png', .34, [275, 275, 275, 275], 697),
    ('attack_back', '向上攻击四帧_v1.png', .34, [267, 268, 267, 270], 694),
    ('hurt', '受击四帧_v1.png', .34, [278, 259, 261, 277], 702),
    ('die', '倒下四帧_v1.png', .38, [266, 248, 242, 242], 657),
]


def build():
    OUT.mkdir(exist_ok=True)
    atlas = Image.new('RGBA', (1280, 320*len(ROWS)))
    metadata = {'image': 'deepseek-actions-v1.png', 'cell': 320, 'anchor': [160, 280], 'animations': {}, 'sources': []}
    for row, (action, file, scale, xs, foot_y) in enumerate(ROWS):
        source = Image.open(SOURCE / file).convert('RGBA')
        assert source.size == (2172, 724), file
        frames = []
        for col in range(4):
            tile = source.crop((col*543, 0, (col+1)*543, 724))
            tile = tile.resize((round(tile.width*scale), round(tile.height*scale)), Image.Resampling.LANCZOS)
            dx, dy = round(160-xs[col]*scale), round(280-foot_y*scale)
            atlas.alpha_composite(tile, (col*320+dx, row*320+dy))
            frames.append([col*320, row*320, 320, 320, 160, 280])
        metadata['animations'][action] = {'rasterFrames': frames, 'bounds': [-160, -280, 320, 320], 'framerate': 8}
        metadata['sources'].append({'action': action, 'file': file, 'scale': scale, 'footX': xs, 'footY': foot_y})
    for direction in ['right', 'left', 'fore', 'back']:
        attack = metadata['animations']['attack_' + direction]
        metadata['animations']['idle_' + direction] = {**attack, 'rasterFrames': [attack['rasterFrames'][3]], 'framerate': 1}
    atlas.save(OUT / metadata['image'], optimize=True)
    (OUT / 'deepseek-actions-v1.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2)+'\n')
    # Review contact sheet only; annotations do not enter the runtime image.
    preview = Image.new('RGBA', atlas.size, '#303842')
    preview.alpha_composite(atlas)
    draw = ImageDraw.Draw(preview)
    for row, (action, *_rest) in enumerate(ROWS):
        draw.text((8, row*320+8), action, fill='white')
        for col in range(4):
            x, y = col*320+160, row*320+280
            draw.line((x-8, y, x+8, y), fill='#70cdb6')
            draw.line((x, y-6, x, y+6), fill='#70cdb6')
    preview.resize((640, 160*len(ROWS))).save(OUT / '动作基线检查.png')
    print(f'{len(ROWS)*4} source frames packed into {OUT}')


if __name__ == '__main__':
    build()
