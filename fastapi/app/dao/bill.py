import csv
import io
from typing import List, Optional

from app.utils import utils, config
from app.utils.pile_utils import pile_id_to_label, normalize_pile_id, is_fast_pile, LEGACY_PILE_REMAP
from app.dao.connection import my_connect
from app.utils.my_time import virtual_time
import sqlite3


def power_for_pile(pile_id: int) -> float:
    pid = normalize_pile_id(pile_id)
    return config.FastChargingPower if is_fast_pile(pid) else config.SlowChargingPower


def is_unsettled_bill(data: dict) -> bool:
    """未结算账单：创建时占位 0 元且启动/停止时间相同（后端异常终止未 finalize）。"""
    if data.get('total_fee', 0) > 0:
        return False
    if data.get('start_time') != data.get('end_time'):
        return False
    charge_duration = data.get('charge_duration', 0)
    if charge_duration and charge_duration > 0:
        return False
    return True


def is_unsettled_summary(row: dict) -> bool:
    return row.get('total_fee', 0) == 0 and row.get('start_time') == row.get('end_time')


def settle_bill(bill_ls: str, end_time: float, request_amount: Optional[float] = None):
    """按给定停止时间补算并写入数据库，返回 (True, bill_dict) 或 (False, error_msg)。"""
    start_time = get_start_time(bill_ls)
    if end_time <= start_time:
        return False, "停止时间须晚于启动时间"
    charge_duration = end_time - start_time
    cursor = my_connect.c.execute(
        f"select pile_id from bill where bill_ls='{bill_ls}'"
    )
    pile_id = None
    for row in cursor:
        pile_id = row[0]
    if pile_id is None:
        return False, "账单不存在"
    power = power_for_pile(pile_id)
    charge_amount = round(charge_duration * power / 3600, 2)
    if request_amount is not None:
        charge_amount = min(charge_amount, request_amount)
    charge_fee, service_fee = utils.calculate_bill(start_time, charge_duration, power)
    update_bill(bill_ls, charge_fee, service_fee, end_time, charge_duration, charge_amount)
    return True, get_bill(bill_ls)


def bill_table():
    # 检查表是否存在
    my_connect.c.execute('''SELECT count(*) FROM sqlite_master WHERE type='table' AND name='bill' ''')
    for row in my_connect.c:
        if row[0] == 1:
            print("bill表格已存在")
            return
    my_connect.c.execute('''CREATE TABLE bill
               (bill_id          Integer PRIMARY KEY autoincrement,
               bill_ls           TEXT,
               car_id            TEXT     NOT NULL,
               bill_date         TEXT    NOT NULL,
               pile_id           Integer    NOT NULL,
               charge_amount     REAL    NOT NULL,
               charge_duration     REAL    NOT NULL,
               start_time         REAL    NOT NULL,
               end_time         REAL    NOT NULL,
               total_charge_fee         REAL    NOT NULL,
               total_service_fee         REAL    NOT NULL,
               total_fee         REAL    NOT NULL,
               pay_state         Integer      NOT NULL);''')
    print("数据表创建成功")
    my_connect.conn.commit()


def create_bill(car_id: str, pile_id: int, charge_amount: float, charge_duration: float, total_charge_fee: float,
                total_service_fee: float):
    bill_date = virtual_time.get_current_date()
    start_time = virtual_time.get_current_time()
    end_time = start_time + charge_duration
    # print("when create bill, end_time is ", utils.formate_datetime_s(end_time))
    total_fee = round(total_charge_fee + total_service_fee, 2)
    my_connect.c.execute(f"INSERT INTO bill (car_id,bill_date,pile_id,charge_amount,charge_duration, \
    start_time,end_time,total_charge_fee,total_service_fee,total_fee,pay_state) \
    VALUES ('{car_id}', '{bill_date}', {pile_id}, {charge_amount}, {charge_duration}, \
    {start_time}, {end_time}, {total_charge_fee}, {total_service_fee}, {total_fee}, {0})")
    print("账单数据表插入成功")
    my_connect.conn.commit()
    cursor = my_connect.c.execute(f"select max(bill_id) from bill")
    if cursor.rowcount == 0:
        raise sqlite3.Error("bill_id is None")
    for row in cursor:
        bill_id = row[0]
    bill_ls = utils.generate_bill_ls(bill_id)
    my_connect.c.execute(f"UPDATE bill set bill_ls = '{bill_ls}' where bill_id={bill_id}")
    print("账单数据库表填入流水号成功")
    my_connect.conn.commit()
    return bill_ls


