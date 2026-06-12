import copy
import datetime
from typing import List, Optional, Dict
from app.utils.my_time import virtual_time, VirtualTimer
from app.utils import my_time, utils
from enum import Enum
from app.utils import config
from app.utils import online_users
from app.utils.pile_utils import get_fast_pile_ids, get_slow_pile_ids, is_fast_pile, normalize_pile_id, pile_id_to_label
from app.dao import bill
import app.dao.user as user_dao
import app.dao.admin as admin_dao
import sqlite3


def queue_num_sort_key(q_info):
    """按排队号码数字顺序排序，如 F1 < F2 < F10"""
    return int(q_info.queue_num[1:])

class UserState(Enum):
    free = '空闲'
    waiting = '处于等候区'
    waiting_for_charging = '处于充电区'
    allow = '允许充电'
    charging = '正在充电'
    end = '充电结束'
    fault_waiting = '故障等候重调度'


class PileState(Enum):
    off = '关闭'
    free = '空闲'
    using = "使用中"
    damage = "损坏"


class Mode(Enum):
    fast = 'F'
    slow = 'T'


class Key(Enum):
    car_state = "车辆当前状态"
    queue_num = "排队号码"
    request_time = "充电请求时间"
    pile_id = "充电桩编号；当车辆在等候区时返回空值"
    request_mode = "充电模式"
    request_amount = "充电量"
    additional_bill_id = "详单编号"


class ChargingInfo:
    def __init__(self):
        self.__charging_info: Dict[str, Dict[Key, Optional]] = {}

    def add_car(self, car_id):
        self.__charging_info[car_id] = {}

    def del_car(self, car_id):
        self.__charging_info.pop(car_id)

    def get_car_state(self, car_id):
        if self.__charging_info.get(car_id, -1) == -1:
            return UserState.free
        # print("get car state", car_id, self.__charging_info[car_id][Key.car_state])
        return self.__charging_info[car_id][Key.car_state]

    def get_queue_num(self, car_id):
        return self.__charging_info[car_id][Key.queue_num]

    def get_request_time(self, car_id):
        return self.__charging_info[car_id][Key.request_time]

    def get_pile_id(self, car_id):
        return self.__charging_info[car_id].get(Key.pile_id, None)

    def get_bill_id(self, car_id):
        return self.__charging_info[car_id][Key.additional_bill_id]

    def get_mode(self, car_id):
        return self.__charging_info[car_id][Key.request_mode]

    def get_amount(self, car_id):
        return self.__charging_info[car_id][Key.request_amount]

    def get_additional_bill_id(self, car_id):
        return self.__charging_info[car_id][Key.additional_bill_id]

    def set_car_state(self, car_id, car_state):
        # print("set car state", car_id, car_state.value)
        self.__charging_info[car_id][Key.car_state] = car_state

    def set_queue_num(self, car_id, queue_num):
        self.__charging_info[car_id][Key.queue_num] = queue_num

    def set_request_time(self, car_id, request_time):
        self.__charging_info[car_id][Key.request_time] = request_time

    def set_pile_id(self, car_id, pile_id):
        self.__charging_info[car_id][Key.pile_id] = pile_id

    def set_bill_id(self, car_id, bill_id):
        self.__charging_info[car_id][Key.additional_bill_id] = bill_id

    def set_mode(self, car_id, mode):
        self.__charging_info[car_id][Key.request_mode] = mode

    def set_amount(self, car_id, amount):
        self.__charging_info[car_id][Key.request_amount] = amount

    def set_additional_bill_id(self, car_id, bill_id):
        self.__charging_info[car_id][Key.additional_bill_id] = bill_id

    def get_active_user_ids(self):
        """正在参与充电流程（非空闲）的用户 ID，用于管理端在线状态对齐。"""
        ids = set()
        for car_id in self.__charging_info.keys():
            try:
                user_id, _ = user_dao.get_car_info(car_id)
                if user_id is not None:
                    ids.add(int(user_id))
            except Exception:
                pass
        return ids

    def get_all_car_info(self):
        info_list = []
        for car_id in self.__charging_info.keys():
            user_id, car_capacity = user_dao.get_car_info(car_id)
            info_dict = {
                "car_id": car_id,
                "user_id": user_id,
                "car_capacity": car_capacity,
                "request_amount": self.get_amount(car_id),
                "request_mode": self.get_mode(car_id).value,
                "queue_num": self.get_queue_num(car_id),
                "wait_time": round((virtual_time.get_current_time() - self.get_request_time(car_id)) / 3600, 2),
                "pile_id": self.get_pile_id(car_id),
                "car_state": self.get_car_state(car_id).value
            }
            info_list.append(info_dict)
        return info_list

    def print_all_car_info_with_fee(self):
        info_list = []
        for car_id in self.__charging_info.keys():
            if self.get_car_state(car_id) == UserState.charging:
                start_time = bill.get_start_time(self.get_bill_id(car_id))
                charge_duration = virtual_time.get_current_time() - start_time
                power = config.FastChargingPower if self.get_mode(car_id) == Mode.fast else config.SlowChargingPower
                charge_amount = charge_duration * power / 3600
                charge_fee, service_fee = utils.calculate_bill(start_time, charge_duration, power)
                info_dict = {
                    "car_id": car_id,
                    "request_mode": self.get_mode(car_id).value,
                    "pile_id": self.get_pile_id(car_id),
                    "car_state": self.get_car_state(car_id).value,
                    "total_fee": round(charge_fee + service_fee, 2),
                    "charge_amount": charge_amount,
                }
                info_list.append(info_dict)
                print(info_dict)
            elif self.get_car_state(car_id) == UserState.waiting_for_charging:
                info_dict = {
                    "car_id": car_id,
                    "request_mode": self.get_mode(car_id).value,
                    "pile_id": self.get_pile_id(car_id),
                    "car_state": self.get_car_state(car_id).value,
                }
                info_list.append(info_dict)
                print(info_dict)



charging_info = ChargingInfo()


class QInfo:
    def __init__(self, mode: Mode, user_id: int, car_id: str, degree: float, queue_num: str):
        self.mode = mode
        self.user_id = user_id
        self.car_id = car_id
        self.degree = degree
        self.request_time = virtual_time.get_current_time()
        if mode == Mode.fast:
            speed = config.FastChargingPower
        else:
            speed = config.SlowChargingPower
        self.during = (degree / speed) * 60 * 60
        self.queue_num = queue_num
        charging_info.add_car(car_id)
        charging_info.set_mode(car_id, mode)
        charging_info.set_request_time(car_id, self.request_time)
        charging_info.set_queue_num(car_id, queue_num)
        charging_info.set_amount(car_id, degree)


class QInfoFactory:
    def __init__(self):
        self.__fast_number = 0
        self.__slow_number = 0

    def give_a_number(self, mode):
        if mode == Mode.fast:
            self.__fast_number += 1
            number = "F" + str(self.__fast_number)
        else:
            self.__slow_number += 1
            number = "T" + str(self.__slow_number)
        return number

    def manufacture_q_info(self, mode: Mode, user_id: int, car_id: str, degree: float):
        return QInfo(mode, user_id, car_id, degree, self.give_a_number(mode))


class QQueue:
    def __init__(self, mode: Mode, max_len):
        self.mode = mode
        self.max_len = max_len
        self.speed = config.FastChargingPower if mode == Mode.fast else config.SlowChargingPower
        self.__q: List[QInfo] = []

    def get_car_position(self, car_id):
        i = 0
        for q_info in self.__q:
            if q_info.car_id == car_id:
                return i
            i += 1
        raise Exception("Your are not in this queue")

    def get_len(self):
        return len(self.__q)

    def pop(self, index=0):
        if self.get_len() <= index:
            raise Exception("Index is out of queue length, can not pop")
        return self.__q.pop(index)

    def push(self, q_info: QInfo):
        if self.get_len() == self.max_len:
            raise Exception("The queue is full, can not push")
        self.__q.append(q_info)

    def get_queue(self):
        return copy.deepcopy(self.__q)

    def get_first_one(self):
        return copy.deepcopy(self.__q[0])

    def change_degree(self, index, degree):
        self.__q[index].degree = degree
        self.__q[index].during = (degree / self.speed) * 60 * 60

    def clear(self):
        self.__q.clear()


