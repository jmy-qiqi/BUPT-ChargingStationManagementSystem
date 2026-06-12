from app.dao.connection import my_connect


# conn = sqlite3.connect('SoftwareEngineering.db')
# print("数据库打开成功")
# c = conn.cursor()
# conn.close()


"""创建表"""
def create_table():
    # 检查表是否存在
    cursor = my_connect.c.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name='user'")
    for row in cursor:
        if row[0] == 1:
            print("数据表user已存在")
            return
    my_connect.c.execute('''CREATE TABLE user
               (user_id             Integer PRIMARY KEY autoincrement,
               user_name           TEXT     NOT NULL,
               hash_password       TEXT     NOT NULL,
               car_id             TEXT     NOT NULL,
               capacity            REAL       NOT NULL);''')
    print("数据表创建成功")
    my_connect.conn.commit()

#
# c.execute('''CREATE TABLE user
#        (user_id             Integer PRIMARY KEY autoincrement,
#        user_name           TEXT     NOT NULL,
#        hash_password       TEXT     NOT NULL,
#        car_id             TEXT     NOT NULL,
#        capacity            REAL       NOT NULL);''')
# print("数据表创建成功")
# conn.commit()
# conn.close()

# c.execute('''DROP TABLE user;''')
# print("数据表修改成功")
# conn.commit()
# conn.close()

def default_remaining(capacity: float) -> float:
    return 0.0


def _user_row_to_dict(row):
    return {
        'user_id': row[0],
        'user_name': row[1],
        'car_id': row[2],
        'car_capacity': row[3],
        'remaining': row[4] if len(row) > 4 else 0.0,
    }


def get_user_by_id(user_id: int):
    cursor = my_connect.c.execute(
        'SELECT user_id, user_name, car_id, capacity, remaining FROM user WHERE user_id = ?',
        (user_id,),
    )
    row = cursor.fetchone()
    if not row:
        return None
    return _user_row_to_dict(row)


def get_battery_info(car_id: str):
    cursor = my_connect.c.execute(
        'SELECT capacity, remaining FROM user WHERE car_id = ?', (car_id,)
    )
    row = cursor.fetchone()
    if not row:
        return None
    return {'capacity': row[0], 'remaining': row[1]}


def validate_charge_amount(car_id: str, request_amount: float):
    info = get_battery_info(car_id)
    if not info:
        return {'code': 0, 'message': '车辆不存在'}
    capacity, remaining = info['capacity'], info['remaining']
    max_charge = round(capacity - remaining, 2)
    if request_amount <= 0:
        return {'code': 0, 'message': '充电量必须大于 0 度'}
    if request_amount > max_charge + 1e-6:
        return {
            'code': 0,
            'message': f'充电后电量不能超过总容量（当前剩余 {remaining} 度，最多可充 {max_charge} 度）',
        }
    return {'code': 1, 'message': '校验通过', 'data': {'max_charge': max_charge}}


def login(user_name: str, hash_password: str):
    # 查看用户名对应的hashed密码
    cursor = my_connect.c.execute(f"select * from user where user_name = '{user_name}'")
    # conn.close()
    for row in cursor:
        if hash_password == row[2]:
            return {
                "code": 1,
                "message": "登录成功",
                "data": {
                    "user_id": row[0],
                    "user_name": row[1],
                    "token": None,
                    "car_id": row[3],
                    "car_capacity": row[4],
                    "remaining": row[5] if len(row) > 5 else 0.0,
                }
            }
        else:
            return {
                "code": 0,
                "message": "密码不正确"
            }
    return {
        "code": 0,
        "message": "用户未注册"
    }


def logon(user_name: str, hash_password: str, car_id: str, capacity: float) -> dict:
    # 查看用户名和车辆ID是否有重复

    cursor = my_connect.c.execute(f"select * from user where user_name = '{user_name}'")
    for row in cursor:
        print(row)
        print("用户名重复")
        return {
            "code": 0,
            "message": "用户名重复"
        }
    cursor = my_connect.c.execute(f"select * from user where car_id = '{car_id}'")
    for row in cursor:
        print("车牌号重复")
        return {
            "code": 0,
            "message": "车牌号重复"
        }
    remaining = default_remaining(capacity)
    my_connect.c.execute(
        'INSERT INTO user (user_name, hash_password, car_id, capacity, remaining) VALUES (?, ?, ?, ?, ?)',
        (user_name, hash_password, car_id, capacity, remaining),
    )
    print("数据表插入成功")
    my_connect.conn.commit()
    user_id = 0
    cursor = my_connect.c.execute(f"select user_id from user where user_name = '{user_name}'")
    for row in cursor:
        user_id = row[0]
    return {
        "code": 1,
        "message": "注册成功",
        "data": {
            "user_id": user_id,
            "user_name": user_name,
            "token": None,
            "car_id": car_id,
            "car_capacity": capacity,
            "remaining": remaining,
        }
    }


def get_car_info(car_id: str):
    """返回user_id, capacity"""
    cursor = my_connect.c.execute(f"select user_id, capacity from user where car_id = '{car_id}'")
    for row in cursor:
        return row[0], row[1]
    raise Exception("No such car_id")


