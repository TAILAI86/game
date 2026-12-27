#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""金币工厂 v1.11.0 —— 核心逻辑与数值补丁（第 1 部分）

用法：python _dev/patch_v111_core.py
先把所有替换收集起来、统一校验锚点命中次数，全部通过后才一次性写文件 ——
避免"改了一半才发现后面的锚点对不上"，留下半成品。

本部分修���的缺陷（均由 _dev/probe.js / probe2.js 实测确认）：
  D1  多标签页合并把整个 market 取一侧 → 另一页买的股票整段丢失
  D2  sellRefund 漏乘 perkDiscount() → 打折天赋下返还 78.8%（标称 60%）
  D3  限价买单余额不足时被静默撤单 → 委托无故消失
  D4  收入来源把「分红」与「差价」混为一条 → 拆成两条，正好凑成 8 条线
  D5  offlineBest 未含股票分红
  D8  限价卖出无法指定股数
  D16 数值平衡：股息回本 250~714 秒，被员工升级碾压 5~14 倍；持股数无上限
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
# D16-a：重标定股息率 + 引入「流通盘上限」
#
#   探针实测：股息 = 股价 × div/秒 → 回本 = 1/div = 250~714 秒，
#   而最优员工升级回本仅 50 秒 → 理性玩家永远不会买股票；
#   同时持股数没有上限，收益随本金无界线性膨胀，中后期会盖掉整个商店体系。
#
#   解法：
#   1) ��息率重标定到「回本 63~125 秒」区间 —— 与员工升级的边际回本同量级，
#      早期（员工第 1~3 级，最便宜）仍略优于股票，中后期（员工越买越贵）
#      股票反超，于是"买不买股票"成为一个随阶段变化的真实决策。
#   2) 每支股票加流通盘上限（float cap）→ 收益有天花板，
#      资金填满后必须回流到员工/产业线，保住「两条产出线」的设计铁律。
#   3) 加「分散持仓加成」：每多持一种不同股票，全局收益 +2%（最多 4 种 +8%）
#      → 让"多买几种"有回报，与「四线布局」成就呼应。
# ─────────────────────────────────────────────────────────────
rep(
    """const MKT_HIST_MAX = 240;
const MARKET_ASSETS = [
  { id: 'ma1', name: '深空矿业', ico: '🚀', base: 100,  vol: 0.030, div: 0.0022, desc: '波动大、分红高，开采深空陨石矿' },
  { id: 'ma2', name: '奶茶连锁', ico: '🧋', base: 60,   vol: 0.018, div: 0.0040, desc: '稳健现金牛，回本慢但从不缺席' },
  { id: 'ma3', name: '蓝天航空', ico: '✈️', base: 240,  vol: 0.026, div: 0.0018, desc: '周期性强，牛市一飞冲天' },
  { id: 'ma4', name: '坦克工坊', ico: '🛡', base: 800,  vol: 0.042, div: 0.0014, desc: '订单驱动，波动最剧烈' },
];""",
    """const MKT_HIST_MAX = 240;
// 流通盘上限（cap）：每股最多能持有多少股 —— 给股市收益设一个天花板。
// 填满之后资金必须回流到员工/产业线，避免「第四条收入线」反客为主吞掉整个经济系统。
// 股息率 div 的单位是「当前股价的百分比/秒」，因此回本 = 1/div 秒，与股价高低无关。
const MARKET_ASSETS = [
  { id: 'ma1', name: '深空矿业', ico: '🚀', base: 100,  vol: 0.030, div: 0.0110, cap: 6000,  desc: '开采深空陨石矿，分红高、波动也大' },
  { id: 'ma2', name: '奶茶连锁', ico: '🧋', base: 60,   vol: 0.018, div: 0.0080, cap: 12000, desc: '稳健现金牛，回本慢但从不缺席' },
  { id: 'ma3', name: '蓝天航空', ico: '✈️', base: 240,  vol: 0.026, div: 0.0095, cap: 2500,  desc: '周期性强，牛市一飞冲天' },
  { id: 'ma4', name: '坦克工坊', ico: '🛡', base: 800,  vol: 0.042, div: 0.0160, cap: 750,   desc: '订单驱动，波动最剧烈、分红也最高' },
];""",
    tag="D16-a 资产表：股息重标定 + 流通盘上限",
)