class ChargingStationQueue(QQueue):
    def __init__(self, mode: Mode):
        super().__init__(mode, max_len=config.ChargingQueueLen)

    def change_degree(self, index, degree):
        raise Exception("Can't change degree in charging area")


class ChargingStation:
    def __init__(self, mode: Mode, pile_id: int, state: PileState):
        self.mode = mode
        self.pile_id = pile_id
        if mode == Mode.fast:
            self.power = config.FastChargingPower
        else:
            self.power = config.SlowChargingPower
        self.q_queue = ChargingStationQueue(mode)
        self.end_time: float = -1
        self.state: PileState = state
        self.timer: Optional[VirtualTimer] = None
        # admin_dao.init_pile_state(pile_id)

    def calculate_bill(self, start_time: float, charge_duration: float):
        return utils.calculate_bill(start_time, charge_duration, self.power)

    def add_car(self, q_info: QInfo) -> UserState:
        # 设置队列的结束时间
        if self.q_queue.get_len() == 0:
            self.end_time = virtual_time.get_current_time() + q_info.during
        elif 0 < self.q_queue.get_len() < self.q_queue.max_len:
            self.end_time += q_info.during
        else:
            raise Exception("The queue is full, can not add car into this charging station area")
        self.q_queue.push(q_info)
        return UserState.waiting_for_charging

    def start_charging(self, car_id):
        first_info = self.q_queue.get_first_one()
        if car_id == first_info.car_id:
            # 更改充电桩状态
            self.state = PileState.using
            # 更改预计排队时间
            waiting_time = 0
            for q_info in self.q_queue.get_queue():
                waiting_time += q_info.during
            self.end_time = virtual_time.get_current_time() + waiting_time
            # 启动定时器
            self.timer = my_time.start_timer(first_info.during, callback=dispatching.a_car_finish,
                                             args=(self.pile_id, self.mode, car_id))
            # 创建账单（仅记录开始时间，费用在结束充电时按实际充电量结算）
            bill_ls = bill.create_bill(car_id, self.pile_id, 0, 0, 0, 0)
            charging_info.set_bill_id(car_id, bill_ls)
        else:
            raise Exception("You are not the first one in the charging queue, can not start charging")

    def __finalize_bill(self, car_id):
        """按实际充电时长结算费用（提前结束只计已充电量）"""
        bill_ls = charging_info.get_bill_id(car_id)
        if not bill_ls:
            return 0
        start_time = bill.get_start_time(bill_ls)
        end_time = virtual_time.get_current_time()
        charge_duration = max(0.0, end_time - start_time)
        charge_amount = round(charge_duration * self.power / 3600, 2)
        request_amount = charging_info.get_amount(car_id)
        if request_amount is not None:
            charge_amount = min(charge_amount, request_amount)
        charge_fee, service_fee = self.calculate_bill(start_time, charge_duration)
        bill.update_bill(bill_ls, charge_fee, service_fee, end_time, charge_duration, charge_amount)
        return charge_amount

    def __change_bill(self, car_id):
        print("修改账单")
        return self.__finalize_bill(car_id)

    def __end_charging(self, car_id):
        """
                分3种情况调用:
                ① 由系统定时器结束充电发起。 ② 由用户终止充电。 ③ 用户还没有开始充电时取消充电。
                :param car_id: car_id
                :return: None
                """
        # ① 由系统定时器结束充电发起。 ② 由用户终止充电。都需要停止充电
        if self.state == PileState.using:
            self.timer.terminate()
            self.__finalize_bill(car_id)
            self.state = PileState.free
            admin_dao.changePileState(self.pile_id, self.state.value)
        # 出队列
        position = self.q_queue.get_car_position(car_id)
        self.q_queue.pop(position)

    # 由用户或系统发起
    def normal_end_charging(self, car_id):
        self.__end_charging(car_id)
        # 更改预计排队时间
        if self.q_queue.get_len() == 0:
            self.end_time = -1
        else:
            self.end_time = virtual_time.get_current_time()
            for q_info in self.q_queue.get_queue():
                self.end_time += q_info.during
            dispatching._auto_start_pile_first(self.pile_id, self.mode)

    def pop_car(self):
        car_id = self.q_queue.get_first_one().car_id
        self.__end_charging(car_id)

    def remove_car_from_queue(self, car_id: str):
        """从本桩队列移除指定车辆；若该车辆正在充电则结束计费。返回被移除的 QInfo 或 None。"""
        position = self.q_queue.get_car_position(car_id)
        if self.state == PileState.using and position == 0:
            self.normal_end_charging(car_id)
            return None
        q_info = self.q_queue.pop(position)
        if self.q_queue.get_len() == 0:
            self.end_time = -1
        else:
            self._refresh_end_time()
            dispatching._auto_start_pile_first(self.pile_id, self.mode)
        return q_info

    def _remaining_charge_seconds(self, car_id: str) -> float:
        """队首正在充电车辆的剩余充电秒数（基于账单开始时间与已充电量）。"""
        bill_ls = charging_info.get_bill_id(car_id)
        if not bill_ls:
            for q in self.q_queue.get_queue():
                if q.car_id == car_id:
                    return q.during
            return 0.0
        start_time = bill.get_start_time(bill_ls)
        elapsed = max(0.0, virtual_time.get_current_time() - start_time)
        request_amount = charging_info.get_amount(car_id)
        if request_amount is None:
            return 0.0
        charged = elapsed * self.power / 3600.0
        remaining_amount = max(0.0, request_amount - charged)
        return remaining_amount * 3600.0 / self.power

    def _refresh_end_time(self):
        """根据当前队列（含正在充电车辆的实际剩余时长）重算 end_time。"""
        if self.q_queue.get_len() == 0:
            self.end_time = -1
            return
        now = virtual_time.get_current_time()
        queue = self.q_queue.get_queue()
        if self.state == PileState.using:
            total = self._remaining_charge_seconds(queue[0].car_id)
            for q in queue[1:]:
                total += q.during
        else:
            total = sum(q.during for q in queue)
        self.end_time = now + total

    def get_queue_wait_time(self) -> float:
        """队列剩余等待时间：新加入车辆需等待的时长（队首按实际剩余充电时间计）。"""
        if self.q_queue.get_len() == 0:
            return 0.0
        queue = self.q_queue.get_queue()
        if self.state == PileState.using:
            wait = self._remaining_charge_seconds(queue[0].car_id)
            for q in queue[1:]:
                wait += q.during
            return wait
        if self.end_time >= 0:
            return max(0.0, self.end_time - virtual_time.get_current_time())
        return sum(q.during for q in queue)

    def get_end_time(self):
        return self.end_time

    def has_vacancy(self):
        return self.q_queue.get_len() < self.q_queue.max_len and \
            (self.state == PileState.free or self.state == PileState.using)

    def is_dispatch_candidate(self) -> bool:
        """是否为调度1候选桩：同类型、队列未满、且桩处于可用状态（非损坏/关闭）"""
        return self.has_vacancy()

    def damage(self) -> List[QInfo]:
        """故障：正在充电车辆立即结算并结束流程；尚未充电车辆返回待入故障等待区。"""
        waiting_cars: List[QInfo] = []
        if self.state == PileState.using and self.q_queue.get_len() > 0:
            car_id = self.q_queue.get_first_one().car_id
            self.timer.terminate()
            self.__finalize_bill(car_id)
            bill_ls = charging_info.get_bill_id(car_id)
            if bill_ls:
                data = bill.get_bill(bill_ls)
                admin_dao.updatePileReport(
                    pile_id=self.pile_id,
                    chargeTime=data["charge_duration"],
                    capacity=data['charge_amount'],
                    chargeFee=data['total_charge_fee'],
                    serviceFee=data['total_service_fee'],
                )
            charging_info.set_car_state(car_id, UserState.end)
            self.q_queue.pop(0)
        if self.q_queue.get_len() > 0:
            waiting_cars = self.q_queue.get_queue()
            self.q_queue.clear()
        self.state = PileState.damage
        self.end_time = -1
        return waiting_cars

    def repair(self):
        if self.state != PileState.damage:
            return
        self.state = PileState.free
        self.end_time = -1
        if self.q_queue.get_len() > 0:
            self.q_queue.clear()

    def extract_waiting_cars(self) -> List[QInfo]:
        """取出尚未开始充电的车辆（正在充电的首位车辆保留）。"""
        if self.state in (PileState.damage, PileState.off):
            return []
        extracted: List[QInfo] = []
        if self.state == PileState.using:
            while self.q_queue.get_len() > 1:
                extracted.append(self.q_queue.pop(1))
            self._refresh_end_time()
        elif self.state == PileState.free and self.q_queue.get_len() > 0:
            extracted = self.q_queue.get_queue()
            self.q_queue.clear()
            self.end_time = -1
        return extracted

    def take_out_all(self):
        q_info_list = self.q_queue.get_queue()
        if self.state == PileState.using:
            q_info_list.pop(0)
            for i in q_info_list:
                self.normal_end_charging(i.car_id)
        elif self.state == PileState.free:
            for i in q_info_list:
                self.normal_end_charging(i.car_id)
        else:
            raise Exception("Pile is damaged or closed")
        print(self.pile_id, "取出的队列长度", len(q_info_list))
        return q_info_list

    def turn_off(self):
        print("关闭充电桩", self.pile_id)
        if self.state == PileState.free:
            self.state = PileState.off
        else:
            raise Exception("Can not turn off the pile")

    def turn_on(self):
        print("打开充电桩", self.pile_id)
        if self.state == PileState.off:
            self.state = PileState.free
        else:
            raise Exception("Can not turn on the pile")


