from enum import Enum
from fastapi import APIRouter
from fastapi import Header
from typing import Union
from typing_extensions import Annotated
from pydantic import BaseModel
from app.dao.connection import my_connect
from app.utils import utils
from app.dao import admin as admin_dao
from app.utils import config
from app.utils.pile_utils import get_fast_pile_ids, get_slow_pile_ids, get_pile_label_map
from app.service.user import dispatching
from app.utils.my_time import virtual_time
from app.utils.boot import BOOT_ID

router = APIRouter(prefix="/system")





class Rate(BaseModel):
    rate: float


@router.post("/accelerate")
async def time_accelerate(pram: Rate):
    virtual_time.accelerate(pram.rate)
    # print(virtual_time)
    return {'code': 1, 'message': '加速成功', 'data': pram.rate}


@router.post("/getTime")
async def get_time():
    # print(virtual_time)
    return {'code': 1, 'message': '获取成功', 'data': virtual_time.get_current_datetime()}


@router.post("/queryConfig")
async def query_config():
    return {
        'code': 1,
        'message': '查询成功',
        'data': {
            'fast_pile_num': config.FastChargingPileNum,
            'slow_pile_num': config.TrickleChargingPileNum,
            'waiting_area_size': config.WaitingAreaSize,
            'charging_queue_len': config.ChargingQueueLen,
            'fast_power': config.FastChargingPower,
            'slow_power': config.SlowChargingPower,
            'fast_pile_ids': get_fast_pile_ids(),
            'slow_pile_ids': get_slow_pile_ids(),
            'pile_labels': {str(k): v for k, v in get_pile_label_map().items()},
            'boot_id': BOOT_ID,
            'waiting_total': dispatching.area.waiting_area.get_all_len(),
            'waiting_has_vacancy': dispatching.area.waiting_area.has_vacancy(),
            'fault_dispatch_mode': config.FaultDispatchMode,
        },
    }

