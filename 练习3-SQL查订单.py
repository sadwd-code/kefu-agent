# -*- coding: utf-8 -*-
"""
用 SQL 查订单（升级版练习）

之前是"把整个 JSON 读进内存再查"，现在是"发一句 SQL 只取一条"。

这个脚本教你：
1. SELECT 查询语句怎么写
2. 用 ? 做参数化查询（防注入、安全）
3. fetchone() 取一条结果

先运行 建数据库.py 生成 订单.db，再运行本脚本。
运行：python 练习3-SQL查订单.py
"""
import re
import sqlite3

DB_FILE = "订单.db"


def search_order(text):
    """从文本找 8 位订单号，用 SQL 查数据库，返回一句话。"""
    m = re.search(r"\d{8}", text)
    if not m:
        return "没有找到订单号，请提供 8 位订单号。"
    oid = m.group()

    # ===== SQL 查询 =====
    # SELECT 后面是"要哪些列"，WHERE 后面是"条件"，? 是占位符，最后用 (oid,) 填进去
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(
        "SELECT goods, qty, status, track, eta, reason FROM orders WHERE order_id = ?",
        (oid,)
    )
    row = cur.fetchone()   # 取一条结果；没查到返回 None
    conn.close()

    if row is None:
        return "订单号 {} 没查到。".format(oid)

    goods, qty, status, track, eta, reason = row
    desc = "{} {} 份".format(goods, qty)

    if status == "已退款":
        return "订单 {}：{}，已退款。原因：{}。款项 1-3 个工作日退回。".format(oid, desc, reason)
    if status == "待发货":
        return "订单 {}：{}，待发货，预计 {} 发出。".format(oid, desc, eta)
    if status in ("运输中", "已发货"):
        return "订单 {}：{}，{}。快递单号 {}，预计 {} 到达。".format(oid, desc, status, track, eta)
    return "订单 {}：{}，已签收（{}）。".format(oid, desc, track)


if __name__ == "__main__":
    tests = [
        "我的订单 20261204 到哪了",
        "20261212 怎么样了",
        "20261209 什么时候发",
        "订单 99999999 到哪了",
    ]
    for t in tests:
        print("问：", t)
        print("答：", search_order(t))
        print("-" * 40)
