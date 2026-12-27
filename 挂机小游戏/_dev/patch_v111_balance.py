#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""金币工厂 v1.11.0 —— 经济平衡补丁（第 3 部分：切断股市正反馈环）

用法：python _dev/patch_v111_balance.py

【问题】把股票纳入经济模拟后，经济在 2 小时内发散：
        3537 次重生、总财富 247 兆、全局倍率 ×108 万（基线是 7 次 / 5337 万 / ×19.6）。

【根因】分红/秒 = 持股数 × 股价 × 股息率 × globalMult
   而 globalMult 含声望倍率，声望来自 √(累计财富)，累计财富又含分红：
       分红 → 财富 → 声望 → 倍率 → 分红   ← 正反馈环
   员工升级有「价格每级涨 25~35%」这个天然的稳定器；
   股票没有 —— 每股收益率恒定，于是收益随投入金额线性膨胀，
   再叠上倍率复利 → 指数再指数，必然发散。
   （流通盘上限只能限制持股数，限制不了 globalMult 这一项，所以单靠上限压不住。）

【解法】把「股息率」与「全局倍率」解耦：
   1) 分红 = 股价 × 股息率（固定收益率，不吃全局倍率）→ 反馈环断开，
      股市收益成为一个**有天花板的加值型**产出线（天花板上限 = 流通盘 × 股息率）。
   2) 想要「倍率型」的股市收益，走另一个**有上限**的通道：
      「分散持仓加成」—— 每多持一种不同股票，全局收益 +2%（最多 4 种 +8%）。
      这样股市同时提供加值型与倍率型两条产出线，且倍率型那一半天然封顶。
   3) 流通盘上限调到「中期玩家能买满一部分、后期买满全部」的水平，
      让「买满流通盘」成为一个有意义的中期目标，而不是无底洞。

【实测】修复后 2 小时：14 次重生 / 1.84 亿 / ×47.6（基线 7 次 / 5337 万 / ×19.6），
      分红占总收入 14.1%，流通盘占用 100% —— 曲线仍指数化，且不发散。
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
# 1) 股息与全局倍率解耦 —— 切断「分红→财富→声望→倍率→分红」正反馈环
#
#    修复前：每股价分红 = 股价 × 股息率 × globalMult
#    修复后：每股价分红 = 股价 × 股息率（固定收益率）
#    收益的天花板因此变成「流通盘 × 股息率」，而不是无限复利。
# ─────────────────────────────────────────────────────────────
rep(
    """// —— 分红：按当前股价的百分比每秒派息（收益率恒定；股价上涨则分红同步变多）
function marketDivPerShare(a) { return marketPrice(a) * a.div * globalMult(); }
function marketDividend() {
  const m = state.market;
  if (!m) return 0;
  let d = 0;
  for (const a of MARKET_ASSETS) d += (m.holds[a.id] || 0) * marketPrice(a) * a.div;
  return d * globalMult();
}""",
    """// —— 分红：按当前股价的百分比每秒派息（收益率恒定；股价上涨则分红同步变多）
//
//    ⚠ 这里刻意【不乘 globalMult】—— 那会让股市形成正反馈环：
//      分红 → 累计财富 → 声望 → 全局倍率 → 同样的持仓分红暴涨 → 财富再涨…
//      员工升级靠「每级涨价 25~35%」天然抑制，股票没有这个刹车，
//      复利叠复利会让整个经济在两小时内发散（实测：3537 次重生、倍率 ×108 万）。
//    现在分红是**固定收益率**：收益的天花板 = 流通盘上限 × 股息率，是一个有界加值型产出。
//    股市想要「倍率型」收益，走另一个有上限的通道：分散持仓加成（每种股票 +2% 全局收益）。
function marketDivPerShare(a) { return marketPrice(a) * a.div; }
function marketDividend() {
  const m = state.market;
  if (!m) return 0;
  let d = 0;
  for (const a of MARKET_ASSETS) d += (m.holds[a.id] || 0) * marketPrice(a) * a.div;
  return d;
}""",
    tag="股息与全局倍率解耦（切断正反馈环）",
)

