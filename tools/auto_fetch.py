"""
定时菜谱采集服务
随服务器启动后台运行，每隔一段时间自动拉取新菜谱

使用:
    python tools/auto_fetch.py          # 单次运行
    python tools/auto_fetch.py --loop   # 持续运行，每小时检查一次
"""
import sys, os, time, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
from tools.fetch_recipes import import_recipe

# ====== 数据源配置 ======
# 可添加多个公开 API 或数据源
SOURCES = [
    # TheMealDB 公开 API（免费，不限量，但以国际菜为主）
    # {
    #     'name': 'TheMealDB',
    #     'url': 'https://www.themealdb.com/api/json/v1/1/random.php',
    #     'parser': 'themealdb',
    # },
]

CUISINE_MAP = {
    'Chinese': '川菜', 'Japanese': '粤菜', 'Italian': '北京菜',
    'French': '上海菜', 'Indian': '湘菜', 'Thai': '云南菜',
    'Korean': '东北菜', 'American': '北京菜', 'British': '上海菜',
}


def parse_themealdb(data, target_cuisine='川菜'):
    """解析 TheMealDB API 返回的菜谱数据"""
    meal = data.get('meals', [{}])[0]
    if not meal:
        return None

    ingredients = []
    for i in range(1, 21):
        name = meal.get(f'strIngredient{i}', '').strip()
        amount = meal.get(f'strMeasure{i}', '').strip()
        if name and amount:
            ingredients.append([name, amount, '主料' if i <= 3 else ('辅料' if i <= 8 else '调料')])

    # 翻译为中文菜系
    area = meal.get('strArea', '')
    cuisine_name = CUISINE_MAP.get(area, target_cuisine)

    # 提取步骤
    instructions = meal.get('strInstructions', '')
    steps = [s.strip() for s in instructions.split('\r\n') if s.strip()]
    if not steps:
        steps = [s.strip() for s in instructions.split('. ') if s.strip()]

    return {
        'cuisine': cuisine_name,
        'dish': {
            'name': meal.get('strMeal', ''),
            'cooking_time': 30,
            'difficulty': '中等',
            'taste': '',
            'description': f"源自{area}的经典菜品",
            'tips': '',
            'cover_image': meal.get('strMealThumb', ''),
            'ingredients': [[i[0], i[1], i[2]] for i in ingredients if i[0]],
            'steps': steps,
        }
    }


def fetch_from_sources():
    """从所有配置的数据源拉取菜谱"""
    total = 0
    for source in SOURCES:
        try:
            print(f'  拉取: {source["name"]}...')
            resp = requests.get(source['url'], timeout=15)
            data = resp.json()

            if source['parser'] == 'themealdb':
                parsed = parse_themealdb(data)
                if parsed:
                    ok, msg = import_recipe(parsed['cuisine'], parsed['dish'])
                    if ok: total += 1
                    print(f'    {"+" if ok else "-"} {msg}')
            else:
                # 通用 JSON 数组解析
                if isinstance(data, list):
                    for item in data:
                        ok, msg = import_recipe(item.get('cuisine', '川菜'), item.get('dish', item))
                        if ok: total += 1
        except Exception as e:
            print(f'    [!] 数据源错误: {e}')
    return total


def run_loop(interval=3600):
    """持续运行，每 interval 秒拉取一次"""
    print(f'定时采集服务已启动（间隔 {interval//60} 分钟）')
    while True:
        print(f'\n[{time.strftime("%Y-%m-%d %H:%M:%S")}] 开始检查新菜谱...')
        count = fetch_from_sources()
        print(f'  本次新增 {count} 道菜谱')
        time.sleep(interval)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--loop', action='store_true', help='持续循环运行')
    parser.add_argument('--interval', type=int, default=3600, help='循环间隔（秒）默认1小时')
    args = parser.parse_args()

    if args.loop:
        run_loop(args.interval)
    else:
        print('单次拉取...')
        count = fetch_from_sources()
        print(f'完成，新增 {count} 道菜谱')