class ChargingAreaFastOrSlow:
    def __init__(self, mode):
        self.mode = mode
        if mode == Mode.fast:
            self.pile_num = config.FastChargingPileNum
            keys = get_fast_pile_ids()
        else:
            self.pile_num = config.TrickleChargingPileNum
            keys = get_slow_pile_ids()
        state_list = []
        for pile_id in keys:
            state_list.append(admin_dao.get_pile_state(pile_id))
        values = [ChargingStation(mode, i, PileState(state)) for i, state in zip(keys, state_list)]
        self.pile_dict: Dict[int, ChargingStation] = dict(zip(keys, values))

    def has_vacancy(self):
        for station in self.pile_dict.values():
            if station.has_vacancy():
                return True
        return False

    def add_car(self, pile_id, q_info: QInfo):
        return self.pile_dict[pile_id].add_car(q_info)

    def end_charging(self, car_id):
        pile_id = charging_info.get_pile_id(car_id)
        self.pile_dict[pile_id].normal_end_charging(car_id)

    def dispatch_for_car(self, q_info: QInfo):
        """
        调度1 选桩（第3~5步）：
        1. 候选集 = 同类型 && 队列未满 && 桩可用
        2. 对每个候选桩计算：完成时间 = 队列等待时间 + 自身充电时间
        3. 取完成时间最小的桩（同类型桩功率相同，自身充电时间一致，等价于选等待时间最短）
        """
        self_charge_time = q_info.during
        best_pile_id = None
        best_total = float('inf')
        for pile in self.pile_dict.values():
            if not pile.is_dispatch_candidate():
                continue
            wait_time = pile.get_queue_wait_time()
            total_time = wait_time + self_charge_time
            if total_time < best_total:
                best_total = total_time
                best_pile_id = pile.pile_id
        return best_pile_id

    def begin_charging(self, car_id):
        pile_id = charging_info.get_pile_id(car_id)
        self.pile_dict[pile_id].start_charging(car_id)

    def collect_waiting_cars_for_redispatch(self) -> List[QInfo]:
        """收集同类型正常桩中尚未开始充电的车辆（不含正在充电首位）。"""
        cars: List[QInfo] = []
        for station in self.pile_dict.values():
            if station.state in (PileState.free, PileState.using):
                cars.extend(station.extract_waiting_cars())
        return cars


class ChargingArea:
    def __init__(self):
        self.fast_area = ChargingAreaFastOrSlow(Mode.fast)
        self.slow_area = ChargingAreaFastOrSlow(Mode.slow)

    def has_vacancy(self, mode):
        if mode == Mode.fast:
            return self.fast_area.has_vacancy()
        else:
            return self.slow_area.has_vacancy()

    def add_car(self, mode, pile_id, q_info: QInfo) -> UserState:
        if mode == Mode.fast:
            return self.fast_area.add_car(pile_id, q_info)
        else:
            return self.slow_area.add_car(pile_id, q_info)

    def dispatch_for_car(self, mode, q_info: QInfo):
        if mode == Mode.fast:
            return self.fast_area.dispatch_for_car(q_info)
        else:
            return self.slow_area.dispatch_for_car(q_info)

    def end_charging(self, car_id: str):
        mode = charging_info.get_mode(car_id)
        if mode == Mode.fast:
            self.fast_area.end_charging(car_id)
        else:
            self.slow_area.end_charging(car_id)

    def get_your_position(self, car_id):
        mode = charging_info.get_mode(car_id)
        pile_id = charging_info.get_pile_id(car_id)
        if mode == Mode.fast:
            return self.fast_area.pile_dict[pile_id].q_queue.get_car_position(car_id)
        else:
            return self.slow_area.pile_dict[pile_id].q_queue.get_car_position(car_id)

    def begin_charging(self, car_id):
        mode = charging_info.get_mode(car_id)
        if mode == Mode.fast:
            self.fast_area.begin_charging(car_id)
        else:
            self.slow_area.begin_charging(car_id)

    def pile_damage(self, pile_id) -> List[QInfo]:
        if is_fast_pile(pile_id):
            return self.fast_area.pile_dict[pile_id].damage()
        else:
            return self.slow_area.pile_dict[pile_id].damage()

    def pile_repair(self, pile_id):
        if is_fast_pile(pile_id):
            self.fast_area.pile_dict[pile_id].repair()
            return Mode.fast
        else:
            self.slow_area.pile_dict[pile_id].repair()
            return Mode.slow

    def collect_waiting_cars_for_redispatch(self, mode: Mode) -> List[QInfo]:
        if mode == Mode.fast:
            return self.fast_area.collect_waiting_cars_for_redispatch()
        return self.slow_area.collect_waiting_cars_for_redispatch()

    def turn_off_the_pile(self, pile_id):
        if is_fast_pile(pile_id):
            self.fast_area.pile_dict[pile_id].turn_off()
        else:
            self.slow_area.pile_dict[pile_id].turn_off()

    def turn_on_the_pile(self, pile_id):
        if is_fast_pile(pile_id):
            self.fast_area.pile_dict[pile_id].turn_on()
            return Mode.fast
        else:
            self.slow_area.pile_dict[pile_id].turn_on()
            return Mode.slow

    def has_car(self, pile_id):
        if is_fast_pile(pile_id):
            return self.fast_area.pile_dict[pile_id].q_queue.get_len() > 0
        else:
            return self.slow_area.pile_dict[pile_id].q_queue.get_len() > 0

    def pop(self, mode, pile_id):
        if mode == Mode.fast:
            return self.fast_area.pile_dict[pile_id].pop_car()
        else:
            return self.slow_area.pile_dict[pile_id].pop_car()

    def remove_car_from_queue(self, car_id: str):
        mode = charging_info.get_mode(car_id)
        pile_id = charging_info.get_pile_id(car_id)
        if mode == Mode.fast:
            return self.fast_area.pile_dict[pile_id].remove_car_from_queue(car_id)
        return self.slow_area.pile_dict[pile_id].remove_car_from_queue(car_id)


