"""
菜谱自动采集脚本
支持从公开 API 和结构化数据源获取菜谱
定时执行: python tools/fetch_recipes.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app
from models import db
from models.dish import Dish
from models.ingredient import Ingredient
from models.step import Step
from models.cuisine import Cuisine

app = create_app()


def import_recipe(cuisine_name, dish_data, auto_category=True):
    """导入单个菜谱到数据库
    dish_data = {
        'name': '菜名', 'cooking_time': 30, 'difficulty': '中等',
        'taste': '口味', 'description': '简介', 'tips': '贴士',
        'ingredients': [('食材名', '用量', '类型'), ...],
        'steps': ['步骤1', '步骤2', ...]
    }
    返回: (success, message)
    """
    with app.app_context():
        cuisine = Cuisine.query.filter_by(name=cuisine_name).first()
        if auto_category and not cuisine:
            cuisine = Cuisine.query.first()
        if not cuisine:
            return False, f'菜系不存在: {cuisine_name}'

        # 检查重复
        existing = Dish.query.filter_by(name=dish_data['name'], cuisine_id=cuisine.id).first()
        if existing:
            return False, f'已存在: {dish_data["name"]}'

        dish = Dish(
            name=dish_data['name'],
            cuisine_id=cuisine.id,
            province=cuisine.province,
            cooking_time=dish_data.get('cooking_time', 30),
            difficulty=dish_data.get('difficulty', '中等'),
            taste=dish_data.get('taste', ''),
            description=dish_data.get('description', ''),
            tips=dish_data.get('tips', ''),
            cover_image=dish_data.get('cover_image', ''),
            status='上架'
        )
        db.session.add(dish)
        db.session.flush()

        for idx, ing in enumerate(dish_data.get('ingredients', [])):
            db.session.add(Ingredient(
                dish_id=dish.id, name=ing[0], amount=ing[1],
                type=ing[2] if len(ing) > 2 else '主料', sort_order=idx
            ))

        for idx, step in enumerate(dish_data.get('steps', [])):
            db.session.add(Step(dish_id=dish.id, step_number=idx+1, content=step))

        db.session.commit()
        return True, f'导入成功: {dish_data["name"]}'


def fetch_from_local_file(filepath):
    """从本地 JSON 文件批量导入"""
    import json
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    # data 格式: [{'cuisine': '川菜', 'dish': {...}}, ...]
    success, fail = 0, 0
    for item in data:
        ok, msg = import_recipe(item['cuisine'], item['dish'])
        if ok: success += 1
        else: fail += 1
        print(f'  {"+" if ok else "-"} {msg}')
    print(f'\n导入完成: 成功 {success}, 跳过 {fail}')
    return success, fail


# ========== 示例数据模版 ==========
SAMPLE_RECIPES = [
    {
        'cuisine': '川菜',
        'dish': {
            'name': '示例菜名',
            'cooking_time': 30,
            'difficulty': '中等',
            'taste': '麻辣鲜香',
            'description': '这是一道示例菜品，实际使用时会从外部数据源获取',
            'tips': '示例烹饪小贴士',
            'ingredients': [
                ('主料A', '300g', '主料'),
                ('辅料B', '100g', '辅料'),
                ('调料C', '适量', '调料'),
            ],
            'steps': [
                '步骤一：准备食材',
                '步骤二：烹饪',
                '步骤三：出锅装盘',
            ]
        }
    }
]


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='菜谱导入工具')
    parser.add_argument('--file', '-f', help='从 JSON 文件导入')
    parser.add_argument('--sample', action='store_true', help='导入示例数据')
    args = parser.parse_args()

    if args.file:
        fetch_from_local_file(args.file)
    elif args.sample:
        count = 0
        for item in SAMPLE_RECIPES:
            ok, msg = import_recipe(item['cuisine'], item['dish'])
            if ok: count += 1
            print(f'  {"+" if ok else "-"} {msg}')
        print(f'\n导入完成: {count} 道')
    else:
        print('用法:')
        print('  python tools/fetch_recipes.py --file recipes.json   # 从JSON导入')
        print('  python tools/fetch_recipes.py --sample              # 导入示例')
        print()
        print('JSON 格式参考 SAMPLE_RECIPES 变量')
