"""内存中维护用户端在线状态（后端重启后自动清空）。"""
import time
from typing import Dict, Set

# 超过该秒数无请求则视为离线
TTL_SECONDS = 120

_sessions: Dict[int, float] = {}


def go_online(user_id: int):
    uid = int(user_id)
    if uid > 0:
        _sessions[uid] = time.time()


def go_offline(user_id: int):
    _sessions.pop(int(user_id), None)


def touch(user_id: int):
    """任意带 token 的有效请求均视为在线，并刷新心跳时间。"""
    go_online(user_id)


def _prune():
    now = time.time()
    expired = [uid for uid, ts in _sessions.items() if now - ts > TTL_SECONDS]
    for uid in expired:
        del _sessions[uid]


def is_online(user_id: int) -> bool:
    _prune()
    return int(user_id) in _sessions


def get_online_user_ids() -> Set[int]:
    _prune()
    return set(_sessions.keys())


def resolve_online_ids(active_user_ids: Set[int] = None) -> Set[int]:
    """心跳在线 ∪ 充电会话活跃，统一为 int 类型；活跃会话用户同步刷新心跳。"""
    _prune()
    merged = {int(uid) for uid in _sessions.keys()}
    if active_user_ids:
        for uid in active_user_ids:
            uid = int(uid)
            if uid > 0:
                _sessions[uid] = time.time()
                merged.add(uid)
    return merged
