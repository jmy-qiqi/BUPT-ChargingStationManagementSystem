"""从 bill 表按充电桩+日期汇总，重建 pile_report，使报表与账单一致。"""
from app.dao.connection import my_connect


def sync_pile_report():
    c = my_connect.c
    c.execute('DELETE FROM pile_report')
    c.execute('''
        INSERT INTO pile_report (
            pile_id, date,
            total_charge_num, total_charge_time, total_capacity,
            total_charge_fee, total_service_fee
        )
        SELECT
            pile_id,
            bill_date,
            COUNT(*),
            SUM(charge_duration) / 3600.0,
            SUM(charge_amount),
            SUM(total_charge_fee),
            SUM(total_service_fee)
        FROM bill
        WHERE charge_amount > 0
        GROUP BY pile_id, bill_date
    ''')
    my_connect.conn.commit()
    count = c.execute('SELECT COUNT(*) FROM pile_report').fetchone()[0]
    print(f'已从 bill 表重建 pile_report，共 {count} 条记录')


if __name__ == '__main__':
    sync_pile_report()
