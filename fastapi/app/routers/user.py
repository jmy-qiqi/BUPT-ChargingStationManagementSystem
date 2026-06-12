# Fastapi
import datetime

from fastapi import APIRouter, Depends, HTTPException
from typing import Union, Optional
from fastapi import Header
from typing_extensions import Annotated

# 用于FastAPI解析json格式数据
from pydantic import BaseModel

from app.utils import utils
from app.utils import online_users
from app.dao import user as user_dao
from app.dao import bill as bill_dao
from app.service.user import UserState
from app.service.user import dispatching
from app.dependencies import get_token_header

router = APIRouter(
    prefix="/user",
    # tags=["user"],
    # dependencies=[Depends(get_token_header)],
    # responses={404: {"description": "Not found"}},
)


class LoginUser(BaseModel):
    user_name: str
    password: str
    # address: Optional[str] = None       # 住址 可选字段


@router.post("/login")
async def user_login(user: LoginUser):
    """用户登录"""
    print(user.user_name, "login")
    """验证用户名密码"""
    psw = utils.hash_password(user.password)
    info = user_dao.login(user.user_name, psw)
    if info['code'] == 1:
        uid = info['data']['user_id']
        info['data']['token'] = utils.generate_token(uid)
        online_users.go_online(uid)
    return info


class LogonUser(BaseModel):
    user_name: str
    password: str
    car_id: str
    car_capacity: float


@router.post("/register")
async def user_register(user: LogonUser):
    """用户注册"""
    print(user.user_name, "register")
    """验证用户名在数据库中是否有重复，如果重复则返回失败信息"""
    psw = utils.hash_password(user.password)
    info = user_dao.logon(user.user_name, psw, user.car_id, user.car_capacity)
    if info['code'] == 1:
        uid = info['data']['user_id']
        info['data']['token'] = utils.generate_token(uid)
        online_users.go_online(uid)
    return info


class LogoutUser(BaseModel):
    user_id: str


@router.post("/getProfile")
async def get_profile(authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    profile = user_dao.get_user_by_id(int(info))
    if not profile:
        return {"code": 0, "message": "用户不存在"}
    return {"code": 1, "message": "查询成功", "data": profile}


@router.post("/heartbeat")
async def heartbeat(authorization: Annotated[Union[str, None], Header()] = None):
    """客户端心跳，维持管理端在线状态展示。"""
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    online_users.go_online(int(info))
    return {"code": 1, "message": "ok", "data": {"user_id": int(info)}}


@router.post("/logout")
async def log_out(user: LogoutUser, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    online_users.go_offline(int(info))
    return {"code": 1, "message": "登出成功"}


class ChargingRequest(BaseModel):
    car_id: str
    request_amount: float = 0
    request_mode: str
    full_charge: bool = False


@router.post("/chargingRequest")
async def user_register(charging_request: ChargingRequest, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    amount = charging_request.request_amount
    if charging_request.full_charge:
        battery = user_dao.get_battery_info(charging_request.car_id)
        if not battery:
            return {"code": 0, "message": "车辆不存在"}
        amount = round(battery['capacity'] - battery['remaining'], 2)
        if amount <= 0:
            return {"code": 0, "message": "电池已满，无需充电"}
    data = dispatching.new_car_come(
        user_id=info,
        car_id=charging_request.car_id,
        mode=charging_request.request_mode,
        degree=amount,
    )
    return data


class CarId(BaseModel):
    car_id: str


@router.post("/queryCarState")
async def query_car_state(parm: CarId, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    car_id = parm.car_id
    data = dispatching.get_car_state(car_id)
    return data


class ChangeChargingMode(BaseModel):
    car_id: str
    request_mode: str


@router.post("/changeChargingMode")
async def change_charging_mode(parm: ChangeChargingMode, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    return dispatching.change_mode(parm.car_id, parm.request_mode)


class ChangeChargingAmount(BaseModel):
    car_id: str
    request_amount: float


@router.post("/changeChargingAmount")
async def change_charging_amount(parm: ChangeChargingAmount,
                                 authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    return dispatching.change_degree(parm.car_id, parm.request_amount)


@router.post("/beginCharging")
async def begin_charging(parm: CarId, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    return dispatching.begin_charging(parm.car_id)


@router.post("/getChargingState")
async def get_charging_state(parm: CarId, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    return dispatching.get_the_bill(parm.car_id)


class EndCharging(BaseModel):
    car_id: str
    requeue: bool = False


@router.post("/endCharging")
async def end_charging(parm: EndCharging, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    return dispatching.user_terminate(parm.car_id, requeue=parm.requeue)


class ChangeCapacity(BaseModel):
    car_id: str
    car_capacity: float


@router.post("/changeCapacity")
async def change_capacity(parm: ChangeCapacity, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    return dispatching.change_capacity(parm.car_id, parm.car_capacity)


class ChangeRemaining(BaseModel):
    car_id: str
    remaining: float


@router.post("/changeRemaining")
async def change_remaining(parm: ChangeRemaining, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    return dispatching.change_remaining(parm.car_id, parm.remaining)



class GetTotalBill(BaseModel):
    car_id: str
    bill_date: Optional[str] = None


@router.post("/getTotalBill")
async def get_total_bill(pram: GetTotalBill, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    return {
        "code": 1,
        "message": "查询成功",
        "data": {
            'bill_list': dispatching.get_total_bill_list(pram.car_id, pram.bill_date)
        }
    }


class BillId(BaseModel):
    bill_id: str


class ReconcileBill(BaseModel):
    car_id: str
    bill_id: str
    end_time: str


@router.post("/reconcileBill")
async def reconcile_bill(pram: ReconcileBill, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    return dispatching.reconcile_bill(pram.bill_id, pram.car_id, pram.end_time)


@router.post("/getDetailBill")
async def get_detail_bill(pram: BillId, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    return dispatching.get_detail_bill(pram.bill_id)


class PayBill(BaseModel):
    bill_id: str
    end_time: Optional[str] = None


@router.post("/getPayBill")
async def get_pay_bill(pram: PayBill, authorization: Annotated[Union[str, None], Header()] = None):
    flag, info = utils.decode_token(authorization)
    if not flag:
        return {"code": 0, "message": info}
    return dispatching.pay_the_bill(pram.bill_id, pram.end_time)
