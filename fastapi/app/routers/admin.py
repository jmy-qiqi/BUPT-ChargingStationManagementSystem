from enum import Enum

from fastapi import APIRouter
from fastapi import Header
from typing import Union, Optional
from typing_extensions import Annotated
from pydantic import BaseModel
from app.dao.connection import my_connect
from app.utils import utils
from app.dao import admin as admin_dao
from app.utils import config
from app.utils.pile_utils import get_fast_pile_ids, get_slow_pile_ids, get_pile_label_map
from app.service.user import dispatching

router = APIRouter(prefix="/admin")

# 管理员密码
admin_password = '123'

# 等待队列
# state_list = [
#     {
#         'user_id': 1,
#         'car_capacity': 43.5,
#         'request_amount': 23,
#         'wait_time': 1.3,
#         'pile_id': 20,
#         'car_state': '充电区',
#         'request_mode': '快充'
#     },
#     {
#         'user_id': 2,
#         'car_capacity': 32.5,
#         'request_amount': 21,
#         'wait_time': 0.3,
#         'pile_id': 10,
#         'car_state': '充电区',
#         'request_mode': '快充'
#     },
#     {
#         'user_id': 3,
#         'car_capacity': 23.5,
#         'request_amount': 21,
#         'wait_time': 0.5,
#         'pile_id': 0,
#         'car_state': '等待区',
#         'request_mode': '慢充'
#     },
#     {
#         'user_id': 4,
#         'car_capacity': 15.5,
#         'request_amount': 6,
#         'wait_time': 1.5,
#         'pile_id': 10,
#         'car_state': '充电区',
#         'request_mode': '快充'
#     },
#     {
#         'user_id': 5,
#         'car_capacity': 12.5,
#         'request_amount': 5,
#         'wait_time': 0.5,
#         'pile_id': 0,
#         'car_state': '等待区',
#         'request_mode': '快充'
#     },
# ]

# 1.创建数据库连接
conn = my_connect.conn
# 2.创建cursor对象
cursor = my_connect.c


class PileState(Enum):
    off = '关闭'
    free = '空闲'
    using = "使用中"
    damage = "损坏"


class PileId(BaseModel):
    pile_id: int