def get_bill_from_id(bill_id: int):
    """
    用于测试
    :param bill_id: 主键
    :return: 全部数据
    """
    cursor = my_connect.c.execute(f"select bill_ls,car_id,bill_date,pile_id,charge_amount,charge_duration, \
    start_time,end_time,total_charge_fee,total_service_fee,total_fee,pay_state from bill where bill_id={bill_id}")
    for row in cursor:
        return {
            "bill_id": row[0],
            "car_id": row[1],
            "bill_date": row[2],
            "pile_id": row[3],
            "charge_amount": round(row[4], 2),
            "charge_duration": round(row[5] / 3600, 2),
            "start_time": utils.format_datetime_s(row[6]),
            "end_time": utils.format_datetime_s(row[7]),
            "total_charge_fee": row[8],
            "total_service_fee": row[9],
            "total_fee": row[10],
            "pay_state": row[11],
        }


def get_bill(bill_ls, conn=my_connect.conn, c=my_connect.c):
    """bill_id,car_id,bill_date,pile_id,charge_amount,charge_duration, \
    start_time,end_time,total_charge_fee,total_service_fee,total_fee,pay_state"""
    cursor = c.execute(f"select bill_id,car_id,bill_date,pile_id,charge_amount,charge_duration, \
    start_time,end_time,total_charge_fee,total_service_fee,total_fee,pay_state from bill where bill_ls='{bill_ls}'")
    if cursor.rowcount == 0:
        raise Exception("bill_ls is not exist")
    for row in cursor:
        return {
            "bill_id": bill_ls,
            "car_id": row[1],
            "bill_date": row[2],
            "pile_id": row[3],
            "charge_amount": round(row[4], 2),
            "charge_duration": round(row[5] / 3600, 2),
            "start_time": utils.format_datetime_s(row[6]),
            "end_time": utils.format_datetime_s(row[7]),
            "total_charge_fee": row[8],
            "total_service_fee": row[9],
            "total_fee": row[10],
            "pay_state": row[11],
        }


def get_all_bill(car_id: str, date: Optional[str] = None):
    """如果没有传入日期，就返回所有的账单。如果bill_date==date，就返回当天的账单"""
    if date is None or date is "":
        cursor = my_connect.c.execute(f"select bill_ls,car_id,bill_date,pile_id, \
        start_time,end_time,total_fee,pay_state from bill where car_id='{car_id}' \
        order by start_time desc, bill_ls desc")
    else:
        cursor = my_connect.c.execute(f"select bill_ls,car_id,bill_date,pile_id, \
        start_time,end_time,total_fee,pay_state from bill where car_id='{car_id}' and bill_date='{date}' \
        order by start_time desc, bill_ls desc")
    result = []
    for row in cursor:
        result.append({
            "bill_id": row[0],
            "car_id": row[1],
            "bill_date": row[2],
            "pile_id": row[3],
            "start_time": utils.format_datetime_s(row[4]),
            "end_time": utils.format_datetime_s(row[5]),
            "total_fee": round(row[6], 2),
            "pay_state": row[7],
        })
    return result


def pay_the_bill(bill_ls: str):
    """支付账单, 将pay_state置为1。如果账单不存在，返回False。如果pay_state已经为1，返回False"""
    cursor = my_connect.c.execute(f"select pay_state from bill where bill_ls='{bill_ls}'")
    if cursor.rowcount == 0:
        return False, "账单不存在"
    for row in cursor:
        if row[0] == 1:
            return False, "账单已经支付"
    my_connect.c.execute(f"UPDATE bill set pay_state = 1 where bill_ls='{bill_ls}'")
    my_connect.conn.commit()
    return True, "支付成功"


def get_car_id(bill_ls: str):
    cursor = my_connect.c.execute(f"select car_id from bill where bill_ls='{bill_ls}'")
    if cursor.rowcount == 0:
        raise Exception("bill_ls not exist")
    for row in cursor:
        return row[0]


def update_bill(bill_ls: str, total_charge_fee: float, total_service_fee: float, end_time: float,
                charge_duration: float, charge_amount: float):
    total_fee = round(total_charge_fee + total_service_fee, 2)
    # print("when update bill, end_time is", utils.formate_datetime_f(end_time), utils.formate_datetime_s(end_time))
    my_connect.c.execute(f"UPDATE bill set total_charge_fee = {total_charge_fee},total_service_fee = {total_service_fee}, \
        total_fee = {total_fee},end_time = {end_time},charge_duration={charge_duration},charge_amount={charge_amount}\
         where bill_ls='{bill_ls}'")
    my_connect.conn.commit()


def get_start_time(bill_ls: str):
    cursor = my_connect.c.execute(f"select start_time from bill where bill_ls='{bill_ls}'")
    if cursor.rowcount == 0:
        raise Exception("bill_ls not exist")
    for row in cursor:
        return row[0]


def del_bill(bill_id: int):
    my_connect.c.execute(f"delete from bill where bill_id={bill_id}")
    my_connect.conn.commit()


