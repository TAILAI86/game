#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.10.0 补丁修正：把「买满」的成交计算从 O(n) 循环改成 O(1) 算术。

问题：统一交易核心 mktDoBuy() 沿用了旧的逐股扣款 while 循环。
      玩家余额很大时，「买满」会退化成 billions-of-iterations —— 浏览器直接卡死。
      旧版 marketBuyMax 是算术扣款（O(1)），是我这次重构把它退化了。
修法：先算出最多能买多少股，再一次性扣款。

用法：python _dev/patch_v110_fix_buyloop.py
"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = os.path.join(ROOT, "金币工厂.html")

with io.open(TARGET, encoding="utf-8") as f:
    S = f.read()

OLD = """function mktDoBuy(a, qty) {
  const m = ensureMarket(state.market);
  const cost = marketBuyPrice(a);
  const want = Math.max(1, Math.floor(qty || 1));
  let n = 0;
  while (n < want && state.money >= cost) { state.money -= cost; n++; }
  if (n <= 0) return 0;
  m.holds[a.id] = (m.holds[a.id] || 0) + n;
  m.cost[a.id] = (m.cost[a.id] || 0) + cost * n;"""

NEW = """function mktDoBuy(a, qty) {
  const m = ensureMarket(state.market);
  const cost = marketBuyPrice(a);
  if (!(cost > 0)) return 0;
  // 算术求可买股数，绝不用逐股扣款的 while 循环：
  // 余额大时（买满）循环会退化成几十亿次迭代，直接把浏览器卡死
  const want = Math.max(1, Math.floor(qty || 1));
  const affordable = Math.floor(state.money / cost);
  const n = Math.min(want, affordable);
  if (n <= 0) return 0;
  state.money -= cost * n;
  m.holds[a.id] = (m.holds[a.id] || 0) + n;
  m.cost[a.id] = (m.cost[a.id] || 0) + cost * n;"""

if S.count(OLD) != 1:
    raise SystemExit("锚点未命中（期望 1 处，实际 %d 处）" % S.count(OLD))

S = S.replace(OLD, NEW)

with io.open(TARGET, "w", encoding="utf-8", newline="\n") as f:
    f.write(S)

print("✔ mktDoBuy 改为 O(1) 算术成交，杜绝「买满」卡死")
