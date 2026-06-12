"""充电桩编号与标签的统一工具（与 config 保持一致）。"""
from typing import Dict, List, Optional

from app.utils import config

# 旧版配置遗留桩号 → 当前有效桩号
LEGACY_PILE_REMAP = {
    30: 20,
    40: 31,
    41: 21,
    51: 11,
}


def get_fast_pile_ids() -> List[int]:
    return [i * 10 for i in range(1, config.FastChargingPileNum + 1)]


def get_slow_pile_ids() -> List[int]:
    return [i * 10 + 1 for i in range(1, config.TrickleChargingPileNum + 1)]


def get_all_pile_ids() -> List[int]:
    return get_fast_pile_ids() + get_slow_pile_ids()


def is_valid_pile_id(pile_id: int) -> bool:
    return pile_id in get_all_pile_ids()


def is_fast_pile(pile_id: int) -> bool:
    return pile_id in get_fast_pile_ids()


def is_slow_pile(pile_id: int) -> bool:
    return pile_id in get_slow_pile_ids()


def normalize_pile_id(pile_id: Optional[int]) -> Optional[int]:
    if pile_id is None:
        return None
    pile_id = int(pile_id)
    if is_valid_pile_id(pile_id):
        return pile_id
    return LEGACY_PILE_REMAP.get(pile_id, pile_id)


def pile_id_to_label(pile_id: int) -> str:
    pile_id = normalize_pile_id(pile_id)
    if pile_id in get_fast_pile_ids():
        idx = get_fast_pile_ids().index(pile_id)
        return f'快充充电桩{chr(65 + idx)}'
    if pile_id in get_slow_pile_ids():
        idx = get_slow_pile_ids().index(pile_id)
        return f'慢充充电桩{chr(65 + config.FastChargingPileNum + idx)}'
    return f'未知桩#{pile_id}'


def get_pile_label_map() -> Dict[int, str]:
    return {pid: pile_id_to_label(pid) for pid in get_all_pile_ids()}
