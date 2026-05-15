"""种子数据脚本"""
from app import create_app
from models import db
from models.cuisine import Cuisine
from models.dish import Dish
from models.ingredient import Ingredient
from models.step import Step
from models.admin_user import AdminUser

app = create_app()

CUISINES = [
    {'name': '川菜', 'province': '四川', 'description': '以麻辣著称，讲究色香味形', 'sort_order': 1},
    {'name': '粤菜', 'province': '广东', 'description': '清淡鲜美，注重原味', 'sort_order': 2},
    {'name': '湘菜', 'province': '湖南', 'description': '香辣鲜美，油重色浓', 'sort_order': 3},
    {'name': '鲁菜', 'province': '山东', 'description': '咸鲜为主，讲究火候', 'sort_order': 4},
    {'name': '苏菜', 'province': '江苏', 'description': '清淡雅致，刀工精细', 'sort_order': 5},
    {'name': '浙菜', 'province': '浙江', 'description': '清鲜爽脆，原汁原味', 'sort_order': 6},
    {'name': '闽菜', 'province': '福建', 'description': '鲜香清淡，善用高汤', 'sort_order': 7},
    {'name': '徽菜', 'province': '安徽', 'description': '重油重色，讲究火功', 'sort_order': 8},
    {'name': '东北菜', 'province': '东北', 'description': '分量足口味重，一菜多味', 'sort_order': 9},
    {'name': '云南菜', 'province': '云南', 'description': '酸辣鲜香，食材丰富多样', 'sort_order': 10},
    {'name': '贵州菜', 'province': '贵州', 'description': '酸辣醇厚，善用辣椒', 'sort_order': 11},
    {'name': '新疆菜', 'province': '新疆', 'description': '浓郁香料，大块吃肉', 'sort_order': 12},
    {'name': '湖北菜', 'province': '湖北', 'description': '咸鲜微辣，擅长蒸煨', 'sort_order': 13},
    {'name': '北京菜', 'province': '北京', 'description': '宫廷风味，讲究精致', 'sort_order': 14},
    {'name': '上海菜', 'province': '上海', 'description': '浓油赤酱，咸淡适口', 'sort_order': 15},
]