class WaitingQueue(QQueue):
    def __init__(self, mode: Mode):
        super().__init__(mode, config.WaitingAreaSize)


class WaitingArea:
    def __init__(self):
        self.fast_queue = WaitingQueue(Mode.fast)
        self.slow_queue = WaitingQueue(Mode.slow)
        self.max_len = config.WaitingAreaSize

    def get_all_len(self):
        return self.fast_queue.get_len() + self.slow_queue.get_len()

    def add_car(self, q_info: QInfo) -> bool:
        """加入等候区；成功返回 True，已满返回 False"""
        if self.get_all_len() >= self.max_len:
            return False
        if q_info.mode == Mode.fast:
            if self.fast_queue.get_len() >= self.max_len:
                return False
            self.fast_queue.push(q_info)
        else:
            if self.slow_queue.get_len() >= self.max_len:
                return False
            self.slow_queue.push(q_info)
        return True

    def has_vacancy(self):
        return self.get_all_len() < self.max_len

    def has_car(self, mode):
        if mode == Mode.fast:
            return self.fast_queue.get_len() != 0
        else:
            return self.slow_queue.get_len() != 0

    def call_out(self, mode) -> QInfo:
        if mode == Mode.fast:
            return self.fast_queue.pop(0)
        else:
            return self.slow_queue.pop(0)

    def get_first(self, mode):
        if mode == Mode.fast:
            return self.fast_queue.get_first_one()
        else:
            return self.slow_queue.get_first_one()

    def get_queue_len(self, mode):
        if mode == Mode.fast:
            return self.fast_queue.get_len()
        else:
            return self.slow_queue.get_len()

    def get_car_position(self, car_id):
        mode = charging_info.get_mode(car_id)
        if mode == Mode.fast:
            return self.fast_queue.get_car_position(car_id)
        else:
            return self.slow_queue.get_car_position(car_id)

    def change_degree(self, car_id, new_degree):
        mode = charging_info.get_mode(car_id)
        position: int = self.get_car_position(car_id)
        if mode == Mode.fast:
            self.fast_queue.change_degree(position, new_degree)
        else:
            self.slow_queue.change_degree(position, new_degree)

    def cancel_waiting(self, car_id):
        mode = charging_info.get_mode(car_id)
        position: int = self.get_car_position(car_id)
        if mode == Mode.fast:
            return self.fast_queue.pop(position)
        else:
            return self.slow_queue.pop(position)


class FaultWaitingArea:
    """故障等待区：故障后待重调度车辆，不占普通等候区容量，优先于普通等候区调度。"""

    def __init__(self):
        self.fast_queue: List[QInfo] = []
        self.slow_queue: List[QInfo] = []

    def _queue(self, mode: Mode) -> List[QInfo]:
        return self.fast_queue if mode == Mode.fast else self.slow_queue

    def has_cars(self, mode) -> bool:
        mode = Mode(mode) if isinstance(mode, str) else mode
        return len(self._queue(mode)) > 0

    def is_redispatch_pending(self, mode) -> bool:
        return self.has_cars(mode)

    def add(self, mode, q_info_list: List[QInfo]):
        if not q_info_list:
            return
        mode = Mode(mode) if isinstance(mode, str) else mode
        self._queue(mode).extend(q_info_list)

    def add_one(self, mode, q_info: QInfo):
        mode = Mode(mode) if isinstance(mode, str) else mode
        self._queue(mode).append(q_info)

    def add_front(self, mode, q_info: QInfo):
        mode = Mode(mode) if isinstance(mode, str) else mode
        self._queue(mode).insert(0, q_info)

    def pop(self, mode) -> QInfo:
        mode = Mode(mode) if isinstance(mode, str) else mode
        return self._queue(mode).pop(0)

    def drain(self, mode) -> List[QInfo]:
        mode = Mode(mode) if isinstance(mode, str) else mode
        q = self._queue(mode)
        result = list(q)
        q.clear()
        return result

    def get_car_position(self, car_id: str, mode) -> int:
        mode = Mode(mode) if isinstance(mode, str) else mode
        for i, q in enumerate(self._queue(mode)):
            if q.car_id == car_id:
                return i
        raise Exception("Car not in fault waiting area")


class AllArea:
    def __init__(self):
        self.charging_area = ChargingArea()
        self.waiting_area = WaitingArea()

    def waiting_area_add_car(self, q_info: QInfo):
        self.waiting_area.add_car(q_info)

    def charging_is_vacancy(self, mode):
        is_vacancy = self.charging_area.has_vacancy(mode)
        return is_vacancy