# ─────────────────────────────────────────────────────────────
# D4：把「分红」与「卖出差价」拆成两条收入来源
#
#   探针实测：mktDoSell（差价）与 marketPayDividend（分红）都写进 addSource('market')，
#   拆解图无法区分二者 —— 而这两者的性质完全不同（一个是手艺，一个是持仓）。
#   拆开之后收入来源正好是 8 条，成就「八线全开」终于名副其实。
# ─────────────────────────────────────────────────────────────
rep(
    """  { id: 'checkin', name: '📅 签到',  color: '#a855f7' },
  { id: 'market',  name: '📈 分红',  color: '#06b6d4' },
];""",
    """  { id: 'checkin', name: '📅 签到',  color: '#a855f7' },
  { id: 'div',     name: '📈 分红',  color: '#06b6d4' },
  { id: 'gain',    name: '💱 差价',  color: '#8b5cf6' },
];""",
    tag="D4 收入来源：分红 / 差价 拆成两条",
)

# 成就：新增 2 条 + 修正「八线全开」文案
rep(
    """  { id: 'a39',name: '四线布局', cond: s => marketDistinctHeld() >= 4, prog: () => marketDistinctHeld() / 4 },
];""",
    """  { id: 'a39',name: '四线布局', cond: s => marketDistinctHeld() >= 4, prog: () => marketDistinctHeld() / 4 },
  { id: 'a40',name: '满仓专家', cond: s => (s.floatQuest || 0) >= 3, prog: s => (s.floatQuest || 0) / 3 },
  { id: 'a41',name: '差价猎手', cond: s => (s.profitQuest || 0) >= 1e6, prog: s => (s.profitQuest || 0) / 1e6 },
];""",
    tag="成就 +2（满仓专家 / 差价猎手）",
)

rep(
    """  a39: { cat: 'market',   ico: '🧺', desc: '同时持有 4 种不同股票' },
};""",
    """  a39: { cat: 'market',   ico: '🧺', desc: '同时持有 4 种不同股票' },
  a40: { cat: 'market',   ico: '📦', desc: '累计 3 次把股票买到流通盘上限' },
  a41: { cat: 'market',   ico: '💱', desc: '通过低买高卖累计赚取差价 ¥100 万' },
};""",
    tag="成就说明 +2",
)

# 每日任务：加一条「把股票买到流通盘上限」
rep(
    """  { id: 'q_lexec',  name: '自动成交', ico: '⚡', desc: '限价委托自动成交 2 次', target: 2, stat: 'limitQuest' },
];""",
    """  { id: 'q_lexec',  name: '自动成交', ico: '⚡', desc: '限价委托自动成交 2 次', target: 2, stat: 'limitQuest' },
  { id: 'q_float',  name: '满仓操作', ico: '📦', desc: '把任意一只股票买到流通盘上限', target: 1, stat: 'floatQuest' },
];""",
    tag="任务池 +1（满仓操作）",
)

# 状态：新增 floatQuest
rep(
    """  limitSet: 0,
  limitQuest: 0,
  rev: 0,
  savedAt: 0,
};""",
    """  limitSet: 0,
  limitQuest: 0,
  floatQuest: 0,
  rev: 0,
  savedAt: 0,
};""",
    tag="state 初始字面量 +floatQuest",
)

rep(
    """    limitSet: 0, limitQuest: 0,
    rev: 0, savedAt: 0
  };
}""",
    """    limitSet: 0, limitQuest: 0, floatQuest: 0,
    rev: 0, savedAt: 0
  };
}""",
    tag="defaultState +floatQuest",
)