def change_capacity(car_id: str, capacity: float):
    info = get_battery_info(car_id)
    if not info:
        return {"code": 0, "message": "车辆不存在"}
    remaining = min(info['remaining'], capacity)
    my_connect.c.execute(
        'UPDATE user SET capacity = ?, remaining = ? WHERE car_id = ?',
        (capacity, remaining, car_id),
    )
    my_connect.conn.commit()
    return {
        "code": 1,
        "message": "修改成功",
        "data": {"car_capacity": capacity, "remaining": remaining},
    }


def change_remaining(car_id: str, remaining: float):
    info = get_battery_info(car_id)
    if not info:
        return {"code": 0, "message": "车辆不存在"}
    if remaining < 0 or remaining > info['capacity']:
        return {"code": 0, "message": f"剩余电量须在 0 ~ {info['capacity']} 度之间"}
    my_connect.c.execute(
        'UPDATE user SET remaining = ? WHERE car_id = ?', (remaining, car_id)
    )
    my_connect.conn.commit()
    return {"code": 1, "message": "修改成功", "data": {"remaining": remaining}}


def add_charge_to_remaining(car_id: str, charge_amount: float):
    info = get_battery_info(car_id)
    if not info:
        return
    new_remaining = min(info['capacity'], info['remaining'] + charge_amount)
    my_connect.c.execute(
        'UPDATE user SET remaining = ? WHERE car_id = ?', (new_remaining, car_id)
    )
    my_connect.conn.commit()


def get_all_users():
    cursor = my_connect.c.execute(
        "SELECT user_id, user_name, car_id, capacity, remaining FROM user ORDER BY user_id"
    )
    return [_user_row_to_dict(row) for row in cursor]


def update_user(
    user_id: int,
    user_name: str = None,
    car_id: str = None,
    capacity: float = None,
    remaining: float = None,
):
    cursor = my_connect.c.execute(
        'SELECT user_id, user_name, car_id FROM user WHERE user_id = ?', (user_id,)
    )
    row = cursor.fetchone()
    if not row:
        return {"code": 0, "message": "用户不存在"}
    old_user_name, old_car_id = row[1], row[2]

    if user_name is not None:
        cursor = my_connect.c.execute(
            'SELECT user_id FROM user WHERE user_name = ? AND user_id != ?',
            (user_name, user_id),
        )
        if cursor.fetchone():
            return {"code": 0, "message": "用户名已存在"}
        my_connect.c.execute(
            'UPDATE user SET user_name = ? WHERE user_id = ?', (user_name, user_id)
        )

    if car_id is not None and car_id != old_car_id:
        cursor = my_connect.c.execute(
            'SELECT user_id FROM user WHERE car_id = ? AND user_id != ?',
            (car_id, user_id),
        )
        if cursor.fetchone():
            return {"code": 0, "message": "车牌号已存在"}
        my_connect.c.execute(
            'UPDATE user SET car_id = ? WHERE user_id = ?', (car_id, user_id)
        )
        my_connect.c.execute(
            'UPDATE bill SET car_id = ? WHERE car_id = ?', (car_id, old_car_id)
        )

    if capacity is not None:
        my_connect.c.execute(
            'UPDATE user SET capacity = ? WHERE user_id = ?', (capacity, user_id)
        )
        cursor = my_connect.c.execute(
            'SELECT remaining, capacity FROM user WHERE user_id = ?', (user_id,)
        )
        rem, cap = cursor.fetchone()
        if rem > cap:
            my_connect.c.execute(
                'UPDATE user SET remaining = ? WHERE user_id = ?', (cap, user_id)
            )

    if remaining is not None:
        cursor = my_connect.c.execute(
            'SELECT capacity FROM user WHERE user_id = ?', (user_id,)
        )
        cap = cursor.fetchone()[0]
        if remaining < 0 or remaining > cap:
            return {"code": 0, "message": f"剩余电量须在 0 ~ {cap} 度之间"}
        my_connect.c.execute(
            'UPDATE user SET remaining = ? WHERE user_id = ?', (remaining, user_id)
        )

    my_connect.conn.commit()
    cursor = my_connect.c.execute(
        'SELECT user_id, user_name, car_id, capacity, remaining FROM user WHERE user_id = ?',
        (user_id,),
    )
    row = cursor.fetchone()
    data = _user_row_to_dict(row)
    return {"code": 1, "message": "更新成功", "data": data}


def reset_password(user_id: int, hash_password: str):
    cursor = my_connect.c.execute(f"SELECT user_id FROM user WHERE user_id = {user_id}")
    if not cursor.fetchone():
        return {"code": 0, "message": "用户不存在"}
    my_connect.c.execute(
        "UPDATE user SET hash_password = ? WHERE user_id = ?",
        (hash_password, user_id),
    )
    my_connect.conn.commit()
    return {"code": 1, "message": "密码重置成功"}


def delete_user(user_id: int):
    cursor = my_connect.c.execute(
        'SELECT user_id, car_id FROM user WHERE user_id = ?', (user_id,)
    )
    row = cursor.fetchone()
    if not row:
        return {"code": 0, "message": "用户不存在"}
    car_id = row[1]
    my_connect.c.execute('DELETE FROM bill WHERE car_id = ?', (car_id,))
    my_connect.c.execute('DELETE FROM user WHERE user_id = ?', (user_id,))
    my_connect.conn.commit()
    return {"code": 1, "message": "删除成功"}
