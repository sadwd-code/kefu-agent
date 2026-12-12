# -*- coding: utf-8 -*-
"""
把 订单数据.json 转成 SQLite 数据库 订单.db

这个脚本教你：
1. 怎么连接 SQLite 数据库（sqlite3.connect）
2. 怎么建表（CREATE TABLE）
3. 怎么插入数据（INSERT INTO）
4. 怎么提交、关闭连接

运行一次即可，会生成 订单.db 文件。
运行：python 建数据库.py
"""
import json
import sqlite3

# 1. 读 JSON 数据
with open("订单数据.json", "r", encoding="utf-8") as f:
    orders = json.load(f)

# 2. 连接数据库（文件不存在会自动创建）
conn = sqlite3.connect("订单.db")
cur = conn.cursor()

# 3. 建表：一张 orders 表，字段对应订单的各个属性
cur.execute("""
CREATE TABLE IF NOT EXISTS orders (
    order_id   TEXT PRIMARY KEY,   -- 订单号，主键（唯一）
    goods      TEXT,               -- 商品规格
    qty        INTEGER,            -- 数量
    status     TEXT,               -- 状态：已签收/运输中/已发货/待发货/已退款
    track      TEXT,               -- 快递单号
    eta        TEXT,               -- 预计到达
    reason     TEXT                -- 退款原因（仅退款单有）
)
""")

# 4. 逐条插入数据
for oid, o in orders.items():
    cur.execute(
        "INSERT OR REPLACE INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)",
        (oid, o["goods"], o["qty"], o["status"], o.get("track", ""), o.get("eta", ""), o.get("reason", ""))
    )

# 5. 提交并关闭
conn.commit()
conn.close()

print("完成！已生成 订单.db，共", len(orders), "条订单。")
