"""修正数据库表间关联：bill/pile_report 的 pile_id 对齐当前有效充电桩编号。"""
from app.dao.connection import my_connect
from app.sync_pile_report import sync_pile_report
from app.utils.pile_utils import get_all_pile_ids, LEGACY_PILE_REMAP

PILE_ID_REMAP = LEGACY_PILE_REMAP


def migrate_database():
    valid_ids = set(get_all_pile_ids())
    c = my_connect.c

    for old_id, new_id in PILE_ID_REMAP.items():
        c.execute('UPDATE bill SET pile_id = ? WHERE pile_id = ?', (new_id, old_id))

    # 删除无效桩号的报表残留
    placeholders = ','.join('?' * len(PILE_ID_REMAP))
    c.execute(f'DELETE FROM pile_report WHERE pile_id IN ({placeholders})', tuple(PILE_ID_REMAP.keys()))

    # 重建 pile_state：仅保留当前有效桩，初始为空闲
    c.execute('DELETE FROM pile_state')
    for pile_id in sorted(valid_ids):
        c.execute(
            'INSERT INTO pile_state (pile_id, workingState, totalChargeNum, totalChargeTime, totalCapacity) '
            'VALUES (?, ?, 0, 0.0, 0.0)',
            (pile_id, '空闲'),
        )

    my_connect.conn.commit()
    sync_pile_report()

    bill_orphans = c.execute(
        'SELECT COUNT(*) FROM bill WHERE pile_id NOT IN ({})'.format(','.join('?' * len(valid_ids))),
        tuple(valid_ids),
    ).fetchone()[0]
    if bill_orphans:
        raise RuntimeError(f'bill 表仍有 {bill_orphans} 条无效 pile_id 记录')

    print(f'数据库迁移完成，有效充电桩编号：{sorted(valid_ids)}')


if __name__ == '__main__':
    migrate_database()
