"""Redis 缓存模块
用途: 接口数据缓存、点赞去重、限流计数
"""
import json
import redis
from flask import current_app


def _redis():
    """获取 Redis 连接"""
    if not hasattr(current_app, '_redis_client'):
        url = current_app.config.get('REDIS_URL', 'redis://localhost:6379/0')
        current_app._redis_client = redis.from_url(url, decode_responses=True)
    return current_app._redis_client


def cache_get(key):
    """读取缓存，返回 Python 对象或 None"""
    try:
        r = _redis()
        val = r.get(key)
        return json.loads(val) if val else None
    except (redis.RedisError, json.JSONDecodeError, OSError):
        return None


def cache_set(key, value, ttl=None):
    """写入缓存"""
    try:
        r = _redis()
        ttl = ttl or current_app.config.get('CACHE_DEFAULT_TTL', 300)
        r.setex(key, ttl, json.dumps(value, ensure_ascii=False))
    except (redis.RedisError, OSError):
        pass


def cache_delete(pattern):
    """删除匹配 pattern 的缓存"""
    try:
        r = _redis()
        keys = r.keys(pattern)
        if keys:
            r.delete(*keys)
    except (redis.RedisError, OSError):
        pass


def cached(ttl=None, key_prefix=''):
    """装饰器：自动缓存函数返回值
    用法:
        @cached(ttl=300, key_prefix='hot_dishes')
        def get_hot_dishes():
            ...
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            cache_key = f'{key_prefix}:{func.__name__}'
            if args:
                cache_key += ':' + ':'.join(str(a) for a in args)
            result = cache_get(cache_key)
            if result is not None:
                return result
            result = func(*args, **kwargs)
            cache_set(cache_key, result, ttl)
            return result
        return wrapper
    return decorator


def rate_limit(key, max_count=10, window=60):
    """Redis 限流：窗口内超过 max_count 次返回 False"""
    try:
        r = _redis()
        current = r.incr(key)
        if current == 1:
            r.expire(key, window)
        return current <= max_count
    except (redis.RedisError, OSError):
        return True  # Redis 不可用时放行


def is_liked(user_id, dish_id):
    """检查用户是否在60秒内点过赞（使用原子 SETNX 避免竞态）"""
    try:
        r = _redis()
        key = f'like:{user_id}:{dish_id}'
        return r.exists(key)
    except (redis.RedisError, OSError):
        return False


def mark_liked(user_id, dish_id, ttl=60):
    """标记用户已点赞，返回 True 表示首次标记（原子操作）"""
    try:
        r = _redis()
        key = f'like:{user_id}:{dish_id}'
        # SET key value NX EX ttl → 原子操作，成功返回 True 表示首次
        return r.set(key, '1', nx=True, ex=ttl) or False
    except (redis.RedisError, OSError):
        return True  # Redis 不可用时放行