def aggregate_pile_stats(pile_id: int, start_date: str, end_date: str) -> dict:
    """从 bill 表汇总充电桩运营数据（含未支付详单，有实际电量即计入）。"""
    pid = normalize_pile_id(pile_id)
    legacy_ids = [pid] + [k for k, v in LEGACY_PILE_REMAP.items() if v == pid]
    placeholders = ','.join('?' * len(legacy_ids))
    cursor = my_connect.c.execute(
        f"""SELECT COUNT(*),
                   COALESCE(SUM(charge_duration), 0) / 3600.0,
                   COALESCE(SUM(charge_amount), 0),
                   COALESCE(SUM(total_charge_fee), 0),
                   COALESCE(SUM(total_service_fee), 0)
            FROM bill
            WHERE pile_id IN ({placeholders})
              AND bill_date >= ? AND bill_date <= ?
              AND charge_amount > 0""",
        (*legacy_ids, start_date, end_date),
    )
    row = cursor.fetchone()
    num = row[0] or 0
    charge_time = round(row[1] or 0, 2)
    capacity = round(row[2] or 0, 2)
    charge_fee = round(row[3] or 0, 2)
    service_fee = round(row[4] or 0, 2)
    return {
        'total_charge_num': num,
        'total_charge_time': charge_time,
        'total_capacity': capacity,
        'total_charge_fee': charge_fee,
        'total_service_fee': service_fee,
        'total_fee': round(charge_fee + service_fee, 2),
        'start_date': start_date,
        'end_date': end_date,
    }


def aggregate_pile_stats_until(pile_id: int, end_date: str) -> dict:
    """累计至某日（含）的充电桩运营数据，供桩状态总览使用。"""
    pid = normalize_pile_id(pile_id)
    legacy_ids = [pid] + [k for k, v in LEGACY_PILE_REMAP.items() if v == pid]
    placeholders = ','.join('?' * len(legacy_ids))
    cursor = my_connect.c.execute(
        f"""SELECT COUNT(*),
                   COALESCE(SUM(charge_duration), 0) / 3600.0,
                   COALESCE(SUM(charge_amount), 0)
            FROM bill
            WHERE pile_id IN ({placeholders}) AND bill_date <= ? AND charge_amount > 0""",
        (*legacy_ids, end_date),
    )
    row = cursor.fetchone()
    return {
        'totalChargeNum': row[0] or 0,
        'totalChargeTime': round(row[1] or 0, 2),
        'totalCapacity': round(row[2] or 0, 2),
    }
    """管理员导出：指定日期的全部详单明细。"""
    cursor = my_connect.c.execute(
        """SELECT b.bill_ls, b.car_id, u.user_name, b.bill_date, b.pile_id,
                  b.charge_amount, b.charge_duration, b.start_time, b.end_time,
                  b.total_charge_fee, b.total_service_fee, b.total_fee, b.pay_state
           FROM bill b
           LEFT JOIN user u ON u.car_id = b.car_id
           WHERE b.bill_date = ?
           ORDER BY b.start_time ASC, b.bill_ls ASC""",
        (bill_date,),
    )
    result = []
    for row in cursor:
        pile_id = normalize_pile_id(row[4])
        result.append({
            "bill_ls": row[0],
            "car_id": row[1],
            "user_name": row[2] or "",
            "bill_date": row[3],
            "pile_id": pile_id,
            "pile_label": pile_id_to_label(pile_id) if pile_id else "",
            "charge_amount": round(row[5], 2),
            "charge_duration_hours": round(row[6] / 3600, 2),
            "start_time": utils.format_datetime_s(row[7]),
            "end_time": utils.format_datetime_s(row[8]),
            "total_charge_fee": round(row[9], 2),
            "total_service_fee": round(row[10], 2),
            "total_fee": round(row[11], 2),
            "pay_state": "已支付" if row[12] == 1 else "未支付",
        })
    return result


def build_bills_csv(rows: List[dict]) -> str:
    """生成 UTF-8 BOM CSV，便于 Excel 正确打开中文。"""
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow([
        "详单编号", "车牌号", "用户名(手机号)", "详单日期", "充电桩编号", "充电桩名称",
        "充电电量(度)", "充电时长(小时)", "启动时间", "停止时间",
        "充电费用(元)", "服务费用(元)", "总费用(元)", "支付状态",
    ])
    for r in rows:
        writer.writerow([
            r["bill_ls"], r["car_id"], r["user_name"], r["bill_date"],
            r["pile_id"], r["pile_label"],
            r["charge_amount"], r["charge_duration_hours"],
            r["start_time"], r["end_time"],
            r["total_charge_fee"], r["total_service_fee"], r["total_fee"],
            r["pay_state"],
        ])
    return "\ufeff" + output.getvalue()