rep(
    """  for (const k of ['clickQuest','buyQuest','critQuest','earnQuest','staffQuest','msQuest','tradeQuest','profitQuest','holdQuest','divQuest','chTrades','limitSet','limitQuest','lifeClicks','lifeBuys','lifeStaff']) {""",
    """  for (const k of ['clickQuest','buyQuest','critQuest','earnQuest','staffQuest','msQuest','tradeQuest','profitQuest','holdQuest','divQuest','chTrades','limitSet','limitQuest','floatQuest','lifeClicks','lifeBuys','lifeStaff']) {""",
    tag="ensureFields 数值白名单 +floatQuest",
)

rep(
    """  state.limitSet = 0;
  state.limitQuest = 0;
  const seed = questSeed();""",
    """  state.limitSet = 0;
  state.limitQuest = 0;
  state.floatQuest = 0;
  const seed = questSeed();""",
    tag="每日任务重置 +floatQuest",
)

rep(
    """    case 'limitQuest': return state.limitQuest || 0;
    default: return 0;""",
    """    case 'limitQuest': return state.limitQuest || 0;
    case 'floatQuest': return state.floatQuest || 0;
    default: return 0;""",
    tag="questProgress +floatQuest",
)

rep(
    """                 tradeQuest: 1.1, profitQuest: 1.3, holdQuest: 1.0, divQuest: 1.2,
                 limitSet: 1.0, limitQuest: 1.4 }[q.stat] || 1;""",
    """                 tradeQuest: 1.1, profitQuest: 1.3, holdQuest: 1.0, divQuest: 1.2,
                 limitSet: 1.0, limitQuest: 1.4, floatQuest: 1.5 }[q.stat] || 1;""",
    tag="questReward 系数表 +floatQuest",
)

rep(
    """  for (const k of ['clickQuest','buyQuest','critQuest','earnQuest','staffQuest','msQuest','tradeQuest','profitQuest','holdQuest','divQuest']) {
    const dv = Number(disk[k]);""",
    """  for (const k of ['clickQuest','buyQuest','critQuest','earnQuest','staffQuest','msQuest','tradeQuest','profitQuest','holdQuest','divQuest','floatQuest']) {
    const dv = Number(disk[k]);""",
    tag="多标签页合并 +floatQuest",
)

# ─────────────────────────────────────────────────────────────
# 分散持仓加成：让"多买几种股票"有回报（与「四线布局」成就呼应）
# ─────────────────────────────────────────────────────────────
rep(
    """function marketDistinctHeld() {
  const m = state.market;
  if (!m) return 0;
  let n = 0;
  for (const a of MARKET_ASSETS) if ((m.holds[a.id] || 0) > 0) n++;
  return n;
}""",
    """function marketDistinctHeld() {
  const m = state.market;
  if (!m) return 0;
  let n = 0;
  for (const a of MARKET_ASSETS) if ((m.holds[a.id] || 0) > 0) n++;
  return n;
}
// 分散持仓加成：每多持有一种不同股票，全局收益 +2%（最多 4 种 = +8%）。
// 有了它，"把闲钱分到几只票上"本身就是一种策略，而不是纯流动性浪费。
const MKT_DIVERSIFY_PER = 0.02;
function marketDiversifyBonus() {
  return MKT_DIVERSIFY_PER * marketDistinctHeld();
}
// 流通盘余量：还能再买多少股（已满则返回 0）
function mktCapRoom(a) {
  const m = ensureMarket(state.market);
  state.market = m;
  const cap = a.cap || Infinity;
  return Math.max(0, cap - (m.holds[a.id] || 0));
}
function mktCapUsed(a) {
  const m = state.market;
  if (!m) return 0;
  const cap = a.cap || Infinity;
  if (!isFinite(cap)) return 0;
  return Math.min(1, (m.holds[a.id] || 0) / cap);
}""",
    tag="分散持仓加成 + 流通盘余量",
)

