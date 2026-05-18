"""AI 服务：语义搜索 + 智能推荐 + 食材替换
语义搜索基于 TF-IDF + Cosine Similarity（纯离线，无需下载模型）
AI 对话基于 Claude API（需配置 ANTHROPIC_API_KEY）
"""
import json
import numpy as np
from flask import current_app
from models.dish import Dish
from services.cache import cache_get, cache_set

# ========== TF-IDF 语义搜索（离线） ==========

_tfidf_vectorizer = None
_recipe_matrix = None  # TF-IDF matrix
_recipe_ids = None     # [dish_id, ...]


def _get_vectorizer():
    """懒加载 TF-IDF 向量化器"""
    global _tfidf_vectorizer
    if _tfidf_vectorizer is None:
        from sklearn.feature_extraction.text import TfidfVectorizer
        import jieba
        _tfidf_vectorizer = TfidfVectorizer(
            tokenizer=lambda x: jieba.lcut(x),
            max_features=2000,
            ngram_range=(1, 2),
        )
    return _tfidf_vectorizer


def _build_recipe_index(force=False):
    """构建菜谱 TF-IDF 索引"""
    global _recipe_matrix, _recipe_ids

    if _recipe_matrix is not None and not force:
        return

    # 从 Redis 缓存加载
    cached = cache_get('ai:recipe_matrix')
    if cached and not force:
        _recipe_ids = cached['ids']
        _recipe_matrix = np.array(cached['matrix'])
        return

    dishes = Dish.query.filter_by(status='上架').all()
    texts = []
    ids = []
    for d in dishes:
        parts = [d.name, d.taste, d.description,
                 d.cuisine.name if d.cuisine else '',
                 d.difficulty]
        # 加入食材名增强匹配
        ings = [i.name for i in d.ingredients]
        parts.extend(ings)
        texts.append(' '.join(p for p in parts if p))
        ids.append(d.id)

    vectorizer = _get_vectorizer()
    matrix = vectorizer.fit_transform(texts)

    _recipe_ids = ids
    _recipe_matrix = matrix.toarray()

    # 缓存到 Redis
    cache_set('ai:recipe_matrix', {
        'ids': ids,
        'matrix': _recipe_matrix.tolist(),
    }, ttl=3600)

    # 同时保存 vectorizer 词汇表（转换 numpy 类型）
    vocab = {str(k): int(v) for k, v in vectorizer.vocabulary_.items()}
    cache_set('ai:vocab', {
        'vocabulary': vocab,
        'idf': [float(x) for x in vectorizer.idf_],
    }, ttl=3600)


def _build_query_vector(query):
    """为查询文本构建 TF-IDF 向量（使用缓存的词汇表）"""
    vectorizer = _get_vectorizer()
    cached_vocab = cache_get('ai:vocab')
    if cached_vocab and hasattr(vectorizer, 'vocabulary_'):
        pass  # 词汇表已从 fit 中设置
    elif cached_vocab:
        vectorizer.vocabulary_ = cached_vocab['vocabulary']
        vectorizer.idf_ = np.array(cached_vocab['idf'])
    vec = vectorizer.transform([query])
    return vec.toarray()[0]


def _cosine_similarity(a, b):
    """计算两个向量的余弦相似度"""
    dot = np.dot(a, b)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0
    return dot / (norm_a * norm_b)


# ========== 1. 语义搜索 ==========