class Dispatch:
    def __init__(self):
        self.area: AllArea = AllArea()
        self.info: ChargingInfo = charging_info
        self.q_info_factory: QInfoFactory = QInfoFactory()
        self.fault_waiting_area: FaultWaitingArea = FaultWaitingArea()
        
        if not virtual_time.is_start:
            virtual_time.start()
            print("虚拟时间已启动")

        self.check_timer = my_time.CheckTimer(virtual_time, self.info.print_all_car_info_with_fee, args=())

    def get_car_state(self, car_id):
        car_state = self.info.get_car_state(car_id)
        car_position = None
        queue_num = None
        request_time = None
        pile_id = None
        mode = None
        amount = None
        if car_state == UserState.free:
            car_state = car_state.value
        elif car_state == UserState.waiting:
            car_state = car_state.value
            car_position = self.area.waiting_area.get_car_position(car_id) + 1
            queue_num = self.info.get_queue_num(car_id)
            request_time = utils.format_datetime_s(self.info.get_request_time(car_id))
            mode = self.info.get_mode(car_id)
            amount = self.info.get_amount(car_id)
        elif car_state == UserState.end:
            car_state = car_state.value
            car_position = 1
            queue_num = self.info.get_queue_num(car_id)
            request_time = utils.format_datetime_s(self.info.get_request_time(car_id))
            pile_id = self.info.get_pile_id(car_id)
            mode = self.info.get_mode(car_id)
            amount = self.info.get_amount(car_id)
        elif car_state == UserState.fault_waiting:
            car_state = car_state.value
            mode = self.info.get_mode(car_id)
            car_position = self.fault_waiting_area.get_car_position(car_id, mode) + 1
            queue_num = self.info.get_queue_num(car_id)
            request_time = utils.format_datetime_s(self.info.get_request_time(car_id))
            amount = self.info.get_amount(car_id)
            pile_id = None
        else:
            car_state = car_state.value
            car_position = self.area.charging_area.get_your_position(car_id) + 1
            queue_num = self.info.get_queue_num(car_id)
            request_time = utils.format_datetime_s(self.info.get_request_time(car_id))
            pile_id = self.info.get_pile_id(car_id)
            mode = self.info.get_mode(car_id)
            amount = self.info.get_amount(car_id)
        pile_id = normalize_pile_id(pile_id)
        if pile_id is not None and pile_id != self.info.get_pile_id(car_id):
            self.info.set_pile_id(car_id, pile_id)
        pile_queue = self._get_pile_queue(car_id) if pile_id else []
        waiting_total = self.area.waiting_area.get_all_len()
        waiting_capacity = self.area.waiting_area.max_len
        waiting_slots = self._get_waiting_area_snapshot(car_id) if car_state == UserState.waiting.value else []
        fault_waiting_slots = (
            self._get_fault_waiting_snapshot(car_id, mode)
            if car_state == UserState.fault_waiting.value
            else []
        )
        fault_waiting_total = len(self.fault_waiting_area.fast_queue) + len(self.fault_waiting_area.slow_queue)
        req_mode = mode.value if isinstance(mode, Mode) else mode
        return {
            "code": 1,
            "message": "请求成功",
            "data": {
                "car_state": car_state,
                "car_position": car_position,
                "queue_num": queue_num,
                "request_time": request_time,
                "pile_id": pile_id,
                "pile_label": pile_id_to_label(pile_id) if pile_id else None,
                "request_mode": req_mode,
                "request_amount": amount,
                "pile_queue": pile_queue,
                "waiting_total": waiting_total,
                "waiting_capacity": waiting_capacity,
                "waiting_has_vacancy": waiting_total < waiting_capacity,
                "waiting_slots": waiting_slots,
                "fault_waiting_slots": fault_waiting_slots,
                "fault_waiting_total": fault_waiting_total,
                "fault_dispatch_pending": (
                    self.fault_waiting_area.is_redispatch_pending(Mode.fast)
                    or self.fault_waiting_area.is_redispatch_pending(Mode.slow)
                ),
            }
        }

    def _get_fault_waiting_snapshot(self, car_id, mode):
        mode = Mode(mode) if isinstance(mode, str) else mode
        queue = (
            self.fault_waiting_area.fast_queue
            if mode == Mode.fast
            else self.fault_waiting_area.slow_queue
        )
        return [
            {
                "queue_num": q.queue_num,
                "mode": q.mode.value,
                "is_self": q.car_id == car_id,
                "position": idx + 1,
            }
            for idx, q in enumerate(queue)
        ]

    def _get_pile_queue(self, car_id):
        pile_id = self.info.get_pile_id(car_id)
        if pile_id is None:
            return []
        mode = self.info.get_mode(car_id)
        if mode == Mode.fast:
            station = self.area.charging_area.fast_area.pile_dict[pile_id]
        else:
            station = self.area.charging_area.slow_area.pile_dict[pile_id]
        queue = []
        for idx, q_info in enumerate(station.q_queue.get_queue()):
            queue.append({
                "queue_num": q_info.queue_num,
                "position": idx + 1,
                "is_self": q_info.car_id == car_id,
                "is_charging": idx == 0 and station.state == PileState.using,
            })
        return queue

    def _get_waiting_area_snapshot(self, car_id=None):
        """等候区全部车位快照（快充+慢充合计不超过 N）"""
        items = []
        for q in self.area.waiting_area.fast_queue.get_queue():
            items.append({
                "queue_num": q.queue_num,
                "mode": "F",
                "is_self": q.car_id == car_id,
                "request_time": q.request_time,
            })
        for q in self.area.waiting_area.slow_queue.get_queue():
            items.append({
                "queue_num": q.queue_num,
                "mode": "T",
                "is_self": q.car_id == car_id,
                "request_time": q.request_time,
            })
        items.sort(key=lambda x: x["request_time"])
        return items

    def __mark_fault_waiting(self, mode, q_info: QInfo, front: bool = False):
        self.info.set_car_state(q_info.car_id, UserState.fault_waiting)
        self.info.set_pile_id(q_info.car_id, None)
        if front:
            self.fault_waiting_area.add_front(mode, q_info)
        else:
            self.fault_waiting_area.add_one(mode, q_info)

    def __add_car(self, q_info: QInfo, skip_waiting: bool = False, from_fault: bool = False):
        """
        添加车辆。用户请求先入等候区，再触发调度1；故障重调度跳过普通等候区。
        返回 (success, position)；失败时 position 为 None。
        """
        mode = q_info.mode
        car_id = q_info.car_id
        if skip_waiting:
            pile_id = self.area.charging_area.dispatch_for_car(mode, q_info)
            if pile_id is None:
                if from_fault:
                    self.__mark_fault_waiting(mode, q_info)
                    return True, self.fault_waiting_area.get_car_position(car_id, mode)
                if not self.area.waiting_area.add_car(q_info):
                    return False, None
                self.info.set_car_state(car_id, UserState.waiting)
                return True, self.area.waiting_area.get_car_position(car_id)
            self.__assign_car_to_pile(mode, pile_id, q_info)
            return True, self.area.charging_area.get_your_position(car_id)

        if not self.area.waiting_area.add_car(q_info):
            return False, None
        self.info.set_car_state(car_id, UserState.waiting)
        self.__try_dispatch_from_waiting(mode)
        if self.info.get_car_state(car_id) != UserState.waiting:
            return True, self.area.charging_area.get_your_position(car_id)
        return True, self.area.waiting_area.get_car_position(car_id)

    def __remove_car_from_other_piles(self, mode, car_id: str, keep_pile_id: int = None):
        """防止同一车辆被重复调度到多个充电桩队列。"""
        mode = Mode(mode) if isinstance(mode, str) else mode
        area = self.area.charging_area.fast_area if mode == Mode.fast else self.area.charging_area.slow_area
        for pid, station in area.pile_dict.items():
            if pid == keep_pile_id or station.state in (PileState.damage, PileState.off):
                continue
            try:
                pos = station.q_queue.get_car_position(car_id)
            except Exception:
                continue
            if station.state == PileState.using and pos == 0:
                continue
            station.q_queue.pop(pos)
            if station.q_queue.get_len() == 0:
                station.end_time = -1
            else:
                station._refresh_end_time()

    def __assign_car_to_pile(self, mode, pile_id, q_info: QInfo):
        self.__remove_car_from_other_piles(mode, q_info.car_id, keep_pile_id=pile_id)
        user_state = self.area.charging_area.add_car(mode, pile_id, q_info)
        self.info.set_car_state(q_info.car_id, user_state)
        self.info.set_pile_id(q_info.car_id, pile_id)
        self._auto_start_pile_first(pile_id, mode)

    def _auto_start_pile_first(self, pile_id, mode):
        """调度2：队列首位且桩空闲时自动开始充电（FIFO）"""
        mode = Mode(mode) if isinstance(mode, str) else mode
        if mode == Mode.fast:
            station = self.area.charging_area.fast_area.pile_dict[pile_id]
        else:
            station = self.area.charging_area.slow_area.pile_dict[pile_id]
        if station.q_queue.get_len() == 0 or station.state == PileState.using:
            return
        car_id = station.q_queue.get_first_one().car_id
        state = self.info.get_car_state(car_id)
        if state not in (UserState.waiting_for_charging, UserState.allow):
            return
        self.area.charging_area.begin_charging(car_id)
        admin_dao.changePileState(pile_id, PileState.using.value)
        self.info.set_car_state(car_id, UserState.charging)

    def __try_dispatch_fault_waiting(self, mode):
        """优先调度故障等待区：与同类型正常桩未充电车辆按排队号 FIFO 合并重排后安置。"""
        mode = Mode(mode) if isinstance(mode, str) else mode
        if not self.fault_waiting_area.has_cars(mode):
            return
        self._redispatch_time_order(mode)

    def __try_dispatch_from_waiting(self, mode):
        """
        调度1 叫号：从普通等候区取车进入充电区（第三优先级）。
        故障等待区有待安置车辆时暂停普通叫号。
        """
        mode = Mode(mode) if isinstance(mode, str) else mode
        if self.fault_waiting_area.is_redispatch_pending(mode):
            return
        while self.area.charging_area.has_vacancy(mode):
            if not self.area.waiting_area.has_car(mode):
                break
            q_info = self.area.waiting_area.call_out(mode)
            pile_id = self.area.charging_area.dispatch_for_car(mode, q_info)
            if pile_id is None:
                self.area.waiting_area.add_car(q_info)
                self.info.set_car_state(q_info.car_id, UserState.waiting)
                break
            self.__assign_car_to_pile(mode, pile_id, q_info)

    def _has_unstarted_on_other_piles(self, mode, exclude_pile_id: int = None) -> bool:
        """同类型其它正常桩是否尚有尚未开始充电的排队车辆（不含队首正在充电者）。"""
        mode = Mode(mode) if isinstance(mode, str) else mode
        area = self.area.charging_area.fast_area if mode == Mode.fast else self.area.charging_area.slow_area
        for pid, station in area.pile_dict.items():
            if pid == exclude_pile_id or station.state in (PileState.damage, PileState.off):
                continue
            if station.state == PileState.using and station.q_queue.get_len() > 1:
                return True
            if station.state == PileState.free and station.q_queue.get_len() > 0:
                return True
        return False

    def _redispatch_time_order(self, mode, extra_cars: List[QInfo] = None):
        """(b)(c) 合并故障等待区 + 同类型正常桩未充电车辆，按排队号 FIFO 重排后安置。"""
        mode = Mode(mode) if isinstance(mode, str) else mode
        cars = self.fault_waiting_area.drain(mode)
        if extra_cars:
            cars.extend(extra_cars)
        for q_info in self.area.charging_area.collect_waiting_cars_for_redispatch(mode):
            self.info.set_pile_id(q_info.car_id, None)
            cars.append(q_info)
        cars.sort(key=queue_num_sort_key)
        remaining: List[QInfo] = []
        for q_info in cars:
            pile_id = self.area.charging_area.dispatch_for_car(mode, q_info)
            if pile_id is None:
                remaining.append(q_info)
                continue
            self.__assign_car_to_pile(mode, pile_id, q_info)
        if remaining:
            self.fault_waiting_area.add(mode, remaining)
            for q_info in remaining:
                self.info.set_car_state(q_info.car_id, UserState.fault_waiting)
                self.info.set_pile_id(q_info.car_id, None)

    def new_car_come(self, user_id, car_id, mode, degree):
        online_users.go_online(int(user_id))
        check = user_dao.validate_charge_amount(car_id, degree)
        if check['code'] != 1:
            return check
        # 把mode从字符串转换成枚举类型
        mode = Mode(mode)
        if self.info.get_car_state(car_id) != UserState.free:
            return {"code": 0, "message": "用户当前状态不空闲，不允许提交充电请求"}
        # 先查看等候区是否有空位
        if not self.area.waiting_area.has_vacancy():
            return {"code": 0, "message": "等候区已满，请稍后再试"}
        q_info = self.q_info_factory.manufacture_q_info(mode=mode, user_id=user_id, car_id=car_id, degree=degree)
        ok, car_position = self.__add_car(q_info)
        if not ok:
            self.info.del_car(car_id)
            return {"code": 0, "message": "等候区已满，请稍后再试"}
        return {
            "code": 1,
            "message": "请求成功",
            "data": {
                "car_position": car_position + 1,
                "car_state": self.info.get_car_state(car_id).value,
                "queue_num": self.info.get_queue_num(car_id),
                "request_time": utils.format_datetime_s(self.info.get_request_time(car_id)),
            }
        }

    def __call_out(self, pile_id, mode):
        """充电桩空出队列位后，先安置故障等待车辆，再恢复普通叫号。"""
        mode = Mode(mode) if isinstance(mode, str) else mode
        self.__try_dispatch_fault_waiting(mode)
        self.__try_dispatch_from_waiting(mode)

    def a_car_finish(self, pile_id, mode, car_id):
        # 把mode从字符串转换成枚举类型
        mode = Mode(mode)
        # 由充电桩发起
        print("a car finish", car_id, pile_id, mode)
        # 改变用户状态
        self.info.set_car_state(car_id, UserState.end)
        # 调用充电桩的自动结束充电接口
        self.area.charging_area.end_charging(car_id)
        # 叫号
        self.__call_out(pile_id, mode)
        # 改变充电桩的累计数据
        bill_ls = self.info.get_bill_id(car_id)
        # 由于新线程不能使用原有的数据库连接，所以需要重新获取
        conn = sqlite3.connect('SoftwareEngineering.db')
        c = conn.cursor()
        data = bill.get_bill(bill_ls, conn, c)
        admin_dao.updatePileReport(pile_id=self.info.get_pile_id(car_id),
                                   chargeTime=data["charge_duration"],
                                   capacity=data['charge_amount'],
                                   chargeFee=data['total_charge_fee'],
                                   serviceFee=data['total_service_fee'],
                                   conn=conn, c=c)

    def _bill_payload(self, car_id):
        bill_ls = self.info.get_bill_id(car_id)
        if not bill_ls:
            return {}
        data = bill.get_bill(bill_ls)
        data['bill_id'] = bill_ls
        return data

    def user_terminate(self, car_id, requeue: bool = False):  # 和取消充电合并
        state = self.info.get_car_state(car_id)
        if state == UserState.end:
            return {"code": 0, "message": "充电已结束"}
        if state == UserState.charging:
            # 中途结束：按截止当前时刻的实际充电量/时长结算（见 ChargingStation.__finalize_bill）
            self.area.charging_area.end_charging(car_id)
            bill_data = self._bill_payload(car_id)
            if bill_data:
                admin_dao.updatePileReport(
                    pile_id=self.info.get_pile_id(car_id),
                    chargeTime=bill_data["charge_duration"],
                    capacity=bill_data['charge_amount'],
                    chargeFee=bill_data['total_charge_fee'],
                    serviceFee=bill_data['total_service_fee'],
                )
            self.info.set_car_state(car_id, UserState.end)
            pile_id = self.info.get_pile_id(car_id)
            mode = self.info.get_mode(car_id)
            self.__call_out(pile_id, mode)
            admin_dao.changePileState(pile_id, PileState.free.value)
            return {
                "code": 1,
                "message": "充电已结束，费用按实际已充电量结算",
                "data": {"car_state": UserState.end.value, **bill_data},
            }
        if state in (UserState.waiting_for_charging, UserState.allow):
            pile_id = self.info.get_pile_id(car_id)
            mode = self.info.get_mode(car_id)
            if requeue and not self.area.waiting_area.has_vacancy():
                return {"code": 0, "message": "等候区已满，无法重新排队"}
            q_info = self.area.charging_area.remove_car_from_queue(car_id)
            self.__call_out(pile_id, mode)
            if q_info is None:
                # 正在充电时被取消：账单已在 remove_car_from_queue 中按实际用量结算，须缴费
                bill_data = self._bill_payload(car_id)
                if bill_data:
                    self.info.set_car_state(car_id, UserState.end)
                    return {
                        "code": 1,
                        "message": "充电已结束，费用按实际已充电量结算",
                        "data": {"car_state": UserState.end.value, **bill_data},
                    }
                self.info.del_car(car_id)
                return {"code": 1, "message": "已取消充电", "data": {"car_state": UserState.free.value}}
            if requeue:
                q_info.queue_num = self.q_info_factory.give_a_number(mode)
                q_info.request_time = virtual_time.get_current_time()
                self.info.set_queue_num(car_id, q_info.queue_num)
                self.info.set_request_time(car_id, q_info.request_time)
                self.info.set_pile_id(car_id, None)
                self.area.waiting_area.add_car(q_info)
                self.info.set_car_state(car_id, UserState.waiting)
                self.__try_dispatch_from_waiting(mode)
                car_state = self.info.get_car_state(car_id)
                position = (
                    self.area.waiting_area.get_car_position(car_id)
                    if car_state == UserState.waiting
                    else self.area.charging_area.get_your_position(car_id)
                )
                return {
                    "code": 1,
                    "message": "已取消并重新进入等候区",
                    "data": {
                        "car_state": car_state.value,
                        "queue_num": self.info.get_queue_num(car_id),
                        "car_position": position + 1,
                    },
                }
            self.info.del_car(car_id)
            return {"code": 1, "message": "成功取消充电", "data": {"car_state": UserState.free.value}}
        if state == UserState.waiting:
            self.area.waiting_area.cancel_waiting(car_id)
            self.info.del_car(car_id)
            return {"code": 1, "message": "成功取消充电", "data": {"car_state": UserState.free.value}}
        return {"code": 0, "message": "用户处于空闲状态，无法取消充电"}

    def change_degree(self, car_id, degree):
        check = user_dao.validate_charge_amount(car_id, degree)
        if check['code'] != 1:
            return check
        state = self.info.get_car_state(car_id)
        if state != UserState.waiting:
            return {"code": 0, "message": "仅等候区可修改充电量；充电区请取消后重新排队"}
        queue_num = self.info.get_queue_num(car_id)
        self.area.waiting_area.change_degree(car_id, degree)
        self.info.set_amount(car_id, degree)
        return {
            "code": 1,
            "message": "修改充电量成功，排队号不变",
            "data": {
                "queue_num": queue_num,
                "request_amount": degree,
                "car_state": UserState.waiting.value,
            },
        }

    def change_mode(self, car_id, mode):
        mode = Mode(mode)
        state = self.info.get_car_state(car_id)
        if state != UserState.waiting:
            return {"code": 0, "message": "仅等候区可修改充电模式；充电区请取消后重新排队"}
        old_mode = self.info.get_mode(car_id)
        if old_mode == mode:
            return {"code": 0, "message": "充电模式没有改变"}
        q_info = self.area.waiting_area.cancel_waiting(car_id)
        q_info.mode = mode
        speed = config.FastChargingPower if mode == Mode.fast else config.SlowChargingPower
        q_info.during = (q_info.degree / speed) * 3600
        q_info.queue_num = self.q_info_factory.give_a_number(mode)
        q_info.request_time = virtual_time.get_current_time()
        self.info.set_mode(car_id, mode)
        self.info.set_queue_num(car_id, q_info.queue_num)
        self.info.set_request_time(car_id, q_info.request_time)
        self.info.set_pile_id(car_id, None)
        if not self.area.waiting_area.add_car(q_info):
            q_info.mode = old_mode
            self.area.waiting_area.add_car(q_info)
            self.info.set_mode(car_id, old_mode)
            return {"code": 0, "message": "等候区已满，无法修改充电模式"}
        self.info.set_car_state(car_id, UserState.waiting)
        self.__try_dispatch_from_waiting(mode)
        car_state = self.info.get_car_state(car_id)
        if car_state == UserState.waiting:
            position = self.area.waiting_area.get_car_position(car_id)
        else:
            position = self.area.charging_area.get_your_position(car_id)
        return {
            "code": 1,
            "message": "修改充电模式成功，已重新排队",
            "data": {
                "car_position": position + 1,
                "car_state": car_state.value,
                "queue_num": self.info.get_queue_num(car_id),
                "request_time": utils.format_datetime_s(self.info.get_request_time(car_id)),
                "request_mode": mode.value,
            },
        }

    def begin_charging(self, car_id):
        state = self.info.get_car_state(car_id)
        if state == UserState.charging:
            return {"code": 1, "message": "请求成功"}
        if state not in (UserState.allow, UserState.waiting_for_charging):
            return {"code": 0, "message": "用户状态不允许开始充电"}
        pile_id = self.info.get_pile_id(car_id)
        mode = self.info.get_mode(car_id)
        self._auto_start_pile_first(pile_id, mode)
        if self.info.get_car_state(car_id) == UserState.charging:
            return {"code": 1, "message": "请求成功"}
        return {"code": 0, "message": "尚未轮到您充电"}

    def get_the_bill(self, car_id):
        state = self.info.get_car_state(car_id)
        if state != UserState.end and state != UserState.charging:
            return {"code": 0, "message": "用户不处于结束充电状态或充电状态"}
        bill_ls = self.info.get_bill_id(car_id)
        data = bill.get_bill(bill_ls)
        if state == UserState.charging:
            start_time = bill.get_start_time(bill_ls)
            end_time = virtual_time.get_current_time()
            charge_duration = max(0.0, end_time - start_time)
            power = config.FastChargingPower if self.info.get_mode(car_id) == Mode.fast else config.SlowChargingPower
            charge_amount = round(charge_duration * power / 3600, 2)
            request_amount = self.info.get_amount(car_id)
            if request_amount is not None:
                charge_amount = min(charge_amount, request_amount)
            charge_fee, service_fee = utils.calculate_bill(start_time, charge_duration, power)
            # 充电中持续写入数据库，避免后端异常终止后详单永久为 0
            bill.update_bill(bill_ls, charge_fee, service_fee, end_time, charge_duration, charge_amount)
            data = bill.get_bill(bill_ls)
        return {"code": 1, "message": "查询成功", "data": data}

    def reconcile_bill(self, bill_ls: str, car_id: str, end_time: str):
        """后端异常终止后，用客户端缓存的停止时间补算未结算详单。"""
        try:
            data = bill.get_bill(bill_ls)
        except Exception:
            return {"code": 0, "message": "账单不存在"}
        if data['car_id'] != car_id:
            return {"code": 0, "message": "账单不属于当前用户"}
        if not bill.is_unsettled_bill(data):
            return {"code": 1, "message": "账单已结算", "data": data}
        try:
            end_ts = utils.parse_datetime_s(end_time)
        except ValueError:
            return {"code": 0, "message": "停止时间格式无效"}
        request_amount = None
        try:
            request_amount = self.info.get_amount(car_id)
        except Exception:
            pass
        ok, result = bill.settle_bill(bill_ls, end_ts, request_amount)
        if not ok:
            return {"code": 0, "message": result}
        return {"code": 1, "message": "补算成功", "data": result}

    def get_detail_bill(self, bill_ls: str):
        try:
            data = bill.get_bill(bill_ls)
        except Exception:
            return {"code": 0, "message": "账单不存在"}
        return {"code": 1, "message": "查询成功", "data": data}

    def get_total_bill_list(self, car_id: str, bill_date: Optional[str] = None):
        return bill.get_all_bill(car_id, bill_date)

    def pay_the_bill(self, bill_ls, end_time: Optional[str] = None):
        car_id = bill.get_car_id(bill_ls)
        state = self.info.get_car_state(car_id)
        if state != UserState.end and state != UserState.free:
            return {"code": 0, "message": "用户不处于结束充电状态或空闲状态"}
        bill_data = bill.get_bill(bill_ls)
        if bill.is_unsettled_bill(bill_data):
            if end_time:
                recon = self.reconcile_bill(bill_ls, car_id, end_time)
                if recon['code'] != 1:
                    return recon
                bill_data = recon['data']
            else:
                return {"code": 0, "message": "详单费用未结算，请先刷新详单列表后再支付"}
        if bill_data.get('total_fee', 0) <= 0 and bill_data.get('start_time') != bill_data.get('end_time'):
            return {"code": 0, "message": "详单费用异常，请刷新后再支付"}
        ok, info = bill.pay_the_bill(bill_ls)
        if not ok:
            return {"code": 0, "message": info}
        bill_data = bill.get_bill(bill_ls)
        if bill_data and bill_data.get('charge_amount'):
            user_dao.add_charge_to_remaining(car_id, bill_data['charge_amount'])
        if state == UserState.end:
            self.info.del_car(car_id)
        profile = user_dao.get_battery_info(car_id)
        return {
            "code": 1,
            "message": "支付成功",
            "data": {"remaining": profile['remaining'] if profile else None},
        }

    def pile_damage(self, pile_id):
        total_pile_id = get_fast_pile_ids() + get_slow_pile_ids()
        for pile in total_pile_id:
            state = admin_dao.get_pile_state(pile)
            if state == PileState.damage.value:
                return {"code": 0, "message": "已经有充电桩损坏，只考虑单一充电桩损坏的情况"}
        waiting_cars = self.area.charging_area.pile_damage(pile_id)
        admin_dao.changePileState(pile_id, PileState.damage.value)
        mode = Mode.fast if is_fast_pile(pile_id) else Mode.slow
        for q_info in waiting_cars:
            self.info.set_pile_id(q_info.car_id, None)
        if waiting_cars:
            self.fault_waiting_area.add(mode, waiting_cars)
            for q_info in waiting_cars:
                self.info.set_car_state(q_info.car_id, UserState.fault_waiting)
        # 故障后：故障等待区 + 同类型正常桩未充电车辆，按排队号 FIFO 合并重排
        self._redispatch_time_order(mode)
        return {"code": 1, "message": "请求成功"}

    def pile_repair(self, pile_id):
        """
        故障恢复 (c)：
        - 若同类型其它桩尚有未充电排队车，或故障等待区仍有车 → 暂停等候区叫号，FIFO 重排；
        - 重排完成后（且故障等待区已空）→ 恢复普通等候区叫号。
        """
        mode = self.area.charging_area.pile_repair(pile_id)
        admin_dao.changePileState(pile_id, PileState.free.value)
        if (
            self._has_unstarted_on_other_piles(mode, exclude_pile_id=pile_id)
            or self.fault_waiting_area.has_cars(mode)
        ):
            self._redispatch_time_order(mode)
        self.__try_dispatch_from_waiting(mode)
        return {"code": 1, "message": "请求成功"}

    def get_all_queue_state(self):
        return self.info.get_all_car_info()

    def _build_pile_overview(self, station: ChargingStation):
        cars = []
        for idx, q_info in enumerate(station.q_queue.get_queue()):
            cars.append({
                "car_id": q_info.car_id,
                "user_id": q_info.user_id,
                "queue_num": q_info.queue_num,
                "request_amount": q_info.degree,
                "position": idx + 1,
                "is_charging": idx == 0 and station.state == PileState.using,
            })
        pile_report = admin_dao.getPileState(station.pile_id) or {}
        return {
            "pile_id": station.pile_id,
            "mode": station.mode.value,
            "state": station.state.value,
            "power": station.power,
            "max_slots": station.q_queue.max_len,
            "cars": cars,
            "total_charge_num": pile_report.get("totalChargeNum", 0),
            "total_charge_time": pile_report.get("totalChargeTime", 0),
            "total_capacity": pile_report.get("totalCapacity", 0),
        }

    def _build_waiting_overview(self, queue: WaitingQueue):
        return self._build_qinfo_list_overview(queue.get_queue())

    def _build_qinfo_list_overview(self, q_info_list: List[QInfo]):
        cars = []
        for idx, q_info in enumerate(q_info_list):
            cars.append({
                "car_id": q_info.car_id,
                "user_id": q_info.user_id,
                "queue_num": q_info.queue_num,
                "request_amount": q_info.degree,
                "position": idx + 1,
                "wait_time": round((virtual_time.get_current_time() - q_info.request_time) / 3600, 2),
            })
        return cars

    def get_station_overview(self):
        fast_piles = [
            self._build_pile_overview(station)
            for station in self.area.charging_area.fast_area.pile_dict.values()
        ]
        slow_piles = [
            self._build_pile_overview(station)
            for station in self.area.charging_area.slow_area.pile_dict.values()
        ]
        return {
            "code": 1,
            "message": "查询成功",
            "data": {
                "system_time": virtual_time.get_current_datetime(),
                "fast_pile_count": config.FastChargingPileNum,
                "slow_pile_count": config.TrickleChargingPileNum,
                "waiting_capacity": config.WaitingAreaSize,
                "queue_slot_len": config.ChargingQueueLen,
                "fast_piles": sorted(fast_piles, key=lambda p: p["pile_id"]),
                "slow_piles": sorted(slow_piles, key=lambda p: p["pile_id"]),
                "waiting_fast": self._build_waiting_overview(self.area.waiting_area.fast_queue),
                "waiting_slow": self._build_waiting_overview(self.area.waiting_area.slow_queue),
                "fault_waiting_fast": self._build_qinfo_list_overview(self.fault_waiting_area.fast_queue),
                "fault_waiting_slow": self._build_qinfo_list_overview(self.fault_waiting_area.slow_queue),
                "fault_dispatch_mode": config.FaultDispatchMode,
                "state_list": self.get_all_queue_state(),
            },
        }

    def update_waiting_area_size(self, size: int):
        if size < 1:
            return {"code": 0, "message": "等候区容量至少为 1"}
        current = self.area.waiting_area.get_all_len()
        if size < current:
            return {"code": 0, "message": f"当前等候区已有 {current} 辆车，容量不能小于 {current}"}
        config.WaitingAreaSize = size
        waiting_area = self.area.waiting_area
        waiting_area.max_len = size
        waiting_area.fast_queue.max_len = size
        waiting_area.slow_queue.max_len = size
        return {"code": 1, "message": "等候区容量已更新", "data": {"waiting_area_size": size}}

    def update_charging_queue_len(self, length: int):
        if length < 1:
            return {"code": 0, "message": "队列长度至少为 1"}
        max_used = 0
        for area in (self.area.charging_area.fast_area, self.area.charging_area.slow_area):
            for station in area.pile_dict.values():
                max_used = max(max_used, station.q_queue.get_len())
        if length < max_used:
            return {"code": 0, "message": f"某充电桩队列已有 {max_used} 辆车，长度不能小于 {max_used}"}
        config.ChargingQueueLen = length
        for area in (self.area.charging_area.fast_area, self.area.charging_area.slow_area):
            for station in area.pile_dict.values():
                station.q_queue.max_len = length
        return {"code": 1, "message": "充电队列长度已更新", "data": {"charging_queue_len": length}}

    def turn_off_the_pile(self, pile_id):
        state = PileState(admin_dao.get_pile_state(pile_id))
        if state == PileState.free and not self.area.charging_area.has_car(pile_id):
            if admin_dao.changePileState(pile_id, '关闭') == 0:
                return {"code": 0, "message": "充电桩关闭失败"}
            self.area.charging_area.turn_off_the_pile(pile_id)
            return {"code": 1, "message": "请求成功"}
        else:
            return {"code": 0, "message": "充电桩不处于空闲状态，或车辆队伍中存在车辆，无法关闭"}

    def turn_on_the_pile(self, pile_id):
        state = PileState(admin_dao.get_pile_state(pile_id))
        if state == PileState.off:
            if admin_dao.changePileState(pile_id, '空闲') == 0:
                return {"code": 0, "message": "充电桩开启失败"}
            mode = self.area.charging_area.turn_on_the_pile(pile_id)
            self.__try_dispatch_fault_waiting(mode)
            self.__try_dispatch_from_waiting(mode)
            return {"code": 1, "message": "请求成功"}
        else:
            return {"code": 0, "message": "充电桩不处于关闭状态，无法开启"}

    def change_capacity(self, car_id, capacity):
        state = self.info.get_car_state(car_id)
        if state != UserState.free:
            return {"code": 0, "message": "车辆不处于空闲状态，无法修改电车总电量"}
        return user_dao.change_capacity(car_id, capacity)

    def change_remaining(self, car_id, remaining):
        state = self.info.get_car_state(car_id)
        if state != UserState.free:
            return {"code": 0, "message": "车辆不处于空闲状态，无法修改剩余电量"}
        return user_dao.change_remaining(car_id, remaining)


dispatching = Dispatch()

