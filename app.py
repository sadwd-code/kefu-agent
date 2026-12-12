# -*- coding: utf-8 -*-
"""
藕汤小馆 · 网页版客服（Streamlit）

运行方式：
    在 PyCharm 终端里，先 cd 到 kefu-web 目录，然后：
    streamlit run app.py

浏览器会自动打开一个网页，左边输入问题，右边显示回复。

结构说明：
- 订单数据：从 SQLite 数据库 订单.db 读（先运行 建数据库.py 生成）
- 订单查询：search_order() 用 SQL 确定性完成
- 话术组织：调用 DeepSeek 大模型
"""
import re
import sqlite3

import requests
import streamlit as st

from config import API_KEY, API_URL

DB_FILE = "订单.db"

SHOP_RULES = """店铺规则（回答时必须以此为准，不要用你自己的常识）：
- 保存：冷藏 3 天，冷冻 7 天。开封后当天吃完，常温放置超过 4 小时不建议再吃。
- 加热：倒锅里中小火 5 分钟，边加热边搅，不要用微波炉直接打。
- 配料：藕、筒骨、姜、盐、白胡椒。无防腐剂、无味精。
- 发货：每天 9 点前下单当天发，9 点后顺延次日；节假日会晚一天。
- 到货：湖北省内次日达，华东华南 2-3 天，其他地区 3-4 天。
- 运费：湖北省内包邮；华东华南 12 元，其他 18 元；满 128 全国包邮（偏远除外）。
- 退换：食品不支持七天无理由、不支持换货，退款后重新拍。
- 客服在线：9:00–21:00。"""


def search_order(text):
    """查订单。返回 (查到的事实, 是否查到了订单)。"""
    m = re.search(r"\d{8}", text)
    if not m:
        return "", False
    oid = m.group()

    # 用 SQL 查数据库，只取这一条
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(
        "SELECT goods, qty, status, track, eta, reason FROM orders WHERE order_id = ?",
        (oid,)
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        return "订单号 {} 我这边没查到，麻烦核对一下是不是输错了，或者我帮你转人工核实。".format(oid), True

    goods, qty, status, track, eta, reason = row
    desc = "{} {} 份".format(goods, qty)

    if status == "已退款":
        return "订单 {}：{}，状态已退款。退款原因：{}。款项 1-3 个工作日退回原支付渠道。".format(
            oid, desc, reason), True
    if status == "待发货":
        return "订单 {}：{}，待发货，还没交给快递。预计 {} 发出。".format(oid, desc, eta), True
    if status in ("已发货", "运输中"):
        return "订单 {}：{}，{}。快递单号 {}，预计 {} 到达。".format(
            oid, desc, status, track, eta), True
    return "订单 {}：{}，已签收（{}）。收到请立刻放冰箱，冷藏 3 天、冷冻 7 天。".format(
        oid, desc, track), True


def build_messages(history, user_text):
    """拼出要发给模型的消息列表。"""
    fact, _ = search_order(user_text)

    system = (
        "你是藕汤小馆淘宝店的客服，负责把信息说成客服口吻。\n\n"
        + SHOP_RULES +
        "\n\n输出规则：\n"
        "1. 如果本次【订单查询结果】有内容，就把它整理成一句客服回复，不要添加它没提到的信息。\n"
        "2. 如果【订单查询结果】为空，就按上面的店铺规则回答；不知道的直说不知道并转人工。\n"
        "3. 涉及退款、赔偿、投诉、议价，一律转人工，不要自己承诺。\n"
        "4. 3 句以内，像真人客服，不要分点罗列。"
    )

    msgs = [{"role": "system", "content": system}]
    for turn in history:
        msgs.append({"role": turn["role"], "content": turn["content"]})

    user_msg = "【用户问题】{}\n【订单查询结果】{}".format(user_text, fact)
    msgs.append({"role": "user", "content": user_msg})
    return msgs


def chat(messages):
    resp = requests.post(
        API_URL,
        headers={"Authorization": "Bearer " + API_KEY, "Content-Type": "application/json"},
        json={"model": "deepseek-chat", "messages": messages},
        timeout=60,
    )
    if resp.status_code != 200:
        return "调用出错了，状态码 {}：{}".format(resp.status_code, resp.text[:200])
    return resp.json()["choices"][0]["message"]["content"]


# ---------------- 界面 ----------------
st.set_page_config(page_title="藕汤小馆客服", page_icon="🥣")
st.title("藕汤小馆 · 智能客服")
st.caption("问订单、问保存、问运费都可以，试试看")

# 会话历史（Streamlit 会把 st.session_state 存在内存里，刷新页面不丢）
if "history" not in st.session_state:
    st.session_state.history = []

# 输入框
user_input = st.chat_input("输入你的问题，比如：我的订单 20261204 到哪了")

if user_input:
    # 把用户消息加到历史
    st.session_state.history.append({"role": "user", "content": user_input})

    # 调模型
    messages = build_messages(st.session_state.history, user_input)
    reply = chat(messages)

    st.session_state.history.append({"role": "assistant", "content": reply})

# 显示聊天记录
for turn in st.session_state.history:
    if turn["role"] == "user":
        st.chat_message("user").write(turn["content"])
    else:
        st.chat_message("assistant").write(turn["content"])
