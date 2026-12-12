# -*- coding: utf-8 -*-
"""
客服对话质检助手

读一批客服聊天记录（CSV），逐条用大模型判断四个维度，汇总成质检报表。

四个维度：
1. 违规：客服有没有骂人、承诺做不到的事、泄露隐私
2. 漏答：客户问了多个问题，客服是否都答了
3. 情绪升级：客户是否在愤怒，客服有没有安抚
4. 响应质量：有没有用礼貌用语、给具体方案

运行：python 质检助手.py
"""
import csv
import json

import requests

from config import API_KEY, API_URL

# 读取 CSV 文件，得到 [{"id":..., "customer":..., "agent":...}, ...]
def load_chats(path):
    chats = []
    with open(path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            chats.append({
                "id": row["会话ID"],
                "customer": row["客户消息"],
                "agent": row["客服回复"],
            })
    return chats


# 让大模型判断一条对话，返回结构化的结果（字典）
def judge_one(chat):
    prompt = """你是客服质检员。下面是客服与客户的对话，请从四个维度判断客服有没有问题。

客户消息：{customer}
客服回复：{agent}

请只输出一个 JSON 对象，不要输出任何解释文字，格式如下：
{{"违规": false, "漏答": false, "情绪升级": false, "响应质量": "好", "整体评价": "一句话总结"}}

判断规则：
- 客服回复为空 -> 漏答为 true，响应质量为"差"
- 客服骂人、态度恶劣 -> 违规为 true
- 客户问了多个问题、客服只回答一个 -> 漏答为 true
- 客户情绪愤怒、客服没有安抚 -> 情绪升级为 true
- 客服正常、礼貌、给出方案 -> 所有维度正常
""".format(customer=chat["customer"], agent=chat["agent"])

    resp = requests.post(
        API_URL,
        headers={"Authorization": "Bearer " + API_KEY, "Content-Type": "application/json"},
        json={
            "model": "deepseek-chat",
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=60,
    )
    content = resp.json()["choices"][0]["message"]["content"]
    # 模型可能输出带 ```json 包裹的内容，去掉多余符号
    content = content.strip().strip("`").replace("json", "", 1).strip()
    return json.loads(content)


def main():
    chats = load_chats("质检-聊天记录.csv")
    print("共读取", len(chats), "条对话，开始质检...\n")

    results = []
    for c in chats:
        try:
            r = judge_one(c)
            results.append((c, r))
            # 打印每条的结果摘要
            flags = []
            if r.get("违规"):
                flags.append("违规")
            if r.get("漏答"):
                flags.append("漏答")
            if r.get("情绪升级"):
                flags.append("情绪升级")
            if r.get("响应质量") == "差":
                flags.append("响应差")
            mark = "⚠️ " + "、".join(flags) if flags else "✅ 正常"
            print("[{}] {}：{}".format(c["id"], mark, r.get("整体评价", "")))
        except Exception as e:
            print("[{}] 判断失败：{}".format(c["id"], e))

    # 汇总统计
    total = len(results)
    count_weigui = sum(1 for _, r in results if r.get("违规"))
    count_louda = sum(1 for _, r in results if r.get("漏答"))
    count_qingxu = sum(1 for _, r in results if r.get("情绪升级"))

    print("\n" + "=" * 40)
    print("质检汇总（共 {} 条）".format(total))
    print("  违规：{} 条".format(count_weigui))
    print("  漏答：{} 条".format(count_louda))
    print("  情绪升级：{} 条".format(count_qingxu))
    print("=" * 40)


if __name__ == "__main__":
    main()
