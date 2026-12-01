#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
财务比率自动计算 · AI 财务工具箱

输入三张报表的关键科目，自动算出 8 个常用财务比率，
输出 Markdown 表格，可直接粘进报告或 AI Prompt。

零依赖：只用 Python 标准库，Python 3.7+ 可运行。

用法：
    python 财务比率计算.py                 跑内置示例（比亚迪 2025 公开年报）
    python 财务比率计算.py 你的数据.json     跑你自己的数据

数据文件格式见文末「输入格式」，也可直接复制 EXAMPLE 改。

⚠️ 红线：只放公开财报或已脱敏数据。
   未公开财报、客户明细、薪酬表不要写进这个文件。
"""

import json
import sys
from pathlib import Path

# 内置示例：比亚迪 2025 年报（公开数据），单位千元
# 来源：巨潮资讯网，2025 年年度报告
EXAMPLE = {
    "公司": "比亚迪（2025 年报公开数据示例）",
    "单位": "千元",
    "本期": {
        "营业收入": 803964958,
        "营业成本": 661305161,
        "净利润": 32619022,
        "应收账款": 37004685,
        "存货": 138420580,
        "预付账款": 1165068,
        "经营活动现金流净额": 59135544,
        "流动资产": 371467558,
        "流动负债": 468451357,
        "资产总计": 883729883,
        "负债合计": 625190698,
    },
    "上期": {
        "营业收入": 777102455,
        "营业成本": 626046616,
        "净利润": 40254346,
        "应收账款": 62298988,
        "存货": 116036237,
        "预付账款": 1410541,
        "经营活动现金流净额": 133453873,
        "流动资产": 370572244,
        "流动负债": 495985176,
        "资产总计": 0,  # 上期总资产未取，资产负债率只算本期
        "负债合计": 0,
    },
}

# 需要按百分比显示的指标
PERCENT_ITEMS = {"资产负债率", "毛利率", "净利率"}
# 显示顺序
ITEMS = [
    "流动比率", "速动比率", "资产负债率", "毛利率", "净利率",
    "应收账款周转天数", "存货周转天数", "经营现金流/净利润",
]


def calculate(cur, prev=None):
    """
    算 8 个比率。prev 可选；给了就用期初期末平均值算周转天数。
    除以 0 时返回 None，不报错——财报里 0 是正常情况（如净利润为负）。
    """
    rev, cost = cur["营业收入"], cur["营业成本"]
    net_profit = cur["净利润"]
    ca, cl = cur["流动资产"], cur["流动负债"]
    inv = cur["存货"]
    cfo = cur["经营活动现金流净额"]
    ta, tl = cur["资产总计"], cur["负债合计"]

    def safe_div(a, b):
        return a / b if b else None

    r = {
        "流动比率": safe_div(ca, cl),
        # 严格口径：速动资产要扣掉预付账款（预付的不是能变现的资产）
        "速动比率": safe_div(ca - inv - cur.get("预付账款", 0), cl),
        "资产负债率": safe_div(tl, ta),
        "毛利率": safe_div(rev - cost, rev),
        "净利率": safe_div(net_profit, rev),
        "经营现金流/净利润": safe_div(cfo, net_profit),
    }

    # 周转天数：有上期数就用平均值，更准确；只有一期就用期末数
    ar_base = (cur["应收账款"] + prev["应收账款"]) / 2 if prev else cur["应收账款"]
    inv_base = (cur["存货"] + prev["存货"]) / 2 if prev else cur["存货"]
    r["应收账款周转天数"] = safe_div(ar_base * 365, rev)
    r["存货周转天数"] = safe_div(inv_base * 365, cost)

    return r


def fmt(value, item):
    """按指标类型格式化。"""
    if value is None:
        return "—"
    if item in PERCENT_ITEMS:
        return f"{value * 100:.2f}%"
    return f"{value:.2f}"


def build_table(cur_r, prev_r=None):
    """输出 Markdown 表格，可直接粘进 README 或报告。"""
    lines = [
        "| 指标 | 本期 | 上期 | 变化 |",
        "|---|---|---|---|",
    ]
    for item in ITEMS:
        cv, pv = cur_r.get(item), prev_r.get(item)
        c = fmt(cv, item)
        if prev_r is None:
            lines.append(f"| {item} | {c} | — | — |")
            continue
        p = fmt(pv, item)
        if cv is None or pv is None:
            change = "—"
        elif item in PERCENT_ITEMS:
            # 按显示的 2 位小数相减，读者拿表里两格直接能对上
            change = f"{(round(cv * 100, 2) - round(pv * 100, 2)):+.2f}pct"
        else:
            change = f"{(round(cv, 2) - round(pv, 2)):+.2f}"
        lines.append(f"| {item} | {c} | {p} | {change} |")
    return "\n".join(lines)


def main():
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = EXAMPLE

    print(f"\n{data.get('公司', '未命名')} · 财务比率诊断")
    print(f"单位：{data.get('单位', '未注明')}（比率指标与单位无关）\n")

    cur = data["本期"]
    prev = data.get("上期")
    cur_r = calculate(cur, prev)
    # 上期缺个别字段没关系，calculate 里会返回 None，只在那一格显示 —
    prev_r = calculate(prev) if prev else None

    print(build_table(cur_r, prev_r))

    print("\n说明：")
    print("- 周转天数用期初期末平均值；只有一期数据时用期末值")
    print("- 速动比率扣除了预付账款（严格口径）")
    print("- 上期数据不完整时，只算能算的指标，缺失显示 —")
    print("- 本工具只做算术，不判断好坏。异常与否要结合行业和背景")
    print("")


if __name__ == "__main__":
    main()

"""
─── 输入格式 ───

存成 .json 文件，字段如下（金额单位自定，保持两期一致即可）：

{
  "公司": "A 公司",
  "单位": "元",
  "本期": {
    "营业收入": 1000, "营业成本": 600, "净利润": 100,
    "应收账款": 200, "存货": 150, "预付账款": 20,
    "经营活动现金流净额": 120,
    "流动资产": 500, "流动负债": 300,
    "资产总计": 1000, "负债合计": 600
  },
  "上期": { ... 同样的字段 ... }
}

脱敏提示：公司名用"A 公司"，金额按比例缩放，
不要出现可识别的客户名、账号、签字人。
"""
