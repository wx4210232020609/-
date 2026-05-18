"""生成 TabBar 图标 — 简约文字风格"""
import os
from PIL import Image, ImageDraw, ImageFont

ICON_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        'miniprogram', 'images')
SIZE = 81
ACTIVE = (255, 107, 53, 255)    # #FF6B35
INACTIVE = (153, 153, 153, 255)  # #999

ICONS = [
    ('home', '首'),
    ('category', '类'),
    ('search', '搜'),
    ('profile', '我'),
]


def get_font():
    fps = ['C:/Windows/Fonts/simhei.ttf', 'C:/Windows/Fonts/msyh.ttc',
           'C:/Windows/Fonts/simsun.ttc']
    for fp in fps:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, 52)
    return ImageFont.load_default()


def make(text, color, path):
    img = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = get_font()
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((SIZE - tw) // 2, (SIZE - th) // 2 - 2), text, font=font, fill=color)
    img.save(path)
    print(f'  {os.path.basename(path)}')


font = get_font()
for name, char in ICONS:
    make(char, ACTIVE, os.path.join(ICON_DIR, f'{name}-active.png'))
    make(char, INACTIVE, os.path.join(ICON_DIR, f'{name}.png'))

print('Done - 8 icons generated')
