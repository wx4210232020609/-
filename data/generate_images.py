"""为所有菜谱生成占位封面图（彩色背景 + 菜名）"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageDraw, ImageFont
from app import create_app
from models.dish import Dish

app = create_app()

# 每个菜系一个颜色
CUISINE_COLORS = [
    '#FF6B35', '#E74C3C', '#E67E22', '#F39C12', '#2ECC71',
    '#1ABC9C', '#3498DB', '#9B59B6', '#E91E63', '#00BCD4',
    '#FF5722', '#795548', '#607D8B', '#8BC34A', '#FF9800',
]

FONT_SIZE = 36
WIDTH, HEIGHT = 800, 600


def get_font(size=FONT_SIZE):
    """尝试加载中文字体"""
    font_paths = [
        'C:/Windows/Fonts/simhei.ttf',
        'C:/Windows/Fonts/msyh.ttc',
        'C:/Windows/Fonts/simsun.ttc',
    ]
    for fp in font_paths:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def generate():
    with app.app_context():
        dishes = Dish.query.all()
        font = get_font()
        small_font = get_font(20)
        upload_dir = os.path.join(app.config['UPLOAD_FOLDER'])

        count = 0
        for i, dish in enumerate(dishes):
            if dish.cover_image and os.path.exists(
                os.path.join(os.path.dirname(upload_dir), dish.cover_image.lstrip('/'))
            ):
                continue  # 已有真实图片则跳过

            color = CUISINE_COLORS[i % len(CUISINE_COLORS)]

            # 创建渐变色背景
            img = Image.new('RGB', (WIDTH, HEIGHT), color)
            draw = ImageDraw.Draw(img)

            # 半透明遮罩（模拟食物图片背景）
            overlay = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 80))
            img.paste(overlay, (0, 0), overlay)

            # 菜名
            name = dish.name
            bbox = draw.textbbox((0, 0), name, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            x = (WIDTH - tw) // 2
            y = (HEIGHT - th) // 2 - 20
            draw.text((x + 2, y + 2), name, font=font, fill='rgba(0,0,0,80)')
            draw.text((x, y), name, font=font, fill='white')

            # 菜系
            cuisine_name = dish.cuisine.name if dish.cuisine else ''
            label = f"「{cuisine_name}」"
            bbox2 = draw.textbbox((0, 0), label, font=small_font)
            sw, sh = bbox2[2] - bbox2[0], bbox2[3] - bbox2[1]
            draw.text(((WIDTH - sw) // 2, y + th + 10), label, font=small_font, fill='rgba(255,255,255,200)')

            # 装饰线条
            for j in range(3):
                line_y = y - 30 + j * 15
                draw.rectangle([x + 20, line_y, x + tw - 20, line_y + 1], fill='rgba(255,255,255,60)')

            filename = f"{dish.id}_{dish.name}.jpg"
            filepath = os.path.join(upload_dir, filename)
            img.save(filepath, 'JPEG', quality=85)

            dish.cover_image = f'/static/uploads/{filename}'
            app.extensions['sqlalchemy'].session.add(dish)
            count += 1

        app.extensions['sqlalchemy'].session.commit()
        print(f'生成了 {count} 张占位封面图')


if __name__ == '__main__':
    generate()