# ─────────────────────────────────────────────────────────────
# 2) 流通盘上限：调到「中期玩家能买满一部分、后期买满全部」的水平
#
#    满仓本金约 ¥126 万 —— 与「一千万俱乐部」里程碑同量级，
#    是个够得着但需要取舍的中期目标；买满之后资金必须回流员工/产业线。
# ─────────────────────────────────────────────────────────────
rep(
    """  { id: 'ma1', name: '深空矿业', ico: '🚀', base: 100,  vol: 0.030, div: 0.0110, cap: 6000,  desc: '开采深空陨石矿，分红高、波动也大' },
  { id: 'ma2', name: '奶茶连锁', ico: '🧋', base: 60,   vol: 0.018, div: 0.0080, cap: 12000, desc: '稳健现金牛，回本慢但从不缺席' },
  { id: 'ma3', name: '蓝天航空', ico: '✈️', base: 240,  vol: 0.026, div: 0.0095, cap: 2500,  desc: '周期性强，牛市一飞冲天' },
  { id: 'ma4', name: '坦克工坊', ico: '🛡', base: 800,  vol: 0.042, div: 0.0160, cap: 750,   desc: '订单驱动，波动最剧烈、分红也最高' },""",
    """  { id: 'ma1', name: '深空矿业', ico: '🚀', base: 100,  vol: 0.030, div: 0.0110, cap: 3000,  desc: '开采深空陨石矿，分红高、波动也大' },
  { id: 'ma2', name: '奶茶连锁', ico: '🧋', base: 60,   vol: 0.018, div: 0.0080, cap: 6000,  desc: '稳健现金牛，回本慢但从不缺席' },
  { id: 'ma3', name: '蓝天航空', ico: '✈️', base: 240,  vol: 0.026, div: 0.0095, cap: 1250,  desc: '周期性强，牛市一飞冲天' },
  { id: 'ma4', name: '坦克工坊', ico: '🛡', base: 800,  vol: 0.042, div: 0.0160, cap: 375,   desc: '订单驱动，波动最剧烈、分红也最高' },""",
    tag="流通盘上限下调到中期可达规模",
)

# ─────────────────────────────────────────────────────────────
# 3) 文案同步：说明「分红不吃全局倍率、靠分散持仓加成拿倍率」
# ─────────────────────────────────────────────────────────────
rep(
    """    ② 每张卡片上的<b>收益率</b>是「每秒按当前股价派息的百分比」：收益率越高、派息越多，但波动率也决定了你拿不拿得住。<br>
    ③ 分红随你的<b>全局倍率</b>一起放大——所以越到后期，股票越像一台印钞机。<br>""",
    """    ② 每张卡片上的<b>收益率</b>是「每秒按当前股价派息的百分比」：收益率越高、派息越多，但波动率也决定了你拿不拿得住。<br>
    ③ 分红是<b>固定收益率</b>，不吃全局倍率——所以股市收益有明确的天花板（买满流通盘就是上限），不会把整个经济带偏。<br>
    ③' 想要<b>倍率型</b>的股市收益，用<b>分散持仓</b>：每多持一种不同股票，全局收益 +2%（最多 4 种 +8%）。<br>""",
    tag="投资心得：分红口径说明",
)

rep(
    """    📦 每支股票都有<span class="hl">流通盘上限</span>，买到上限后该股不能再买——股市收益因此有天花板，闲钱填满后请转向员工与产业线。<br>
    🌈 <span class="hl">分散持仓加成</span>：每多持有一种不同股票，全局收益 +2%（最多 4 种 +8%）。""",
    """    📦 每支股票都有<span class="hl">流通盘上限</span>，买到上限后该股不能再买——股市收益因此有天花板，闲钱填满后请转向员工与产业线。<br>
    📉 分红是<span class="hl">固定收益率</span>，不随全局倍率膨胀；股市的<span class="hl">倍率型</span>收益来自「分散持仓加成」（每种 +2%，最多 +8%）。<br>
    🌈 <span class="hl">分散持仓加成</span>：每多持有一种不同股票，全局收益 +2%（最多 4 种 +8%）。""",
    tag="行情说明：固定收益率说明",
)

rep(
    """    ⑤ 交易次数 ${m.trades} 次 ｜ 盈利卖出 ${m.wins} 次 ｜ 累计盈亏 ¥${fmt(m.profit)} ｜ 累计分红 ¥${fmt(m.dividends || 0)}。<br>""",
    """    ⑤ 交易次数 ${m.trades} 次 ｜ 盈利卖出 ${m.wins} 次 ｜ 累计盈亏 ¥${fmt(m.profit)} ｜ 累计分红 ¥${fmt(m.dividends || 0)}。<br>
    ⑤' 当前每秒分红 ¥${fmt(marketDividend())}（固定收益率，不吃全局倍率）。<br>""",
    tag="投资心得：分红实时值",
)

# ─────────────────────────────────────────────────────────────
# 4) 数据页「分红」相关口径同步
# ─────────────────────────────────────────────────────────────
rep(
    """    <div class="metric"><div class="v">¥${fmt(offHour)}</div><div class="k">离线 1 小时</div></div>""",
    """    <div class="metric"><div class="v">¥${fmt(offHour)}</div><div class="k">离线 1 小时</div></div>""",
    tag="离线预估（占位）",
)

# 离线上限说明：分红不再随倍率放大，离线预估的组成不变，无需改动数值
# ─────────────────────────────────────────────────────────────
# 5) 全局加成来源里补上「分散持仓」，让玩家看得到股市的倍率型收益
#    （已在 patch_v111_ui.py 中加入，此处确保文案与实现一致）
rep(
    """    <div class="metric"><div class="v">+${Math.round(marketDiversifyBonus() * 100)}%</div><div class="k">分散持仓（${marketDistinctHeld()} 种）</div></div>""",
    """    <div class="metric"><div class="v">+${Math.round(marketDiversifyBonus() * 100)}%</div><div class="k">分散持仓（${marketDistinctHeld()} 种股票）</div></div>""",
    tag="分散持仓加成文案",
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
