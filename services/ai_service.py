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
    """混合语义搜索：TF-IDF + 全字段关键词 + 智能打分 + 热门兜底"""
    import jieba
    _build_recipe_index()
    from sqlalchemy import or_, and_

    # 分词（单字 + 多字词都保留，最大化匹配）
    all_words = list(jieba.lcut(query))
    words = [w for w in all_words if len(w) >= 1]  # 保留单字
    if not words:
        words = [query]

    # === TF-IDF 语义搜索 ===
    query_vec = _build_query_vector(query)
    tfidf_map = {}
    for i, dish_id in enumerate(_recipe_ids):
        sim = _cosine_similarity(query_vec, _recipe_matrix[i])
        if sim > 0.005:
            tfidf_map[dish_id] = sim

    # === 全字段关键词搜索（菜名/口味/描述/省份/菜系/食材） ===
    keyword_query = Dish.query.filter_by(status='上架')
    like_filters = []
    for w in words[:8]:  # 最多8个词
        like_filters.append(Dish.name.like(f'%{w}%'))
        like_filters.append(Dish.taste.like(f'%{w}%'))
        like_filters.append(Dish.description.like(f'%{w}%'))
        like_filters.append(Dish.province.like(f'%{w}%'))
    if like_filters:
        keyword_query = keyword_query.filter(or_(*like_filters))

    # 也按难度匹配（如果查询中包含难度词）
    diff_map = {'简单': '简单', '中等': '中等', '困难': '困难', '容易': '简单', '好做': '简单', '快手': '简单', '难': '困难'}
    diff_filter = None
    for w in words:
        if w in diff_map:
            diff_filter = diff_map[w]
            break

    if diff_filter:
        keyword_query = keyword_query.filter(Dish.difficulty == diff_filter)

    keyword_dishes = keyword_query.order_by(Dish.view_count.desc()).limit(top_k * 3).all()

    # === 智能打分合并 ===
    merged = {}

    # TF-IDF 结果（权重高）
    for dish_id, sim in tfidf_map.items():
        merged[dish_id] = sim + 0.15  # TF-IDF 语义匹配加权

    # 关键词结果（按匹配程度打分）
    for d in keyword_dishes:
        score = 0.02  # 基础匹配分
        text = (d.name + d.taste + d.description + d.province).lower()
        q_lower = query.lower()
        # 全词匹配加分
        if query in text:
            score += 0.20
        # 菜名匹配加分
        if query in d.name:
            score += 0.30
        # 分词匹配累计加分
        matched = sum(1 for w in words if w in text)
        score += matched * 0.04
        # 难度匹配加分
        if diff_filter and d.difficulty == diff_filter:
            score += 0.10
        # 口味直接匹配加分
        for w in words:
            if w in d.taste:
                score += 0.08
        merged[d.id] = max(merged.get(d.id, 0), score)

    # 如果关键词也没匹配到，尝试单字匹配（最激进的搜索）
    if len(merged) == 0:
        for ch in query:
            if len(ch.strip()) < 1:
                continue
            dishes = Dish.query.filter_by(status='上架').filter(
                or_(Dish.name.like(f'%{ch}%'), Dish.taste.like(f'%{ch}%'))
            ).order_by(Dish.view_count.desc()).limit(top_k).all()
            for d in dishes:
                merged[d.id] = max(merged.get(d.id, 0), 0.01)

    # === 热门兜底 ===
    if len(merged) < 3:
        hot = Dish.query.filter_by(status='上架').order_by(
            Dish.view_count.desc()
        ).limit(top_k).all()
        for d in hot:
            if d.id not in merged:
                merged[d.id] = 0.005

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