def semantic_search(query, top_k=8):
    """语义搜索：TF-IDF + 多字段模糊搜索 + 概念映射，确保任意输入都有结果"""
    import jieba

    _build_recipe_index()
    from sqlalchemy import or_

    # 分词
    words = [w for w in jieba.lcut(query) if len(w) > 1]
    if not words:
        words = [query]

    # === 第一步：TF-IDF 语义搜索 ===
    query_vec = _build_query_vector(query)
    tfidf_results = {}
    for i, dish_id in enumerate(_recipe_ids):
        sim = _cosine_similarity(query_vec, _recipe_matrix[i])
        if sim > 0.01:
            tfidf_results[dish_id] = sim

    # === 第二步：关键词 LIKE 搜索（补充 TF-IDF 遗漏的） ===
    concept_map = {
        '新手': ('difficulty', '简单'), '好做': ('difficulty', '简单'), '快手': ('difficulty', '简单'),
        '简单': ('difficulty', '简单'), '困难': ('difficulty', '困难'), '中等': ('difficulty', '中等'),
        '下饭': ('taste_like', '下饭'), '下饭菜': ('taste_like', '下饭'),
        '清淡': ('taste_like', '清淡'), '减肥': ('taste_like', '清淡'),
        '辣': ('taste_like', '辣'), '酸': ('taste_like', '酸'), '甜': ('taste_like', '甜'),
        '麻': ('taste_like', '麻'), '咸': ('taste_like', '咸'), '香': ('taste_like', '香'),
        '鲜': ('taste_like', '鲜'), '酥': ('taste_like', '酥'), '嫩': ('taste_like', '嫩'),
        '脆': ('taste_like', '脆'), '糯': ('taste_like', '糯'),
        '宴客': ('time_min', 40), '请客': ('time_min', 40), '大菜': ('time_min', 40),
        '硬菜': ('time_min', 50),
        '早餐': ('time_max', 30), '夜宵': ('time_max', 20), '快手菜': ('time_max', 20),
    }

    keyword_query = Dish.query.filter_by(status='上架')
    concept_applied = False

    for w in words:
        if w in concept_map:
            field, val = concept_map[w]
            if field == 'difficulty':
                keyword_query = keyword_query.filter(Dish.difficulty == val)
            elif field == 'taste_like':
                keyword_query = keyword_query.filter(Dish.taste.like(f'%{val}%'))
            elif field == 'time_min':
                keyword_query = keyword_query.filter(Dish.cooking_time >= val)
            elif field == 'time_max':
                keyword_query = keyword_query.filter(Dish.cooking_time <= val)
            concept_applied = True

    # 关键词 LIKE（菜名、口味、描述、省份、菜系名、食材名）
    like_filters = []
    for w in words[:5]:
        like_filters.append(Dish.name.like(f'%{w}%'))
        like_filters.append(Dish.taste.like(f'%{w}%'))
        like_filters.append(Dish.description.like(f'%{w}%'))
        like_filters.append(Dish.province.like(f'%{w}%'))
    if like_filters:
        keyword_query = keyword_query.filter(or_(*like_filters))

    keyword_dishes = keyword_query.order_by(Dish.view_count.desc()).limit(top_k * 2).all()

    # === 第三步：合并结果（TF-IDF 优先，关键词补充） ===
    merged = {}
    for dish_id, score in tfidf_results.items():
        merged[dish_id] = max(merged.get(dish_id, 0), score + 0.1)  # TF-IDF 加分

    for d in keyword_dishes:
        score = 0.03  # 关键词基础分
        if concept_applied:
            score = 0.06  # 概念匹配加权
        merged[d.id] = max(merged.get(d.id, 0), score)

    # === 第四步：兜底——如果结果不足，补充热门菜品 ===
    if len(merged) < 3:
        hot = Dish.query.filter_by(status='上架').order_by(Dish.view_count.desc()).limit(top_k).all()
        for d in hot:
            if d.id not in merged:
                merged[d.id] = 0.01

    # 排序取 top_k
    sorted_ids = sorted(merged.items(), key=lambda x: x[1], reverse=True)[:top_k]

    results = []
    for dish_id, score in sorted_ids:
        dish = Dish.query.get(dish_id)
        if dish and dish.status == '上架':
            results.append({
                'id': dish.id, 'name': dish.name,
                'cuisine_name': dish.cuisine.name if dish.cuisine else '',
                'taste': dish.taste, 'cooking_time': dish.cooking_time,
                'difficulty': dish.difficulty, 'cover_image': dish.cover_image,
                'description': dish.description, 'score': round(score, 3),
            })
    return results


# ========== 2. AI 菜谱推荐对话 ==========

SYSTEM_PROMPT = """你是大西瓜美食记的AI美食助手，具有以下能力：

1. **推荐菜谱**：用户描述口味、食材、场景，你从菜谱库中推荐最匹配的菜品
2. **食材替换**：用户问"没有A可以用什么替代"，你给出专业建议
3. **烹饪答疑**：回答烹饪技巧问题

规则：
- 回复简洁（150字以内），用中文，活泼有趣
- 当用户想做菜时，调用 search_recipes 函数查找菜谱
- 当用户问食材替换时，调用 substitute_ingredient 函数
- 推荐时带上菜名、口味特点和烹饪时间"""