rep(
    """  const chain = multBonus();
  let m = prestigeMult * achMult * msMult * pkMult * sage * chain;""",
    """  const chain = multBonus();
  const diversify = 1 + marketDiversifyBonus();
  let m = prestigeMult * achMult * msMult * pkMult * sage * chain * diversify;""",
    tag="globalMult 接入分散加成",
)

# ─────────────────────────────────────────────────────────────
# D1：多标签页合并改为「逐股合并」
#
#   探针实测：内存侧持 ma1=2 股、磁盘侧持 ma2=5 股，合并后 holds 变成 {ma2:5}
#   —— ma1 的持仓连同成本整段消失，等于凭空吃掉玩家一笔钱。
#   改成：逐股取「双方中持股更多的一侧」（含对应成本），
#   两页各买各的股票都能保住，不会再有一边被整段丢弃。
# ─────────────────────────────────────────────────────────────
rep(
    """    const takeDisk = (dsk.held || 0) > (mem.held || 0);
    const merged = takeDisk ? dsk : mem;
    merged.trades  = Math.max(mem.trades || 0, dsk.trades || 0);""",
    """    // 逐股合并：取双方中该股持股更多的一侧（含对应成本）。
    // 早先的实现是「整个 market 取一侧」，另一页买的股票会连本带利全部消失。
    const merged = mem;
    for (const a of MARKET_ASSETS) {
      const mh = mem.holds[a.id] || 0;
      const dh = dsk.holds[a.id] || 0;
      if (dh > mh) {
        merged.holds[a.id] = dh;
        merged.cost[a.id] = dsk.cost[a.id] || 0;
      }
    }
    merged.held = 0;
    for (const a of MARKET_ASSETS) merged.held += (merged.holds[a.id] || 0);
    merged.trades  = Math.max(mem.trades || 0, dsk.trades || 0);""",
    tag="D1 多标签页逐股合并",
)

# ─────────────────────────────────────────────────────────────
# D2：卖出返还与 cost() 严格同口径（含「批量议价」折扣）
#
#   探针实测：满级批量议价（-24%）下，第 4 级实付 ¥118，卖出返还 ¥93 → 78.8%。
#   原因：cost() 乘了 perkDiscount()，sellRefund() 没乘。
#   修正后返还恒为「该级真实投入 × 60%」，倒卖不可能获利。
# ─────────────────────────────────────────────────────────────
rep(
    """  const g = Math.max(1.0001, u.growth * perkGrowth());
  const paid = Math.floor(u.baseCost * Math.pow(g, n - 1));
  return Math.floor(paid * 0.6);""",
    """  const g = Math.max(1.0001, u.growth * perkGrowth());
  // 必须与 cost() 同口径：cost() 里还乘了 perkDiscount()（批量议价），
  // 这里漏乘会让打折天赋下的返还比例高达 78.8%，与"返还 60%"的承诺不符。
  const paid = Math.floor(u.baseCost * Math.pow(g, n - 1) * perkDiscount());
  return Math.floor(paid * 0.6);""",
    tag="D2 卖出返还真口径",
)

