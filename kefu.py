# -*- coding: utf-8 -*-
"""
藕汤小馆 · 代码版客服（多轮对话）

和昨天百炼工作流的区别：这里完全用 Python 自己实现，不依赖任何平台。
- 订单查询：用代码确定性完成（和昨天脚本节点同样的逻辑）
- 话术组织：调用 DeepSeek 大模型
- 支持多轮对话：直到你输入「退出」为止

用法：
1. 把 API_KEY 换成你的新 Key
2. python kefu.py
3. 直接输入问题，回车；输入「退出」结束
"""
import re
import requests

API_KEY = "sk-6a61cf3eb8144bc5a2f79e81d6695065"   # ← 只改这一行
API_URL = "https://api.deepseek.com/chat/completions"

# ------------------------------- 订单数据（和昨天一模一样） -------------------------------
ORDERS = {
    "20261201": {"goods": "藕汤标准装 1.2kg", "qty": 1, "status": "已签收", "track": "SF1234567890", "eta": "2026-12-02"},
    "20261202": {"goods": "藕汤标准装 1.2kg", "qty": 2, "status": "已签收", "track": "SF1234567891", "eta": "2026-12-03"},
    "20261203": {"goods": "藕汤小份 0.6kg",   "qty": 1, "status": "已签收", "track": "SF1234567892", "eta": "2026-12-05"},
    "20261204": {"goods": "藕汤标准装 1.2kg", "qty": 1, "status": "运输中", "track": "SF1234567893", "eta": "2026-12-07"},
    "20261205": {"goods": "藕汤家庭装 2.4kg", "qty": 1, "status": "运输中", "track": "SF1234567894", "eta": "2026-12-08"},
    "20261206": {"goods": "藕汤标准装 1.2kg", "qty": 3, "status": "运输中", "track": "SF1234567895", "eta": "2026-12-09"},
    "20261207": {"goods": "藕汤小份 0.6kg",   "qty": 2, "status": "已发货", "track": "SF1234567896", "eta": "2026-12-09"},
    "20261208": {"goods": "藕汤标准装 1.2kg", "qty": 1, "status": "已发货", "track": "SF1234567897", "eta": "2026-12-10"},
    "20261209": {"goods": "藕汤家庭装 2.4kg", "qty": 1, "status": "待发货", "track": "",           "eta": "2026-12-11"},
    "20261210": {"goods": "藕汤标准装 1.2kg", "qty": 2, "status": "待发货", "track": "",           "eta": "2026-12-11"},
    "20261211": {"goods": "藕汤小份 0.6kg",   "qty": 1, "status": "待发货", "track": "",           "eta": "2026-12-12"},
    "20261212": {"goods": "藕汤标准装 1.2kg", "qty": 1, "status": "已退款", "track": "SF1234567898", "reason": "运输途中漏液，已全额退款"},
    "20261213": {"goods": "藕汤家庭装 2.4kg", "qty": 2, "status": "已退款", "track": "SF1234567899", "reason": "客户临时取消，未发货前已退款"},
    "20261214": {"goods": "藕汤标准装 1.2kg", "qty": 1, "status": "已签收", "track": "SF1234567801", "eta": "2026-12-11"},
    "20261215": {"goods": "藕汤小份 0.6kg",   "qty": 4, "status": "已发货", "track": "SF1234567802", "eta": "2026-12-12"},
}

# ------------------------------- 店铺规则（给模型的背景知识） -------------------------------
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
    """查订单。返回 (查到的事实, 是否查到了订单)。非订单问题返回 ("", False)。"""
    m = re.search(r"\d{8}", text)
    if not m:
        return "", False

    oid = m.group()
    o = ORDERS.get(oid)
    if not o:
        return "订单号 {} 我这边没查到，麻烦核对一下是不是输错了，或者我帮你转人工核实。".format(oid), True

    goods = "{} {} 份".format(o["goods"], o["qty"])

    if o["status"] == "已退款":
        return "订单 {}：{}，状态已退款。退款原因：{}。款项 1-3 个工作日退回原支付渠道。".format(
            oid, goods, o["reason"]), True
    if o["status"] == "待发货":
        return "订单 {}：{}，待发货，还没交给快递。预计 {} 发出。".format(oid, goods, o["eta"]), True
    if o["status"] in ("已发货", "运输中"):
        return "订单 {}：{}，{}。快递单号 {}，预计 {} 到达。".format(
            oid, goods, o["status"], o["track"], o["eta"]), True
    return "订单 {}：{}，已签收（{}）。收到请立刻放冰箱，冷藏 3 天、冷冻 7 天。".format(
        oid, goods, o["track"]), True


def build_messages(history, user_text):
    """拼出要发给模型的消息列表。"""
    fact, found = search_order(user_text)

    system = (
        "你是藕汤小馆淘宝店的客服，负责把信息说成客服口吻。\n\n"
        + SHOP_RULES +
        "\n\n输出规则：\n"
        "1. 如果本次【订单查询结果】有内容，就把它整理成一句客服回复，不要添加它没提到的信息，不要提它没提到的快递单号。\n"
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
    """调用 DeepSeek，返回回复文本。"""
    resp = requests.post(
        API_URL,
        headers={"Authorization": "Bearer " + API_KEY, "Content-Type": "application/json"},
        json={"model": "deepseek-chat", "messages": messages},
        timeout=60,
    )
    if resp.status_code != 200:
        return "调用出错了，状态码 {}：{}".format(resp.status_code, resp.text[:200])
    return resp.json()["choices"][0]["message"]["content"]


def main():
    print("=" * 50)
    print("藕汤小馆客服（代码版）。输入问题，回车；输入「退出」结束。")
    print("=" * 50)

    history = []  # 只记对话，不把订单事实塞进历史，避免污染

    while True:
        try:
            text = input("\n你：").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text in ("退出", "exit", "quit", "q"):
            print("再见～")
            break
        if not text:
            continue

        messages = build_messages(history, text)
        reply = chat(messages)
        print("客服：" + reply)

        history.append({"role": "user", "content": text})
        history.append({"role": "assistant", "content": reply})


if __name__ == "__main__":
    main()