@router.post("/powerCrash")
async def pile_broken(pram: PileId, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {'code': 0, 'message': info}
    state = PileState(admin_dao.get_pile_state(pram.pile_id))
    if state == PileState.off:
        return {'code': 0, 'message': '该充电桩已经关闭，无法损坏'}
    elif state == PileState.damage:
        return {'code': 0, 'message': '该充电桩已经损坏'}
    else:
        dispatching.pile_damage(pram.pile_id)
        return {'code': 1, 'message': '损坏成功'}


@router.post("/pileRepair")
async def pile_repair(pram: PileId):
    state = PileState(admin_dao.get_pile_state(pram.pile_id))
    if state != PileState.damage:
        return {'code': 0, 'message': '该充电桩正常，无法修复'}
    else:
        dispatching.pile_repair(pram.pile_id)
        return {'code': 1, 'message': '修复成功'}


class Admin(BaseModel):
    password: str


@router.post("/login")
async def login(admin: Admin):
    if admin.password == admin_password:
        return {
            'code': 1,
            'message': '登录成功',
            'data': {
                'token': utils.generate_token(0)
            }
        }
    else:
        print(admin.password)
        return {
            'code': 0,
            'message': '密码错误'
        }


@router.post("/queryPileAmount")
async def query_pile_amount(authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if flag:
        # 充电桩数量
        amount = config.FastChargingPileNum + config.TrickleChargingPileNum
        fast_pile_id = get_fast_pile_ids()
        slow_pile_id = get_slow_pile_ids()
        return {
            'code': 1,
            'message': '成功得到充电桩数量',
            'data': {
                'amount': amount,
                'fast_pile_id': [{'pile_id': i} for i in fast_pile_id],
                'slow_pile_id': [{'pile_id': i} for i in slow_pile_id]
            }
        }
    else:
        return {
            'code': 0,
            'message': info
        }


@router.post("/logout")
async def logout(authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if flag:
        return {
            'code': 1,
            'message': '成功登出',
        }
    else:
        return {
            'code': 0,
            'message': info
        }


class Pile(BaseModel):
    pile_id: int


@router.post("/queryPileState")
async def query_pile_state(pile: Pile, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if flag:
        data = admin_dao.getPileState(pile.pile_id)
        # print(f"return pile_id {pile.pile_id}")
        # print(datetime.datetime.now().strftime("%H:%M:%S.%f"))
        return {
            'code': 1,
            'message': '成功得到充电桩状态',
            'data': data
        }
    else:
        return {
            'code': 0,
            'message': info
        }


@router.post("/powerOn")
async def power_on(pram: Pile, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {'code': 0, 'message': info}
    state = PileState(admin_dao.get_pile_state(pram.pile_id))
    if state == PileState.damage:
        dispatching.pile_repair(pram.pile_id)
        return {'code': 1, 'message': '修复成功'}
    elif state == PileState.off:
        data = dispatching.turn_on_the_pile(pram.pile_id)
        return data
    else:
        return {'code': 0, 'message': '该充电桩已经开启'}


@router.post("/powerOff")
async def power_off(pile: Pile, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if flag:
        data = dispatching.turn_off_the_pile(pile.pile_id)
        return data
    else:
        return {
            'code': 0,
            'message': '未能正常关闭充电桩'
        }


class Price(BaseModel):
    low_price: float
    mid_price: float
    high_price: float


@router.post("/setPrice")
async def set_price(price: Price, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if flag:
        config.PeakRate = price.high_price
        config.NormalRate = price.mid_price
        config.OffPeakRate = price.low_price
        return {
            'code': 1,
            'message': '成功设置价格'
        }
    else:
        return {
            'code': 0,
            'message': info
        }


class WaitingAreaSizeParam(BaseModel):
    waiting_area_size: int


@router.post("/setWaitingArea")
async def set_waiting_area(pram: WaitingAreaSizeParam, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {'code': 0, 'message': info}
    return dispatching.update_waiting_area_size(pram.waiting_area_size)


class ChargingQueueLenParam(BaseModel):
    charging_queue_len: int


@router.post("/setChargingQueueLen")
async def set_charging_queue_len(pram: ChargingQueueLenParam, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {'code': 0, 'message': info}
    return dispatching.update_charging_queue_len(pram.charging_queue_len)


class Report(BaseModel):
    pile_id: int
    start_date: str
    end_date: str


class BillExportDate(BaseModel):
    bill_date: Optional[str] = None


@router.post("/exportBillCsv")
async def export_bill_csv(parm: BillExportDate, authorization: Annotated[Union[str, None], Header()] = None):
    """导出指定日期的全部充电详单明细为 CSV（默认系统当日）。"""
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {'code': 0, 'message': info}
    from app.dao import bill as bill_dao
    from app.utils.my_time import virtual_time
    bill_date = parm.bill_date or virtual_time.get_current_date()
    rows = bill_dao.get_bills_by_date_for_export(bill_date)
    csv_content = bill_dao.build_bills_csv(rows)
    return {
        'code': 1,
        'message': '导出成功',
        'data': {
            'bill_date': bill_date,
            'count': len(rows),
            'filename': f'bill_detail_{bill_date}.csv',
            'csv': csv_content,
        },
    }


@router.post("/queryReport")
async def query_report(report: Report, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if flag:
        data = admin_dao.getPileReport(report.pile_id, report.start_date, report.end_date, cursor)
        # print(data)
        return {
            'code': 1,
            'message': '成功得到充电桩报表',
            'data': data
        }
    else:
        return {
            'code': 0,
            'message': info,
        }


@router.post("/queryQueueState")
async def query_queue_state(authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if flag:
        return {
            'code': 1,
            'message': '成功返回队列状态',
            'data': {
                'state_list': dispatching.get_all_queue_state()
            }
        }
    else:
        return {
            'code': 0,
            'message': info
        }


@router.post("/queryStationOverview")
async def query_station_overview(authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {'code': 0, 'message': info}
    return dispatching.get_station_overview()


@router.post("/queryAllUsers")
async def query_all_users(authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {'code': 0, 'message': info}
    import app.dao.user as user_dao
    from app.utils import online_users
    from app.service.user import dispatching
    users = user_dao.get_all_users()
    active_ids = dispatching.info.get_active_user_ids()
    online_ids = online_users.resolve_online_ids(active_ids)
    for u in users:
        u['is_online'] = int(u['user_id']) in online_ids
    online_count = sum(1 for u in users if u['is_online'])
    return {
        'code': 1,
        'message': '查询成功',
        'data': {
            'users': users,
            'online_count': online_count,
            'online_user_ids': sorted(online_ids),
        },
    }


class UpdateUser(BaseModel):
    user_id: int
    user_name: Optional[str] = None
    car_id: Optional[str] = None
    car_capacity: Optional[float] = None
    remaining: Optional[float] = None


@router.post("/updateUser")
async def update_user(pram: UpdateUser, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {'code': 0, 'message': info}
    import app.dao.user as user_dao
    from app.sync_pile_report import sync_pile_report
    result = user_dao.update_user(
        pram.user_id, pram.user_name, pram.car_id, pram.car_capacity, pram.remaining
    )
    if result.get('code') == 1 and pram.car_id is not None:
        sync_pile_report()
    return result


class ResetPassword(BaseModel):
    user_id: int
    new_password: str


@router.post("/resetUserPassword")
async def reset_user_password(pram: ResetPassword, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {'code': 0, 'message': info}
    if not pram.new_password:
        return {'code': 0, 'message': '新密码不能为空'}
    import app.dao.user as user_dao
    psw = utils.hash_password(pram.new_password)
    return user_dao.reset_password(pram.user_id, psw)


class DeleteUser(BaseModel):
    user_id: int


@router.post("/deleteUser")
async def delete_user(pram: DeleteUser, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {'code': 0, 'message': info}
    import app.dao.user as user_dao
    from app.sync_pile_report import sync_pile_report
    result = user_dao.delete_user(pram.user_id)
    if result.get('code') == 1:
        sync_pile_report()
    return result


@router.post("/queryConfig")
async def query_config(authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {'code': 0, 'message': info}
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
            'peak_rate': config.PeakRate,
            'normal_rate': config.NormalRate,
            'off_peak_rate': config.OffPeakRate,
            'service_fee_rate': config.ServiceFeeRate,
            'fast_pile_ids': get_fast_pile_ids(),
            'slow_pile_ids': get_slow_pile_ids(),
            'pile_labels': {str(k): v for k, v in get_pile_label_map().items()},
        },
    }
