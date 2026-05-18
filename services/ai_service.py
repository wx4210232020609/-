"""AI 服务：Kimi AI 语义搜索 + 智能推荐 + 食材替换

搜索策略（优先级从高到低）:
1. Kimi API 语义理解 → 结构化查询（需 KIMI_API_KEY）
2. TF-IDF 语义匹配 + 全字段关键词
3. 热门兜底

Kimi API: https://platform.moonshot.cn 免费注册领额度
"""
import json
import numpy as np
from flask import current_app
from models.dish import Dish
from models.cuisine import Cuisine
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

def _ai_parse_query(query):
    """使用 Kimi API 将自然语言查询转为结构化搜索参数"""
    api_key = current_app.config.get('KIMI_API_KEY', '')
    if not api_key:
        return None

    try:
        from openai import OpenAI
        client = OpenAI(
            api_key=api_key,
            base_url='https://api.moonshot.cn/v1',
        )

        cuisines = [c.name for c in Cuisine.query.order_by(Cuisine.sort_order).all()]
        taste_samples = ['麻辣', '鲜香', '清淡', '酸甜', '咸鲜', '香辣', '酥脆', '软糯', '原味', '酱香']

        prompt = f"""分析用户的菜谱搜索需求，返回JSON格式的搜索参数。

用户输入: "{query}"

可用的菜系: {', '.join(cuisines[:20])}
常见口味: {', '.join(taste_samples)}

返回严格JSON（不要markdown包裹）:
{{"keywords":["词1","词2"],"difficulty":null,"taste_keywords":["口味"],"cuisine_name":null,"max_time":null,"min_time":null,"explanation":"解释"}}

规则:
- keywords: 核心搜索词（菜名/食材/烹饪方式）
- difficulty: "简单"/"中等"/"困难" 或 null
- taste_keywords: 味型
- cuisine_name: 菜系名（必须在可用列表中，否则null）
- max_time/min_time: 烹饪时间限制（分钟）
- 只返回JSON"""

        response = client.chat.completions.create(
            model='moonshot-v1-8k',
            messages=[{'role': 'user', 'content': prompt}],
            max_tokens=300,
            temperature=0.1,
        )

        text = response.choices[0].message.content.strip()
        if text.startswith('```'):
            text = text.split('\n', 1)[1].rsplit('```', 1)[0]
        return json.loads(text)

    except Exception as e:
        print(f'[Kimi] 查询解析失败: {e}')
        return None


def semantic_search(query, top_k=8):
    """AI 语义搜索：Claude API 优先 → TF-IDF + 关键词 + 兜底"""
    import jieba
    from sqlalchemy import or_

    # === 第一优先：Kimi AI 语义理解 ===
    ai_params = _ai_parse_query(query)
    if ai_params:
        claude_query = Dish.query.filter_by(status='上架')

        # 按 Claude 提取的参数精确查询
        if ai_params.get('cuisine_name'):
            claude_query = claude_query.filter(
                Dish.cuisine.has(name=ai_params['cuisine_name'])
            )
        if ai_params.get('difficulty'):
            claude_query = claude_query.filter(Dish.difficulty == ai_params['difficulty'])
        if ai_params.get('max_time'):
            claude_query = claude_query.filter(Dish.cooking_time <= ai_params['max_time'])
        if ai_params.get('min_time'):
            claude_query = claude_query.filter(Dish.cooking_time >= ai_params['min_time'])

        # 关键词搜索
        kws = ai_params.get('keywords', []) + ai_params.get('taste_keywords', [])
        if kws:
            kw_filters = []
            for kw in kws[:6]:
                kw_filters.append(Dish.name.like(f'%{kw}%'))
                kw_filters.append(Dish.taste.like(f'%{kw}%'))
                kw_filters.append(Dish.description.like(f'%{kw}%'))
            claude_query = claude_query.filter(or_(*kw_filters))

        claude_dishes = claude_query.order_by(Dish.view_count.desc()).limit(top_k).all()

        if claude_dishes:
            results = []
            for d in claude_dishes:
                results.append({
                    'id': d.id, 'name': d.name,
                    'cuisine_name': d.cuisine.name if d.cuisine else '',
                    'taste': d.taste, 'cooking_time': d.cooking_time,
                    'difficulty': d.difficulty, 'cover_image': d.cover_image,
                    'description': d.description, 'score': 0.7,
                    'ai_reason': ai_params.get('explanation', ''),
                })
            return results

    # === 第二优先：TF-IDF + 关键词混合搜索 ===
    _build_recipe_index()
    all_words = list(jieba.lcut(query))
    words = [w for w in all_words if len(w) >= 1]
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

SYSTEM_PROMPT = """你是大西瓜美食记的AI美食助手，叫"大西瓜"。你具有以下能力：

1. **推荐菜谱**：根据用户描述的口味、食材、场景，推荐最匹配的菜品
2. **食材替换**：用户问"没有A可以用什么替代"，你给出专业建议
3. **烹饪答疑**：回答烹饪技巧和厨房问题

规则：
- 回复简洁（150字以内），用中文，活泼有趣
- 推荐时带上菜名、口味特点和烹饪时间
- 如果用户描述了想吃的口味/食材，直接在回复中推荐菜谱
- 可以反问用户来缩小范围（如"你喜欢清淡的还是重口味的？"）"""


def ai_chat(user_message, conversation_history=None):
    """AI 对话：Kimi API 驱动的智能美食助手"""
    api_key = current_app.config.get('KIMI_API_KEY', '')
    if not api_key:
        dishes = semantic_search(user_message, top_k=5)
        if dishes:
            names = [d['name'] for d in dishes]
            return {'reply': f'为你找到这些相关菜谱：{"、".join(names)}', 'dishes': dishes}
        return {'reply': 'AI功能需要配置 KIMI_API_KEY\n免费注册: https://platform.moonshot.cn\n然后在 .env 中设置 KIMI_API_KEY=sk-xxx', 'dishes': []}

    try:
        from openai import OpenAI
        client = OpenAI(
            api_key=api_key,
            base_url='https://api.moonshot.cn/v1',
        )

        # 获取热门菜谱列表作为上下文
        hot = Dish.query.filter_by(status='上架').order_by(Dish.view_count.desc()).limit(20).all()
        dish_context = '\n'.join([
            f'- {d.name}（{d.cuisine.name if d.cuisine else ""}·{d.taste}·{d.cooking_time}分钟·{d.difficulty}）'
            for d in hot
        ])

        messages = [
            {'role': 'system', 'content': SYSTEM_PROMPT + f'\n\n当前可推荐的部分菜谱:\n{dish_context}'},
        ]
        if conversation_history:
            for h in conversation_history[-6:]:
                messages.append({'role': h['role'], 'content': h['content']})
        messages.append({'role': 'user', 'content': user_message})

        response = client.chat.completions.create(
            model='moonshot-v1-8k',
            messages=messages,
            max_tokens=400,
            temperature=0.7,
        )

        reply = response.choices[0].message.content.strip()

        # 同时在背景做语义搜索，提供菜谱卡片
        dishes = semantic_search(user_message, top_k=5)

        return {'reply': reply, 'dishes': dishes[:5]}

    except Exception as e:
        dishes = semantic_search(user_message, top_k=3)
        return {'reply': f'（AI助手暂时离线，为你搜索到以下菜谱）', 'dishes': dishes}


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