def ai_chat(user_message, conversation_history=None):
    """AI 对话：Claude API 驱动的智能美食助手"""
    api_key = current_app.config.get('ANTHROPIC_API_KEY', '')
    if not api_key:
        # 无 API key 时用语义搜索兜底
        dishes = semantic_search(user_message, top_k=5)
        if dishes:
            names = [d['name'] for d in dishes]
            return {'reply': f'为你找到这些相关菜谱：{"、".join(names)}', 'dishes': dishes}
        return {'reply': 'AI功能需要配置 ANTHROPIC_API_KEY 环境变量\n你可以用顶部搜索框的"AI语义搜索"模式查找菜谱', 'dishes': []}

    try:
        from anthropic import Anthropic
        client = Anthropic(api_key=api_key)

        messages = []
        if conversation_history:
            for h in conversation_history[-6:]:
                messages.append({'role': h['role'], 'content': h['content']})
        messages.append({'role': 'user', 'content': user_message})

        tools = [
            {
                'name': 'search_recipes',
                'description': '从菜谱库搜索匹配的菜品',
                'input_schema': {
                    'type': 'object',
                    'properties': {
                        'query': {'type': 'string', 'description': '搜索词如"酸辣"、"下饭"'}
                    },
                    'required': ['query']
                }
            },
            {
                'name': 'substitute_ingredient',
                'description': '查找食材替代方案',
                'input_schema': {
                    'type': 'object',
                    'properties': {
                        'ingredient': {'type': 'string', 'description': '要替代的食材'},
                        'reason': {'type': 'string', 'description': '替代原因'}
                    },
                    'required': ['ingredient']
                }
            }
        ]

        response = client.messages.create(
            model='claude-sonnet-4-6',
            max_tokens=500,
            system=SYSTEM_PROMPT,
            messages=messages,
            tools=tools,
        )

        reply = ''
        dishes = []

        for block in response.content:
            if block.type == 'text':
                reply += block.text
            elif block.type == 'tool_use':
                if block.name == 'search_recipes':
                    q = block.input.get('query', user_message)
                    dishes = semantic_search(q, top_k=5)
                    names = [d['name'] for d in dishes]
                    reply += f'找到{len(dishes)}道：' + '、'.join(names) if names else '没找到匹配的'
                elif block.name == 'substitute_ingredient':
                    ing = block.input.get('ingredient', '')
                    subs = _get_substitutes(ing)
                    reply += subs if subs else f'关于{ing}的替换建议：可尝试口感相近的食材'

        return {'reply': reply.strip(), 'dishes': dishes[:5]}

    except Exception as e:
        # Claude API 失败时降级为语义搜索
        dishes = semantic_search(user_message, top_k=3)
        return {'reply': f'(AI助手暂不可用，为你语义搜索到以下菜谱)', 'dishes': dishes}


# ========== 3. 食材替换 ==========

SUBSTITUTES = {
    '猪肉': '鸡肉（更清淡）或牛肉（更有嚼劲），红烧类可用鸭肉替代',
    '牛肉': '羊肉（更浓郁）或猪里脊（更嫩），炖煮类可用牛腩筋膜部分',
    '鸡肉': '火鸡肉或瘦猪肉，口感相似但需调整烹饪时间',
    '鸡蛋': '豆腐（炒菜）或香蕉泥（烘焙），每颗蛋用1/4杯豆腐替代',
    '牛奶': '豆浆（1:1）、椰奶（更香浓）或燕麦奶',
    '面粉': '玉米淀粉（勾芡）或米粉（烘焙），比例需调整',
    '生抽': '老抽+少许糖（颜色更深）或鱼露（更咸鲜）',
    '料酒': '白葡萄酒或米酒，去腥效果类似',
    '辣椒': '花椒+白胡椒（麻味替代）或甜椒粉（不辣但增色）',
    '花椒': '麻椒或黑胡椒，麻味略有不同',
    '豆腐': '面筋或魔芋，口感相近且低卡',
    '虾仁': '蟹肉棒或鱼肉丁，鲜味相近',
    '火腿': '培根（更咸需减盐）或腊肉（更香浓）',
    '醋': '柠檬汁（更清新）或白葡萄酒醋',
    '白糖': '冰糖（更清甜）或蜂蜜（更具风味）',
    '蚝油': '酱油+少许糖+香菇粉，鲜味相近',
}


def _get_substitutes(ingredient):
    for key, val in SUBSTITUTES.items():
        if key in ingredient or ingredient in key:
            return val
    return f'没有找到"{ingredient}"的直接替换方案，可根据菜品风味选择口感相近的食材'


def get_substitute(ingredient):
    return {'ingredient': ingredient, 'substitute': _get_substitutes(ingredient)}


def init_recipe_index():
    """应用启动时预热向量索引"""
    try:
        _build_recipe_index(force=True)
        return True
    except Exception as e:
        print(f'[AI] 索引初始化失败: {e}')
        return False