# ─────────────────────────────────────────────────────────────
# D3 + D8：限价委托 —— 余额不足保留委托、卖出可指定股数
#
#   D3：探针实测余额为 0 时触价成交失败，委托却被撤掉（o.buy = 0），
#       玩家还没攒够钱的委托凭空消失。现在失败时保留委托，等钱够了再成交。
#   D8：卖出限价此前固定清仓（mktDoSell(a, 0)），无法只卖一部分。
# ─────────────────────────────────────────────────────────────
rep(
    """function setLimitOrder(a, buy, sell, qty) {
  if (chHas('noInvest')) { addLog('⚠️ 本挑战禁止投资，无法设置限价委托。'); return; }
  if (!chStockAllowed(a)) { addLog('⚠️ 本挑战限选股池，' + a.name + ' 不在池内，无法挂单。'); return; }
  const m = ensureMarket(state.market);
  const o = m.orders[a.id] || { buy: 0, sell: 0, qty: 1 };
  const nb = (isFinite(buy) && buy > 0) ? Math.round(buy) : 0;
  const ns = (isFinite(sell) && sell > 0) ? Math.round(sell) : 0;
  o.buy = nb;
  o.sell = ns;
  o.qty = (isFinite(qty) && qty >= 1) ? Math.floor(qty) : 1;
  m.orders[a.id] = o;""",
    """function setLimitOrder(a, buy, sell, qty, sellQty) {
  if (chHas('noInvest')) { addLog('⚠️ 本挑战禁止投资，无法设置限价委托。'); return; }
  if (!chStockAllowed(a)) { addLog('⚠️ 本挑战限选股池，' + a.name + ' 不在池内，无法挂单。'); return; }
  const m = ensureMarket(state.market);
  const o = m.orders[a.id] || { buy: 0, sell: 0, qty: 1, sellQty: 0 };
  const nb = (isFinite(buy) && buy > 0) ? Math.round(buy) : 0;
  const ns = (isFinite(sell) && sell > 0) ? Math.round(sell) : 0;
  o.buy = nb;
  o.sell = ns;
  o.qty = (isFinite(qty) && qty >= 1) ? Math.floor(qty) : 1;
  o.sellQty = (isFinite(sellQty) && sellQty >= 1) ? Math.floor(sellQty) : 0;  // 0 = 全部卖出
  o.warn = 0;
  m.orders[a.id] = o;""",
    tag="D3/D8 setLimitOrder 支持卖出股数",
)

rep(
    """    if (o.buy > 0 && price <= o.buy) {
      const limit = o.buy;
      const n = mktDoBuy(a, o.qty || 1);
      o.buy = 0;   // 一次性委托：成交或失败都撤单，避免每 2 秒反复刷屏
      fired = true;
      if (n > 0) {
        state.limitQuest = (state.limitQuest || 0) + 1;
        addLog('⏱ 限价买入 ' + a.name + ' ' + n + ' 股 @ ¥' + fmt(price) + '（委托价 ≤ ¥' + fmt(limit) + '）');
        SFX.buy();
      } else {
        addLog('⏱ 限价买入 ' + a.name + ' 失败：余额不足，委托已撤销。');
      }
    }
    if (o.sell > 0 && price >= o.sell) {
      const limit = o.sell;
      const r = mktDoSell(a, 0);
      if (r) {
        o.sell = 0;
        state.limitQuest = (state.limitQuest || 0) + 1;
        fired = true;
        addLog('⏱ 限价卖出 ' + a.name + ' ' + r.n + ' 股 @ ¥' + fmt(price) + '（委托价 ≥ ¥' + fmt(limit) + '），盈亏 ¥' + fmt(r.gain));
        SFX.event();
      }
    }""",
    """    if (o.buy > 0 && price <= o.buy) {
      const limit = o.buy;
      // 余额不足或流通盘已满时**保留委托**，等条件满足再成交 ——
      // 早先的实现无论如何都执行 o.buy = 0，玩家还没攒够钱的委托直接消失。
      const room = mktCapRoom(a);
      if (room <= 0) {
        if (!o.warn) { o.warn = 1; addLog('⏱ 限价买入 ' + a.name + ' 暂挂：流通盘已满，委托保留待成交。'); }
        continue;
      }
      const n = mktDoBuy(a, o.qty || 1);
      if (n <= 0) {
        if (!o.warn) { o.warn = 1; addLog('⏱ 限价买入 ' + a.name + ' 暂挂：余额不足，委托保留待成交。'); }
        continue;
      }
      o.buy = 0;
      o.warn = 0;
      fired = true;
      state.limitQuest = (state.limitQuest || 0) + 1;
      addLog('⏱ 限价买入 ' + a.name + ' ' + n + ' 股 @ ¥' + fmt(price) + '（委托价 ≤ ¥' + fmt(limit) + '）');
      SFX.buy();
    }
    if (o.sell > 0 && price >= o.sell) {
      const limit = o.sell;
      const r = mktDoSell(a, (o.sellQty > 0) ? o.sellQty : 0);
      if (r) {
        o.sell = 0;
        o.warn = 0;
        state.limitQuest = (state.limitQuest || 0) + 1;
        fired = true;
        addLog('⏱ 限价卖出 ' + a.name + ' ' + r.n + ' 股 @ ¥' + fmt(price) + '（委托价 ≥ ¥' + fmt(limit) + '），盈亏 ¥' + fmt(r.gain));
        SFX.event();
      }
    }""",
    tag="D3/D8 限价委托：保留委托 + 卖出股数",
)

