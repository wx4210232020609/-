"""AI 接口：语义搜索、智能推荐、食材替换"""
from flask import jsonify, request
from api import api_bp
from services.ai_service import semantic_search, ai_chat, get_substitute


@api_bp.route('/ai/search', methods=['GET'])
def ai_semantic_search():
    """语义搜索：自然语言查找菜谱
    GET /api/v1/ai/search?q=酸辣开胃的下饭菜
    """
    q = request.args.get('q', '').strip()
    if not q or len(q) < 2:
        return jsonify({'code': 400, 'msg': '请输入至少2个字'}), 400

    results = semantic_search(q, top_k=8)
    return jsonify({'code': 200, 'data': {'query': q, 'results': results}})


@api_bp.route('/ai/chat', methods=['GET', 'POST'])
def ai_chat_endpoint():
    """AI 对话推荐（GET + POST 双支持，隧道兼容）"""
    if request.method == 'GET':
        message = request.args.get('q', '').strip()
        if not message:
            return jsonify({'code': 400, 'msg': '请输入消息'}), 400
        result = ai_chat(message)
    else:
        data = request.get_json() or {}
        message = data.get('message', '').strip()
        history = data.get('history', [])
        if not message:
            return jsonify({'code': 400, 'msg': '请输入消息'}), 400
        result = ai_chat(message, history)

    return jsonify({'code': 200, 'data': result})


@api_bp.route('/ai/substitute', methods=['POST'])
def ai_substitute():
    """食材替换建议
    POST /api/v1/ai/substitute
    Body: {"ingredient": "猪肉"}
    """
    data = request.get_json() or {}
    ingredient = data.get('ingredient', '').strip()

    if not ingredient:
        return jsonify({'code': 400, 'msg': '请输入食材名称'}), 400

    result = get_substitute(ingredient)
    return jsonify({'code': 200, 'data': result})
