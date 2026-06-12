"""重整 user 表并修复 bill / pile_report 等关联数据。

用法：cd fastapi && python3 -m app.reorganize_database
"""
import hashlib
import re

from app.dao.connection import my_connect
from app.migrate_database import migrate_database
from app.dao.user import default_remaining
from app.seed_users import (
    INITIAL_USERS, REMOVED_CAR_IDS, REMOVED_USER_NAMES, PHONE_PATTERN, DEFAULT_PASSWORD,
)


def _valid_car_ids():
    return {car_id for _, car_id, _ in INITIAL_USERS}


def _valid_user_names():
    return {user_name for user_name, _, _ in INITIAL_USERS}


def remove_deprecated_users():
    """删除录入笔误产生的近似重复账号。"""
    if not REMOVED_USER_NAMES:
        return
    c = my_connect.c
    placeholders = ','.join('?' * len(REMOVED_USER_NAMES))
    rows = c.execute(
        f'SELECT user_id, user_name, car_id FROM user WHERE user_name IN ({placeholders})',
        REMOVED_USER_NAMES,
    ).fetchall()
    for user_id, user_name, car_id in rows:
        c.execute('DELETE FROM bill WHERE car_id = ?', (car_id,))
        c.execute('DELETE FROM user WHERE user_id = ?', (user_id,))
        print(f'  删除近似重复账号 {user_name}（{car_id}）')


def deduplicate_users():
    """删除 user_name 或 car_id 重复的行，保留账单最多的那条。"""
    c = my_connect.c

    for field in ('user_name', 'car_id'):
        dupes = c.execute(
            f'SELECT {field}, COUNT(*) FROM user GROUP BY {field} HAVING COUNT(*) > 1'
        ).fetchall()
        for value, _ in dupes:
            rows = c.execute(
                f'''
                SELECT u.user_id, u.car_id,
                       (SELECT COUNT(*) FROM bill b WHERE b.car_id = u.car_id) AS bill_cnt
                FROM user u WHERE u.{field} = ?
                ORDER BY bill_cnt DESC, u.user_id ASC
                ''',
                (value,),
            ).fetchall()
            keep_id = rows[0][0]
            for user_id, _, _ in rows[1:]:
                c.execute('DELETE FROM user WHERE user_id = ?', (user_id,))
                print(f'  删除重复用户 user_id={user_id}（{field}={value}，保留 user_id={keep_id}）')


def clean_orphan_bills():
    """删除车牌不在 user 表、或在清理名单中的账单。"""
    c = my_connect.c
    valid = _valid_car_ids()

    if REMOVED_CAR_IDS:
        placeholders = ','.join('?' * len(REMOVED_CAR_IDS))
        deleted = c.execute(
            f'DELETE FROM bill WHERE car_id IN ({placeholders})',
            REMOVED_CAR_IDS,
        ).rowcount
        if deleted:
            print(f'  删除无效车牌账单 {deleted} 条')

    deleted = c.execute(
        'DELETE FROM bill WHERE car_id NOT IN (SELECT car_id FROM user)'
    ).rowcount
    if deleted:
        print(f'  删除无对应用户的账单 {deleted} 条')

    deleted = c.execute(
        f'DELETE FROM bill WHERE car_id NOT IN ({",".join("?" * len(valid))})',
        tuple(valid),
    ).rowcount
    if deleted:
        print(f'  删除非规范车牌账单 {deleted} 条')


