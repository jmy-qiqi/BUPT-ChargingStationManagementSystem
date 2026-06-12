"""初始化用户表数据，用户名均为 11 位手机号，默认密码 1234。"""
import hashlib
import re

from app.dao.connection import my_connect
from app.dao.user import default_remaining

PHONE_PATTERN = re.compile(r'^\d{11}$')
DEFAULT_PASSWORD = '1234'

# (user_name, car_id, capacity)
INITIAL_USERS = [
    ('18511890126', '京JG2431', 60.0),
    ('13911010126', '京AB2431', 45.0),
    ('15109508047', '宁AZB599', 45.0),
    ('15306951635', '京AB1234', 45.0),
    ('18810170746', '京AA0746', 39.0),
    ('13910054320', '京AB4320', 57.3),
    ('12345678901', '京A12345H', 39.5),
    ('13995184127', '宁AAS123', 45.0),
    ('13009586299', '宁AAS234', 49.8),
    ('12312341234', '宁ASDF123', 45.0),
    ('19801313505', '京NK0001', 45.0),
    ('13661246519', '京NK0002', 45.0),
    ('13661465179', '京NK0003', 97.6),
    ('19801313504', '京NK0004', 45.0),
    ('19801313500', '京NK0005', 89.6),
    ('19801313520', '京NK0020', 45.0),
    ('19801313530', '京NK0030', 45.0),
    ('19801313540', '京NK0040', 45.0),
    ('19801313550', '京NK0050', 45.0),
    ('19801313560', '京NK0060', 45.0),
    ('13661246510', '京NB0001', 45.0),
    ('19801313555', '京NK0555', 15.9),
    ('19801313900', '京NK0900', 45.0),
    ('19801313999', '京NK3999', 45.0),
    ('17303688807', '黑A 123456', 76.2),
    ('17303688806', '黑A2222', 62.4),
    ('17303688805', '黑A3333', 45.0),
    ('17303688804', '黑A4444', 45.0),
    ('17303688803', '黑A1111', 73.1),
    ('13386356304', '京A8866', 100.0),
]

# 已剔除的近似重复账号（录入笔误），关联车牌账单一并清理
REMOVED_USER_NAMES = ('13368356304', '19801319999')
REMOVED_CAR_IDS = ('002', 'houjian0520', '001', '京A：8888', 'yjj001', '京A8888', '京NK9999')


def init_users():
    for user_name, car_id, _ in INITIAL_USERS:
        if not PHONE_PATTERN.match(user_name):
            raise ValueError(f'用户名必须为 11 位手机号: {user_name}')

    psw = hashlib.md5(DEFAULT_PASSWORD.encode('utf-8')).hexdigest()
    my_connect.c.execute('DELETE FROM user')
    # 重置自增主键，确保 user_id 从 1 开始
    my_connect.c.execute("DELETE FROM sqlite_sequence WHERE name='user'")
    for user_name, car_id, capacity in INITIAL_USERS:
        my_connect.c.execute(
            'INSERT INTO user (user_name, hash_password, car_id, capacity, remaining) VALUES (?, ?, ?, ?, ?)',
            (user_name, psw, car_id, capacity, default_remaining(capacity)),
        )

    if REMOVED_USER_NAMES:
        ph = ','.join('?' * len(REMOVED_USER_NAMES))
        my_connect.c.execute(f'DELETE FROM user WHERE user_name IN ({ph})', REMOVED_USER_NAMES)
    placeholders = ','.join('?' * len(REMOVED_CAR_IDS))
    my_connect.c.execute(f'DELETE FROM bill WHERE car_id IN ({placeholders})', REMOVED_CAR_IDS)

    my_connect.conn.commit()
    print(f'已初始化 {len(INITIAL_USERS)} 个用户（默认密码 {DEFAULT_PASSWORD}）')


if __name__ == '__main__':
    init_users()
