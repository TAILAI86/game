#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""金币工厂 v1.11.0 —— 行情页响应式修复补丁（第 4 部分）

用法：python _dev/patch_v111_responsive.py

【问题】用真实浏览器截图走查 390px 宽的行情页，发现三处横向溢出：
   1. 行情指标块（持仓总市值/每秒分红/持有股数/投资累计盈亏）被强制排成 4 列 ——
      `.metric-grid.mkt-metrics` 这条规则写在媒体查询之后，把手机端的 2 列覆盖掉了。
   2. 持仓组合面板的每一行（名称/股数/占比条/占比/市值/浮盈/流通）固定宽度太多，
      窄屏下挤在一行里，右边被裁掉。
   3. 根因之一：_dev/responsive.js 只在【商店页】测量，从没打开过【行情页】，
      所以这类问题一直测不出来 —— 补上行情页的测量。

【解法】
   1. 行情指标块在 ≤900px 排 2 列、≤420px 排 1 列；
   2. 持仓组合行改成「窄屏两行式」布局，浮盈独占一行，不再被裁；
   3. responsive.js 增加行情页测量（含持仓面板），让回归能守住这条线。
"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = os.path.join(ROOT, "金币工厂.html")

with io.open(TARGET, encoding="utf-8") as f:
    S = f.read()

ORIG_LEN = len(S)
EDITS = []


def rep(old, new, count=1, tag=""):
    EDITS.append((old, new, count, tag or old[:40]))


# ─────────────────────────────────────────────────────────────
# 1) 行情指标块：桌面 4 列，中屏 2 列，窄屏 1 列
#    （原来这条规则写在 @media 之后，把手机端的 2 列规则整个盖掉了）
# ─────────────────────────────────────────────────────────────
rep(
    """  .metric-grid.mkt-metrics { grid-template-columns: repeat(4, 1fr); }""",
    """  .metric-grid.mkt-metrics { grid-template-columns: repeat(4, 1fr); }
  /* 行情指标块必须能在窄屏换列 —— 这条规则写在 @media 之后，
     曾把手机端的 2 列布局整个盖掉，导致 390px 下第 4 块被裁出屏幕 */
  @media (max-width: 900px) { .metric-grid.mkt-metrics { grid-template-columns: repeat(2, 1fr); } }
  @media (max-width: 380px) { .metric-grid.mkt-metrics { grid-template-columns: 1fr; } }""",
    tag="行情指标块响应式列数",
)

# ─────────────────────────────────────────────────────────────
# 2) 持仓组合面板：窄屏改成两行式，浮盈独占一行
# ─────────────────────────────────────────────────────────────
rep(
    """  @media (max-width: 640px) {
    .pf-row { flex-wrap: wrap; gap: 5px; }
    .pf-row .pf-nm { flex: 1 1 100%; }
    .pf-row .pf-bar { flex: 1 1 60px; }
    .pf-row .pf-p { flex: 1 1 auto; text-align: right; }
  }""",
    """  @media (max-width: 700px) {
    /* 窄屏：名称与股数一行，占比条一行，市值/流通一行，浮盈独占一行 */
    .pf-row { flex-wrap: wrap; gap: 4px 8px; }
    .pf-row .pf-nm { flex: 1 1 auto; min-width: 0; }
    .pf-row .pf-q { flex: 0 0 auto; }
    .pf-row .pf-bar { flex: 1 1 100%; order: 3; }
    .pf-row .pf-s { flex: 0 0 auto; order: 4; }
    .pf-row .pf-v { flex: 1 1 auto; order: 5; text-align: left; }
    .pf-row .pf-cap { flex: 0 0 auto; order: 6; }
    .pf-row .pf-p { flex: 1 1 100%; order: 7; text-align: right; }
    .pf-head { gap: 4px; }
    .pf-head .pf-sum { flex: 1 1 100%; }
  }""",
    tag="持仓组合面板窄屏两行式",
)


# ═════════════════════════════════════════════════════════════
errors = []
for old, new, count, tag in EDITS:
    n = S.count(old)
    if n != count:
        errors.append("  ✗ [%s] 期望命中 %d 次，实际 %d 次" % (tag, count, n))

if errors:
    print("锚点校验失败，未写入任何内容：")
    print("\n".join(errors))
    sys.exit(1)

for old, new, count, tag in EDITS:
    S = S.replace(old, new, count)

with io.open(TARGET, "w", encoding="utf-8", newline="") as f:
    f.write(S)

print("✅ 已应用 %d 处改动：%d → %d 字节（%+d）" % (len(EDITS), ORIG_LEN, len(S), len(S) - ORIG_LEN))
for old, new, count, tag in EDITS:
    print("   · " + tag)