# ensureMarket 归一化订单对象时也要保留 sellQty / warn
rep(
    """      od.buy = isFinite(bv) && bv > 0 ? bv : 0;
      od.sell = isFinite(sv) && sv > 0 ? sv : 0;
      od.qty = isFinite(qv) && qv >= 1 ? Math.floor(qv) : 1;
      m.orders[a.id] = od;""",
    """      od.buy = isFinite(bv) && bv > 0 ? bv : 0;
      od.sell = isFinite(sv) && sv > 0 ? sv : 0;
      od.qty = isFinite(qv) && qv >= 1 ? Math.floor(qv) : 1;
      od.sellQty = isFinite(Number(od.sellQty)) && od.sellQty >= 1 ? Math.floor(od.sellQty) : 0;
      od.warn = od.warn ? 1 : 0;
      m.orders[a.id] = od;""",
    tag="ensureMarket 订单字段归一化",
)

# ─────────────────────────────────────────────────────────────
# D16-b：买入受流通盘上限约束 + 满仓计数
# ─────────────────────────────────────────────────────────────
rep(
    """  const want = Math.max(1, Math.floor(qty || 1));
  const affordable = Math.floor(state.money / cost);
  const n = Math.min(want, affordable);
  if (n <= 0) return 0;
  state.money -= cost * n;
  m.holds[a.id] = (m.holds[a.id] || 0) + n;
  m.cost[a.id] = (m.cost[a.id] || 0) + cost * n;
  m.trades = (m.trades || 0) + 1;""",
    """  const want = Math.max(1, Math.floor(qty || 1));
  const affordable = Math.floor(state.money / cost);
  const room = Math.max(0, (a.cap || Infinity) - (m.holds[a.id] || 0));  // 流通盘余量：防止收益无界膨胀
  const n = Math.min(want, affordable, room);
  if (n <= 0) return 0;
  state.money -= cost * n;
  m.holds[a.id] = (m.holds[a.id] || 0) + n;
  m.cost[a.id] = (m.cost[a.id] || 0) + cost * n;
  m.trades = (m.trades || 0) + 1;
  // 刚把某只股票买到流通盘上限 → 记一次「满仓」（成就 / 每日任务用）
  const cap = a.cap || Infinity;
  if (isFinite(cap) && (m.holds[a.id] || 0) >= cap && room <= n) {
    state.floatQuest = (state.floatQuest || 0) + 1;
    addLog('📦 ' + a.name + ' 已买满流通盘（' + fmt(cap) + ' 股上限），后续资金该投去别处了。');
  }""",
    tag="D16-b 买入受流通盘约束 + 满仓计数",
)

# D4：差价记入 'gain'，分红记入 'div'
rep(
    """    state.earnQuest = (state.earnQuest || 0) + gain;
    addSource('market', gain);
  }
  m.holds[a.id] = held - n;""",
    """    state.earnQuest = (state.earnQuest || 0) + gain;
    addSource('gain', gain);   // 低买高卖的差价 —— 与「分红」分开记账
  }
  m.holds[a.id] = held - n;""",
    tag="D4 差价记入 gain",
)