SAMPLE_DISHES = [
    {
        'cuisine_name': '川菜',
        'dishes': [
            {
                'name': '麻婆豆腐', 'cooking_time': 30, 'difficulty': '中等', 'taste': '麻辣',
                'description': '四川传统名菜，麻辣鲜香，豆腐嫩滑，肉末酥香',
                'tips': '豆腐焯水时加盐可去豆腥味；炒豆瓣酱要用小火炒出红油',
                'ingredients': [
                    ('豆腐', '500g', '主料'), ('猪肉末', '100g', '主料'),
                    ('豆瓣酱', '2勺', '调料'), ('花椒粉', '适量', '调料'),
                    ('蒜末', '10g', '辅料'), ('葱花', '少许', '辅料'),
                    ('生抽', '1勺', '调料'), ('淀粉', '适量', '辅料'),
                ],
                'steps': [
                    '豆腐切成2cm方块，放入加盐的开水中焯2分钟，捞出沥干',
                    '锅中倒油，放入肉末炒至变色，加入豆瓣酱小火炒出红油',
                    '加入蒜末炒香，倒入适量清水烧开',
                    '轻轻放入豆腐块，加生抽，中火煮5分钟入味',
                    '淀粉加水调匀，淋入锅中勾薄芡，撒花椒粉和葱花出锅',
                ]
            },
            {
                'name': '宫保鸡丁', 'cooking_time': 25, 'difficulty': '中等', 'taste': '糊辣荔枝味',
                'description': '驰名中外的川菜名品，鸡肉嫩滑，花生酥脆，酸甜微辣',
                'tips': '鸡肉要提前腌制；花生米要最后放保持酥脆；芡汁要提前调好',
                'ingredients': [
                    ('鸡胸肉', '300g', '主料'), ('花生米', '50g', '辅料'),
                    ('干辣椒', '10个', '调料'), ('花椒', '1小勺', '调料'),
                    ('大葱', '2根', '辅料'), ('姜', '3片', '辅料'),
                    ('蒜', '3瓣', '辅料'), ('醋', '2勺', '调料'),
                    ('生抽', '1勺', '调料'), ('白糖', '1勺', '调料'),
                    ('淀粉', '适量', '辅料'), ('盐', '适量', '调料'),
                ],
                'steps': [
                    '鸡胸肉切丁，加盐、淀粉、料酒腌制15分钟',
                    '花生米小火炒至金黄酥脆，晾凉备用',
                    '调制碗汁：醋、生抽、白糖、淀粉、少许水混合均匀',
                    '锅中放油，小火炸香花椒和干辣椒至棕红色',
                    '加入鸡丁大火翻炒至变色，放入葱姜蒜爆香',
                    '倒入碗汁快速翻炒均匀，最后拌入花生米出锅',
                ]
            },
        ]
    },
    {
        'cuisine_name': '粤菜',
        'dishes': [
            {
                'name': '白切鸡', 'cooking_time': 45, 'difficulty': '中等', 'taste': '清淡鲜美',
                'description': '广东传统名菜，皮滑肉嫩，原汁原味，蘸姜葱酱食用',
                'tips': '鸡要选择三黄鸡；浸鸡水温保持微沸；浸好后过冰水皮更爽滑',
                'ingredients': [
                    ('三黄鸡', '1只(约1500g)', '主料'), ('姜', '1大块', '辅料'),
                    ('葱', '3根', '辅料'), ('花生油', '3勺', '调料'),
                    ('盐', '适量', '调料'), ('沙姜粉', '少许', '调料'),
                ],
                'steps': [
                    '鸡处理干净，锅中烧水，水量要能没过整只鸡',
                    '水开后放入姜片和葱结，提起鸡放入开水中浸泡10秒取出，重复3次',
                    '将鸡完全浸入水中，水保持微沸状态（约90°C），浸煮20分钟',
                    '关火后再焖10分钟，用筷子扎鸡腿最厚处，无血水流出即熟',
                    '取出鸡放入冰水中浸泡5分钟，捞出沥干斩件装盘',
                    '姜葱切末，加盐和热花生油搅匀做成蘸料',
                ]
            },
            {
                'name': '蜜汁叉烧', 'cooking_time': 60, 'difficulty': '中等', 'taste': '甜香',
                'description': '经典广式烧腊，色泽红亮，肉质软嫩多汁，甜而不腻',
                'tips': '梅头肉最佳，肥瘦相间；腌制时间不少于4小时；烤制时勤刷蜜汁',
                'ingredients': [
                    ('猪梅头肉', '500g', '主料'), ('叉烧酱', '3勺', '调料'),
                    ('蜂蜜', '2勺', '调料'), ('生抽', '1勺', '调料'),
                    ('老抽', '半勺', '调料'), ('蒜末', '5瓣', '辅料'),
                    ('料酒', '1勺', '调料'),
                ],
                'steps': [
                    '猪肉切成长条，用叉子在肉上扎孔便于入味',
                    '将叉烧酱、生抽、老抽、蒜末、料酒混合成腌料',
                    '肉放入腌料中按摩均匀，冰箱冷藏腌制4小时以上',
                    '烤箱预热200°C，肉放在烤架上，下层放烤盘接油汁',
                    '烤20分钟后取出刷一层蜂蜜+腌料汁，翻面再烤15分钟',
                    '再刷一次蜜汁，继续烤10分钟至表面焦香，取出切片',
                ]
            },
        ]
    },
    {
        'cuisine_name': '湘菜',
        'dishes': [
            {
                'name': '剁椒鱼头', 'cooking_time': 40, 'difficulty': '中等', 'taste': '鲜辣',
                'description': '湖南招牌菜，鱼头鲜嫩，剁椒香辣，汤汁浓郁',
                'tips': '选用胖头鱼头；剁椒要铺均匀；蒸制时间不宜过长',
                'ingredients': [
                    ('胖头鱼头', '1个(约1000g)', '主料'), ('剁辣椒', '100g', '调料'),
                    ('姜', '1大块', '辅料'), ('葱', '3根', '辅料'),
                    ('蒜', '5瓣', '辅料'), ('料酒', '2勺', '调料'),
                    ('蒸鱼豉油', '2勺', '调料'), ('盐', '适量', '调料'),
                ],
                'steps': [
                    '鱼头去腮洗净，从头顶劈开但不要劈断，抹上盐和料酒腌制15分钟',
                    '姜切片，葱切段，蒜切末，铺在盘底，鱼头放在上面',
                    '剁辣椒均匀铺在鱼头上，淋上蒸鱼豉油',
                    '蒸锅水开后放入鱼头，大火蒸12-15分钟',
                    '出锅后撒上葱花，锅中烧热油淋在鱼头上激出香味',
                ]
            },
        ]
    },
    {
        'cuisine_name': '鲁菜',
        'dishes': [
            {
                'name': '糖醋鲤鱼', 'cooking_time': 35, 'difficulty': '困难', 'taste': '酸甜',
                'description': '山东名菜，外酥里嫩，造型优美，酸甜可口',
                'tips': '鲤鱼改刀要深至骨；炸制时分两次，第一次定型第二次复炸酥脆',
                'ingredients': [
                    ('鲤鱼', '1条(约750g)', '主料'), ('番茄酱', '3勺', '调料'),
                    ('白糖', '3勺', '调料'), ('白醋', '2勺', '调料'),
                    ('淀粉', '适量', '辅料'), ('葱姜蒜', '各适量', '辅料'),
                    ('料酒', '1勺', '调料'), ('盐', '适量', '调料'),
                ],
                'steps': [
                    '鱼宰杀干净，在鱼身两面打牡丹花刀（每面5-6刀深至骨）',
                    '用盐和料酒腌鱼10分钟，均匀裹上干淀粉',
                    '锅中油温七成热，提着鱼尾将鱼身放入油中炸定型',
                    '捞出后待油温升至八成热，复炸至金黄酥脆装盘',
                    '另起锅放油，炒香葱姜蒜末，加番茄酱、白糖、白醋和少许水',
                    '煮至汤汁浓稠，浇在鱼身上即可',
                ]
            },
        ]
    },
    {
        'cuisine_name': '东北菜',
        'dishes': [
            {
                'name': '锅包肉', 'cooking_time': 30, 'difficulty': '中等', 'taste': '酸甜酥脆',
                'description': '东北经典名菜，外酥里嫩，酸甜适口，老少皆宜',
                'tips': '肉片要切得薄而均匀；面糊浓度适中；一定要复炸才酥脆',
                'ingredients': [
                    ('猪里脊肉', '300g', '主料'), ('土豆淀粉', '100g', '辅料'),
                    ('白糖', '3勺', '调料'), ('白醋', '2勺', '调料'),
                    ('胡萝卜', '半根', '辅料'), ('葱姜', '各适量', '辅料'),
                    ('料酒', '1勺', '调料'), ('盐', '适量', '调料'),
                ],
                'steps': [
                    '里脊肉切3mm薄片，加料酒和盐腌制10分钟',
                    '土豆淀粉加水泡透后倒掉上层清水，调成浓稠的淀粉糊',
                    '肉片裹匀淀粉糊，油温六成热一片片下锅炸至浮起捞出',
                    '油温升至八成热，复炸至金黄酥脆捞出',
                    '锅中少许油，加白糖、白醋、少许盐煮成酸甜汁',
                    '放入炸好的肉片、胡萝卜丝、葱姜丝快速翻炒均匀出锅',
                ]
            },
        ]
    },
    {
        'cuisine_name': '北京菜',
        'dishes': [
            {
                'name': '京酱肉丝', 'cooking_time': 20, 'difficulty': '简单', 'taste': '咸甜酱香',
                'description': '北京传统名菜，肉丝嫩滑，酱香浓郁，用豆腐皮卷着吃',
                'tips': '甜面酱要用小火慢炒出香；肉丝要顺纹切保证嫩滑',
                'ingredients': [
                    ('猪里脊肉', '300g', '主料'), ('甜面酱', '3勺', '调料'),
                    ('豆腐皮', '2张', '辅料'), ('大葱', '1根', '辅料'),
                    ('黄瓜', '1根', '辅料'), ('料酒', '1勺', '调料'),
                    ('淀粉', '1勺', '辅料'), ('白糖', '1勺', '调料'),
                ],
                'steps': [
                    '里脊肉切丝，加料酒、淀粉抓匀腌制10分钟',
                    '大葱取葱白切丝，黄瓜切丝，豆腐皮切成方块',
                    '锅中放油，肉丝滑炒至变色盛出',
                    '锅中留底油，小火炒香甜面酱，加白糖调味',
                    '放入肉丝翻炒均匀，使每条肉丝都裹上酱汁',
                    '豆腐皮铺开，放葱丝、黄瓜丝和肉丝，卷起来吃',
                ]
            },
        ]
    },
]