def rebuild_users():
    """按 INITIAL_USERS 重建 user 表，用户名/车牌全局唯一，user_id 从 1 连续编号。"""
    for user_name, car_id, _ in INITIAL_USERS:
        if not PHONE_PATTERN.match(user_name):
            raise ValueError(f'用户名必须为 11 位手机号: {user_name}')

    names = [u[0] for u in INITIAL_USERS]
    cars = [u[1] for u in INITIAL_USERS]
    if len(names) != len(set(names)):
        raise ValueError(f'INITIAL_USERS 存在重复用户名: {[n for n in names if names.count(n) > 1]}')
    if len(cars) != len(set(cars)):
        raise ValueError(f'INITIAL_USERS 存在重复车牌: {[c for c in cars if cars.count(c) > 1]}')

    c = my_connect.c
    overrides = {}
    for row in c.execute('SELECT user_name, car_id, capacity, remaining FROM user'):
        overrides[(row[0], row[1])] = {'capacity': row[2], 'remaining': row[3]}

    psw = hashlib.md5(DEFAULT_PASSWORD.encode('utf-8')).hexdigest()
    c.execute('DELETE FROM user')
    c.execute("DELETE FROM sqlite_sequence WHERE name='user'")

    for user_name, car_id, default_cap in INITIAL_USERS:
        saved = overrides.get((user_name, car_id), {})
        capacity = saved.get('capacity', default_cap) if isinstance(saved, dict) else saved
        remaining = saved.get('remaining', default_remaining(capacity)) if isinstance(saved, dict) else default_remaining(capacity)
        remaining = min(remaining, capacity)
        c.execute(
            'INSERT INTO user (user_name, hash_password, car_id, capacity, remaining) VALUES (?, ?, ?, ?, ?)',
            (user_name, psw, car_id, capacity, remaining),
        )

    print(f'  已重建 {len(INITIAL_USERS)} 个用户（默认密码 {DEFAULT_PASSWORD}）')


def ensure_unique_indexes():
    c = my_connect.c
    c.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_user_name ON user(user_name)')
    c.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_user_car_id ON user(car_id)')


def verify_integrity():
    c = my_connect.c
    errors = []

    dup_name = c.execute(
        'SELECT user_name, COUNT(*) FROM user GROUP BY user_name HAVING COUNT(*) > 1'
    ).fetchall()
    if dup_name:
        errors.append(f'重复用户名: {dup_name}')

    dup_car = c.execute(
        'SELECT car_id, COUNT(*) FROM user GROUP BY car_id HAVING COUNT(*) > 1'
    ).fetchall()
    if dup_car:
        errors.append(f'重复车牌: {dup_car}')

    orphan_bills = c.execute(
        'SELECT COUNT(*) FROM bill WHERE car_id NOT IN (SELECT car_id FROM user)'
    ).fetchone()[0]
    if orphan_bills:
        errors.append(f'bill 表有 {orphan_bills} 条记录找不到对应用户')

    invalid_name = c.execute(
        "SELECT COUNT(*) FROM user WHERE length(user_name) != 11 OR user_name GLOB '*[^0-9]*'"
    ).fetchone()[0]
    if invalid_name:
        errors.append(f'有 {invalid_name} 个用户名不是 11 位手机号')

    if errors:
        raise RuntimeError('数据校验失败:\n' + '\n'.join(errors))

    user_cnt = c.execute('SELECT COUNT(*) FROM user').fetchone()[0]
    bill_cnt = c.execute('SELECT COUNT(*) FROM bill').fetchone()[0]
    report_cnt = c.execute('SELECT COUNT(*) FROM pile_report').fetchone()[0]
    print(f'  校验通过：user={user_cnt}，bill={bill_cnt}，pile_report={report_cnt}')


def reorganize_database():
    print('1. 删除近似重复账号...')
    remove_deprecated_users()
    my_connect.conn.commit()

    print('2. 去重现有 user 表...')
    deduplicate_users()
    my_connect.conn.commit()

    print('3. 清理无效账单...')
    clean_orphan_bills()
    my_connect.conn.commit()

    print('4. 按规范列表重建 user 表...')
    rebuild_users()
    my_connect.conn.commit()

    print('5. 再次清理无用户账单...')
    deleted = my_connect.c.execute(
        'DELETE FROM bill WHERE car_id NOT IN (SELECT car_id FROM user)'
    ).rowcount
    if deleted:
        print(f'  删除 {deleted} 条孤立账单')
    my_connect.conn.commit()

    print('6. 添加唯一索引（user_name / car_id）...')
    ensure_unique_indexes()
    my_connect.conn.commit()

    print('7. 修正充电桩关联并重建报表...')
    migrate_database()

    print('8. 完整性校验...')
    verify_integrity()
    print('数据库重整完成。')


if __name__ == '__main__':
    reorganize_database()