rep(
    """  m.dividends = (m.dividends || 0) + gain;
  state.market = m;
  addSource('market', gain);
  return gain;""",
    """  m.dividends = (m.dividends || 0) + gain;
  state.market = m;
  addSource('div', gain);   // 持股分红 —— 与「差价」分开记账
  return gain;""",
    tag="D4 分红记入 div",
)

# D5：offlineBest 要含分红（成就 a9 文案是「单次离线收益」）
rep(
    """  if (divGain > 0) {
    state.divQuest = (state.divQuest || 0) + divGain;
    const mk = ensureMarket(state.market);
    mk.dividends = (mk.dividends || 0) + divGain;
    state.market = mk;
  }""",
    """  if (divGain > 0) {
    state.divQuest = (state.divQuest || 0) + divGain;
    const mk = ensureMarket(state.market);
    mk.dividends = (mk.dividends || 0) + divGain;
    state.market = mk;
    addSource('div', divGain);
  }""",
    tag="D5 离线分红记入收入来源",
)

rep(
    """  if (gain > state.offlineBest) state.offlineBest = gain;""",
    """  // 成就 a9 是「单次离线收益」，必须把分红也算进去，
  // 否则纯靠持股离线躺赚的玩家永远拿不到这个成就。
  if (all > state.offlineBest) state.offlineBest = all;""",
    tag="D5 offlineBest 含分红",
)

# 旧存档迁移：老版把分红与差价都记在 'market' 里，整体归入 'div'
rep(
    """  if (!s.src || typeof s.src !== 'object' || Array.isArray(s.src)) s.src = {};
  for (const k in s.src) {""",
    """  if (!s.src || typeof s.src !== 'object' || Array.isArray(s.src)) s.src = {};
  // 旧存档把分红与差价都记在 'market' 一条里，v1.11.0 拆成 'div' / 'gain'。
  // 无法还原历史拆分比例，旧值整体归入 'div'（分红是持续性的，占比更高）。
  if (s.src.market !== undefined && s.src.div === undefined && s.src.gain === undefined) {
    s.src.div = Number(s.src.market) || 0;
    delete s.src.market;
  }
  for (const k in s.src) {""",
    tag="旧存档 src.market 迁移",
)

rep(
    """  if (!s.srcDays || typeof s.srcDays !== 'object' || Array.isArray(s.srcDays)) s.srcDays = {};
  for (const dk in s.srcDays) {
    const dd = s.srcDays[dk];
    if (!dd || typeof dd !== 'object' || Array.isArray(dd)) { delete s.srcDays[dk]; continue; }""",
    """  if (!s.srcDays || typeof s.srcDays !== 'object' || Array.isArray(s.srcDays)) s.srcDays = {};
  for (const dk in s.srcDays) {
    const dd = s.srcDays[dk];
    if (!dd || typeof dd !== 'object' || Array.isArray(dd)) { delete s.srcDays[dk]; continue; }
    if (dd.market !== undefined && dd.div === undefined && dd.gain === undefined) {
      dd.div = Number(dd.market) || 0;
      delete dd.market;
    }""",
    tag="旧存档 srcDays.market 迁移",
)

# ─────────────────────────────────────────────────────────────
# 智能投资：跳过流通盘已满的股票
# ─────────────────────────────────────────────────────────────
rep(
    """  const arr = MARKET_ASSETS.filter(a => chStockAllowed(a) && state.money >= marketBuyPrice(a));
  if (!arr.length) return null;""",
    """  const arr = MARKET_ASSETS.filter(a => chStockAllowed(a) && mktCapRoom(a) > 0 && state.money >= marketBuyPrice(a));
  if (!arr.length) return null;""",
    tag="智能投资跳过满仓股",
)