def seed():
    with app.app_context():
        db.create_all()

        if not AdminUser.query.filter_by(username='admin').first():
            admin = AdminUser(username='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            print('管理员账号创建: admin / admin123')

        for c in CUISINES:
            if not Cuisine.query.filter_by(name=c['name']).first():
                db.session.add(Cuisine(**c))
        db.session.commit()
        print(f'已创建 {len(CUISINES)} 个菜系')

        dish_count = 0
        for group in SAMPLE_DISHES:
            cuisine = Cuisine.query.filter_by(name=group['cuisine_name']).first()
            if not cuisine:
                continue
            for d in group['dishes']:
                existing = Dish.query.filter_by(name=d['name'], cuisine_id=cuisine.id).first()
                if existing:
                    continue
                dish = Dish(
                    name=d['name'], cuisine_id=cuisine.id, province=cuisine.province,
                    cooking_time=d['cooking_time'], difficulty=d['difficulty'],
                    taste=d['taste'], description=d['description'], tips=d['tips'],
                )
                db.session.add(dish)
                db.session.flush()

                for i, (name, amount, itype) in enumerate(d['ingredients']):
                    db.session.add(Ingredient(
                        dish_id=dish.id, name=name, amount=amount, type=itype, sort_order=i
                    ))

                for i, content in enumerate(d['steps']):
                    db.session.add(Step(dish_id=dish.id, step_number=i + 1, content=content))

                dish_count += 1

        db.session.commit()
        print(f'已创建 {dish_count} 道菜谱')
        print('种子数据导入完成!')


if __name__ == '__main__':
    seed()