# 买入入口都要提示「流通盘已满」
rep(
    """  const cost = marketBuyPrice(a);
  if (!(cost > 0)) return 0;
  // 算术求可买股数，绝不用逐股扣款的 while 循环：""",
    """  const cost = marketBuyPrice(a);
  if (!(cost > 0)) return 0;
  if ((a.cap || Infinity) - (m.holds[a.id] || 0) <= 0) { addLog('📦 ' + a.name + ' 流通盘已满，无法再买入。'); return 0; }
  // 算术求可买股数，绝不用逐股扣款的 while 循环：""",
    tag="买入入口提示满仓",
)

# ─────────────────────────────────────────────────────────────
# D12/D13：成就页重绘 —— 性能 + 数据陈旧
#
#   探针实测：10 次点击触发 renderAch() 10 次（每次重建 39 张成就卡片），
#   而 switchTab('ach') 反而一次都不调 —— 切到成就页看到的可能是旧数据。
#   改成：refresh() 只在成就页可见时才重绘；切页时主动重绘一次。
# ─────────────────────────────────────────────────────────────
rep(
    """function refresh() {
  checkAch();
  checkMilestones();
  renderMoney();
  updateShopState();
  renderAch();
}""",
    """function refresh() {
  checkAch();
  checkMilestones();
  renderMoney();
  updateShopState();
  // 成就页有 39 张卡片，每次点击都全量重建纯属浪费 —— 只在成就页可见时才重绘
  const achTab = $('tab-ach');
  if (achTab && achTab.style.display !== 'none') renderAch();
}""",
    tag="D12 成就页按需重绘",
)

rep(
    """  if (name === 'prestige') renderPrestige();
  if (name === 'checkin') renderCheckin();""",
    """  if (name === 'ach') renderAch();
  if (name === 'prestige') renderPrestige();
  if (name === 'checkin') renderCheckin();""",
    tag="D13 切到成就页主动重绘",
)

# 主循环：成就页可见时定期刷新进度条
rep(
    """  if (tickCount % 3 === 0 && document.getElementById('tab-quest').style.display !== 'none') renderQuests();""",
    """  if (tickCount % 3 === 0 && document.getElementById('tab-quest').style.display !== 'none') renderQuests();
  if (tickCount % 3 === 0 && document.getElementById('tab-ach').style.display !== 'none') renderAch();""",
    tag="主循环定期刷新成就页",
)

# ─────────────────────────────────────────────────────────────
# 「八线全开」文案同步（收入来源现在是 8 条）
# ─────────────────────────────────────────────────────────────
rep(
    """  a34: { cat: 'wealth',   ico: '🌐', desc: '同时激活全部 7 条收入线' },""",
    """  a34: { cat: 'wealth',   ico: '🌐', desc: '同时激活全部 8 条收入线' },""",
    tag="a34 文案：8 条收入线",
)

rep(
    """    已激活 <b>${incomeSourcesCount()}</b> / ${INCOME_SOURCES.length} 条收入线（成就「财源广进」需要 ≥ 4 条，「八线全开」需要全部 7 条）。""",
    """    已激活 <b>${incomeSourcesCount()}</b> / ${INCOME_SOURCES.length} 条收入线（成就「财源广进」需要 ≥ 4 条，「八线全开」需要全部 ${INCOME_SOURCES.length} 条）。""",
    tag="收入来源说明文案",
)

# 成就页导语：分类数从九改十（ACH_CATS 本来就有 10 类）
rep(
    """成就覆盖「点击 / 经营 / 暴击 / 财富 / 团队 / 离线 / 重生 / 奇遇 / 天赋」九大玩法""",
    """成就覆盖「点击 / 经营 / 暴击 / 财富 / 团队 / 离线 / 重生 / 奇遇 / 天赋 / 投资」十大玩法""",
    tag="成就页导语：十大玩法",
)


# ═════════════════════════════════════════════════════════════
# 校验全部锚点，全部通过才写文件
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

print("✅ 已应用 %d 处改动：%d → %d 字节（+%d）" % (len(EDITS), ORIG_LEN, len(S), len(S) - ORIG_LEN))
for old, new, count, tag in EDITS:
    print("   · " + tag)
