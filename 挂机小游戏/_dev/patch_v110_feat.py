#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""金币工厂 v1.10.0 —— 新玩法补丁（第 2 部分：限价委托 / 股池挑战 / 数据面板）

用法：python _dev/patch_v110_feat.py

关键设计：
  · 所有替换先统一校验锚点命中次数，全部通过才一次性写文件（避免半成品）
  · 函数级替换用「按函数名定位 + 顶层花括号配平」自动取原文，
    不手抄中文/emoji，从根上杜绝锚点对不上的问题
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
    """文本级替换。"""
    EDITS.append(("text", old, new, count, tag or old[:40]))


def rep_func(name, new_body, tag=""):
    """函数级替换：自动取出原函数全文作为锚点，只要求新函数名一致。"""
    start = S.find("function %s(" % name)
    if start < 0:
        raise SystemExit("找不到函数 %s" % name)
    # 从 start 起做花括号配平，跳过字符串/模板串/注释里的括号
    i = S.index("{", start)
    depth = 0
    j = i
    n = len(S)
    while j < n:
        c = S[j]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                break
        elif c in "\"'`":
            q = c
            j += 1
            while j < n and S[j] != q:
                if S[j] == "\\":
                    j += 1
                j += 1
        elif c == "/" and j + 1 < n and S[j + 1] == "/":
            while j < n and S[j] != "\n":
                j += 1
        elif c == "/" and j + 1 < n and S[j + 1] == "*":
            j = S.find("*/", j) + 2
        j += 1
    if depth != 0:
        raise SystemExit("函数 %s 花括号不配平" % name)
    old = S[start:j + 1]
    EDITS.append(("text", old, new_body, 1, tag or ("func " + name)))


def rep_block(start_marker, end_marker, new_block, tag=""):
    """块级替换：从 start_marker 起，到 end_marker 结束（不含 end_marker）。"""
    a = S.find(start_marker)
    if a < 0:
        raise SystemExit("找不到起始标记: %s" % start_marker[:60])
    b = S.find(end_marker, a)
    if b < 0:
        raise SystemExit("找不到结束标记: %s" % end_marker[:60])
    old = S[a:b]
    EDITS.append(("text", old, new_block, 1, tag or start_marker[:40]))


# ═════════════════════════════════════════════════════════════
# A. CSS：限价委托 UI
# ═════════════════════════════════════════════════════════════
rep(
    """  .sub-card .mbtns { display: flex; gap: 6px; margin-top: 4px; flex-wrap: wrap; }
  .sub-card .mbtns .sb { flex: 1 1 auto; min-width: 56px; }""",
    """  .sub-card .mbtns { display: flex; gap: 6px; margin-top: 4px; flex-wrap: wrap; }
  .sub-card .mbtns .sb { flex: 1 1 auto; min-width: 56px; }
  /* 限价委托：折叠区 + 数字输入，窄屏下靠 flex-wrap 换行，绝不横向溢出 */
  .mkt-ord { margin-top: 6px; border-top: 1px dashed var(--border); padding-top: 6px; }
  .mkt-ord > summary { cursor: pointer; font-size: 11px; font-weight: 700; color: var(--muted); list-style: none; user-select: none; }
  .mkt-ord > summary::-webkit-details-marker { display: none; }
  .mkt-ord > summary::before { content: '\\25B8 '; }
  .mkt-ord[open] > summary::before { content: '\\25BE '; }
  .mkt-ord > summary:hover { color: var(--text); }
  .mo-row { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-top: 6px; }
  .mo-row label { font-size: 11px; color: var(--muted); display: flex; align-items: center; gap: 3px; flex: 0 1 auto; min-width: 0; }
  .mo-in { flex: 1 1 56px; width: 100%; min-width: 0; max-width: 96px; box-sizing: border-box;
           border: 1px solid var(--border); border-radius: 7px; padding: 5px 6px; font-size: 12px;
           font-family: inherit; background: var(--panel); color: var(--text); }
  .mo-in:focus { outline: 2px solid var(--gold); outline-offset: 1px; }
  html[data-theme="dark"] .mo-in { background: #232838; }
  .mo-row .sb { flex: 0 0 auto; padding: 5px 10px; font-size: 11px; border-radius: 7px; }""",
    tag="A1 限价委托 CSS",
)

# ═════════════════════════════════════════════════════════════
# B. 挑战：新增第 7 个挑战「蓝筹精选」（限定股票池）
# ═════════════════════════════════════════════════════════════
rep(
    """  { id: 'c6', name: '无股之徒', ico: '🚫', target: 5.6e10, limits: ['noInvest'],  reward: 0.09, desc: '禁止投资股票——没有分红、没有股价波动，纯靠自己的帝国冲刺 ¥560 亿' },
];""",
    """  { id: 'c6', name: '无股之徒', ico: '🚫', target: 5.6e10, limits: ['noInvest'],  reward: 0.09, desc: '禁止投资股票——没有分红、没有股价波动，纯靠自己的帝国冲刺 ¥560 亿' },
  { id: 'c7', name: '蓝筹精选', ico: '🏛', target: 5e10, limits: ['stockPool'], reward: 0.10, pool: ['ma1', 'ma3'], desc: '只能投资深空矿业与蓝天航空——把鸡蛋放进两个篮子，分红与差价都要精挑细选，冲刺 ¥500 亿' },
];""",
    tag="B1 新增挑战 c7 蓝筹精选",
)
rep(
    """  const map = { noMilestone: '里程碑失效', noAuto: '禁自动化', weakStart: '倍率×0.1', noCrit: '禁暴击', noOffline: '禁离线', noInvest: '禁投资' };""",
    """  const map = { noMilestone: '里程碑失效', noAuto: '禁自动化', weakStart: '倍率×0.1', noCrit: '禁暴击', noOffline: '禁离线', noInvest: '禁投资', stockPool: '限选股池' };""",
    tag="B2 限制名映射加 stockPool",
)
rep(
    """    const limitTxt = (c.limits.map(l => ({ noMilestone: '里程碑失效', noAuto: '禁自动化', weakStart: '倍率×0.1', noCrit: '禁暴击', noOffline: '禁离线', noInvest: '禁投资' }[l])).join('、'));""",
    """    const limitTxt = (c.limits.map(l => ({ noMilestone: '里程碑失效', noAuto: '禁自动化', weakStart: '倍率×0.1', noCrit: '禁暴击', noOffline: '禁离线', noInvest: '禁投资', stockPool: '限选股池' }[l])).join('、'));""",
    tag="B3 挑战卡片限制文案",
)
rep(
    """function chHas(lim) { return !!(state.challenge && CH_BY_ID[state.challenge] && CH_BY_ID[state.challenge].limits.includes(lim)); }""",
    """function chHas(lim) { return !!(state.challenge && CH_BY_ID[state.challenge] && CH_BY_ID[state.challenge].limits.includes(lim)); }
// 「蓝筹精选」类挑战：只有池内股票可以买（卖出永远允许，否则玩家会被锁死）
function chStockAllowed(a) {
  if (!state.challenge) return true;
  const c = CH_BY_ID[state.challenge];
  if (!c || !c.limits.includes('stockPool')) return true;
  return (c.pool || []).includes(a.id);
}
function chPoolNames() {
  const c = state.challenge ? CH_BY_ID[state.challenge] : null;
  if (!c || !c.limits.includes('stockPool')) return '';
  return (c.pool || []).map(id => (MKT_BY_ID[id] ? MKT_BY_ID[id].name : id)).join('、');
}""",
    tag="B4 股池判定函数",
)

# ═════════════════════════════════════════════════════════════
# C. 限价委托：状态、结算引擎
# ═════════════════════════════════════════════════════════════
rep(
    """function ensureMarket(m) {
  if (!m || typeof m !== 'object' || Array.isArray(m)) m = {};
  if (!m.prices || typeof m.prices !== 'object' || Array.isArray(m.prices)) m.prices = {};
  if (!m.holds  || typeof m.holds  !== 'object' || Array.isArray(m.holds))  m.holds  = {};""",
    """function ensureMarket(m) {
  if (!m || typeof m !== 'object' || Array.isArray(m)) m = {};
  if (!m.prices || typeof m.prices !== 'object' || Array.isArray(m.prices)) m.prices = {};
  if (!m.holds  || typeof m.holds  !== 'object' || Array.isArray(m.holds))  m.holds  = {};
  if (!m.orders || typeof m.orders !== 'object' || Array.isArray(m.orders)) m.orders = {};""",
    tag="C1 ensureMarket 初始化 orders",
)
rep(
    """    const c = Number(m.cost[a.id]);
    m.cost[a.id] = isFinite(c) && c > 0 ? c : 0;
    if (!Array.isArray(m.hist[a.id])) m.hist[a.id] = [];""",
    """    const c = Number(m.cost[a.id]);
    m.cost[a.id] = isFinite(c) && c > 0 ? c : 0;
    const od = m.orders[a.id];
    if (!od || typeof od !== 'object' || Array.isArray(od)) m.orders[a.id] = { buy: 0, sell: 0, qty: 1 };
    else {
      const bv = Number(od.buy), sv = Number(od.sell), qv = Number(od.qty);
      m.orders[a.id] = {
        buy: isFinite(bv) && bv > 0 ? bv : 0,
        sell: isFinite(sv) && sv > 0 ? sv : 0,
        qty: isFinite(qv) && qv >= 1 ? Math.floor(qv) : 1
      };
    }
    if (!Array.isArray(m.hist[a.id])) m.hist[a.id] = [];""",
    tag="C2 委托数据清洗",
)
rep(
    """    if (m.hist[a.id].length > 60) m.hist[a.id].splice(0, m.hist[a.id].length - 60);""",
    """    if (m.hist[a.id].length > MKT_HIST_MAX) m.hist[a.id].splice(0, m.hist[a.id].length - MKT_HIST_MAX);""",
    tag="C3 历史窗口常量",
)
rep(
    """const MARKET_ASSETS = [""",
    """// 价格历史采样点数：原来 60 点 × 每 2 秒 = 2 分钟，太短，撑不起「低买高卖」的判断
// 提到 240 点（8 分钟），玩家才有足够的高低点参考
const MKT_HIST_MAX = 240;
const MARKET_ASSETS = [""",
    tag="C4 历史窗口常量定义",
)
rep(
    """    const h = m.hist[a.id];
    h.push(p);
    if (h.length > 60) h.shift();
  }
  state.market = m;
}""",
    """    const h = m.hist[a.id];
    h.push(p);
    if (h.length > MKT_HIST_MAX) h.shift();
  }
  state.market = m;
  mktRunLimitOrders();
}""",
    tag="C5 价格波动后触发委托",
)

# —— 交易核心 + 委托引擎（插到 marketBuy 之前）——
rep_func(
    "marketBuy",
    """// —— 交易核心：买入 / 卖出 ——
// 手动买卖、批量买入、买满、一键清仓、限价委托全部走这两个函数，
// 保证「交易次数 / 成本 / 盈亏 / 任务计数」在任何入口下口径完全一致
function mktDoBuy(a, qty) {
  const m = ensureMarket(state.market);
  const cost = marketBuyPrice(a);
  const want = Math.max(1, Math.floor(qty || 1));
  let n = 0;
  while (n < want && state.money >= cost) { state.money -= cost; n++; }
  if (n <= 0) return 0;
  m.holds[a.id] = (m.holds[a.id] || 0) + n;
  m.cost[a.id] = (m.cost[a.id] || 0) + cost * n;
  m.trades = (m.trades || 0) + 1;
  state.market = m;
  state.tradeQuest = (state.tradeQuest || 0) + 1;
  if (state.challenge) state.chTrades = (state.chTrades || 0) + 1;
  updateHoldQuest();
  return n;
}
function mktDoSell(a, qty) {
  const m = ensureMarket(state.market);
  const held = m.holds[a.id] || 0;
  if (held <= 0) return null;
  const n = (qty > 0) ? Math.min(held, Math.floor(qty)) : held;
  const unit = marketSellPrice(a);
  const proceeds = unit * n;
  const basisTotal = m.cost[a.id] || 0;
  const basis = Math.round(basisTotal * n / held);
  const gain = proceeds - basis;
  state.money += proceeds;
  state.total += Math.max(0, gain);
  m.profit = (m.profit || 0) + gain;
  if (gain > 0) {
    m.wins = (m.wins || 0) + 1;
    state.profitQuest = (state.profitQuest || 0) + gain;
    state.earnQuest = (state.earnQuest || 0) + gain;
    addSource('market', gain);
  }
  m.holds[a.id] = held - n;
  m.cost[a.id] = basisTotal - basis;
  m.trades = (m.trades || 0) + 1;
  state.market = m;
  state.tradeQuest = (state.tradeQuest || 0) + 1;
  if (state.challenge) state.chTrades = (state.chTrades || 0) + 1;
  updateHoldQuest();
  return { n, proceeds, gain };
}

// —— 限价委托：设好价就不用盯着屏幕，行情触价自动成交 ——
// 买入限价：价格 ≤ 买价时买入指定股数（一次性，成交即撤销）
// 卖出限价：价格 ≥ 卖价时卖出该股全部持仓（一次性，成交即撤销）
function setLimitOrder(a, buy, sell, qty) {
  if (chHas('noInvest')) { addLog('⚠️ 本挑战禁止投资，无法设置限价委托。'); return; }
  if (!chStockAllowed(a)) { addLog('⚠️ 本挑战限选股池，' + a.name + ' 不在池内，无法挂单。'); return; }
  const m = ensureMarket(state.market);
  const o = m.orders[a.id] || { buy: 0, sell: 0, qty: 1 };
  const nb = (isFinite(buy) && buy > 0) ? Math.round(buy) : 0;
  const ns = (isFinite(sell) && sell > 0) ? Math.round(sell) : 0;
  o.buy = nb;
  o.sell = ns;
  o.qty = (isFinite(qty) && qty >= 1) ? Math.floor(qty) : 1;
  m.orders[a.id] = o;
  state.market = m;
  if (nb > 0 || ns > 0) {
    state.limitSet = (state.limitSet || 0) + 1;
    const parts = [];
    if (nb > 0) parts.push('买 ≤ ¥' + fmt(nb) + '（' + o.qty + ' 股）');
    if (ns > 0) parts.push('卖 ≥ ¥' + fmt(ns));
    addLog('⏱ 已挂限价委托：' + a.name + ' ' + parts.join(' ｜ '));
  } else {
    addLog('⏱ 已撤销 ' + a.name + ' 的限价委托。');
  }
  save();
  renderMarket();
}
function mktRunLimitOrders() {
  if (chHas('noInvest')) return;
  const m = ensureMarket(state.market);
  const orders = m.orders || {};
  let fired = false;
  for (const a of MARKET_ASSETS) {
    const o = orders[a.id];
    if (!o) continue;
    const price = marketPrice(a);
    if (o.buy > 0 && price <= o.buy) {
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
    }
  }
  if (fired) {
    state.market = m;
    refresh();
    renderMarket();
    save();
  }
}

// 行情区间高低点：给出「当前处在什么位置」的判断依据，低买高卖才不是盲猜
function marketRange(a) {
  const m = ensureMarket(state.market);
  const hist = m.hist[a.id] || [];
  if (hist.length < 4) return null;
  let lo = Infinity, hi = -Infinity;
  for (const v of hist) { if (v < lo) lo = v; if (v > hi) hi = v; }
  if (!(hi > lo)) return null;
  const p = marketPrice(a);
  const pos = Math.max(0, Math.min(100, (p - lo) / (hi - lo) * 100));
  return { lo, hi, pos, n: hist.length };
}
function marketDistinctHeld() {
  const m = state.market;
  if (!m) return 0;
  let n = 0;
  for (const a of MARKET_ASSETS) if ((m.holds[a.id] || 0) > 0) n++;
  return n;
}

function marketBuy(a) {
  if (chHas('noInvest')) { addLog('⚠️ 本挑战【' + (CH_BY_ID[state.challenge] ? CH_BY_ID[state.challenge].name : '') + '】禁止投资，无法买卖股票。'); return; }
  if (!chStockAllowed(a)) { addLog('⚠️ 本挑战限选股池（' + chPoolNames() + '），' + a.name + ' 不在池内。'); return; }
  const price = marketPrice(a);
  const cost = marketBuyPrice(a);
  if (state.money < cost) { addLog('💸 余额不足，买不起 ' + a.name); return; }
  const n = mktDoBuy(a, 1);
  if (n <= 0) { addLog('💸 余额不足，买不起 ' + a.name); return; }
  addLog('📈 买入 ' + a.name + ' 1 股 @ ¥' + fmt(price) + '（成交价 ¥' + fmt(cost) + '）');
  SFX.buy();
  refresh();
  renderMarket();
  save();
}""",
    tag="C6 交易核心与委托引擎 + marketBuy",
)

rep_func(
    "marketSell",
    """function marketSell(a) {
  if (chHas('noInvest')) { addLog('⚠️ 本挑战【' + (CH_BY_ID[state.challenge] ? CH_BY_ID[state.challenge].name : '') + '】禁止投资，无法买卖股票。'); return; }
  const held = (state.market && state.market.holds && state.market.holds[a.id]) || 0;
  if (held <= 0) { addLog('📉 你没有持有 ' + a.name); return; }
  const price = marketPrice(a);
  const r = mktDoSell(a, 0);
  if (!r) { addLog('📉 你没有持有 ' + a.name); return; }
  addLog(r.gain >= 0
    ? '📉 卖出 ' + a.name + ' ×' + r.n + '，盈利 ¥' + fmt(r.gain)
    : '📉 卖出 ' + a.name + ' ×' + r.n + '，亏损 ¥' + fmt(-r.gain));
  SFX.event();
  refresh();
  renderMarket();
  save();
}""",
    tag="D2 marketSell 走统一核心",
)
rep_func(
    "marketBuyBulk",
    """function marketBuyBulk(a, maxN) {
  if (chHas('noInvest')) { addLog('⚠️ 本挑战【' + (CH_BY_ID[state.challenge] ? CH_BY_ID[state.challenge].name : '') + '】禁止投资，无法买卖股票。'); return; }
  if (!chStockAllowed(a)) { addLog('⚠️ 本挑战限选股池（' + chPoolNames() + '），' + a.name + ' 不在池内。'); return; }
  const cap = Math.max(1, maxN || 10);
  const price = marketPrice(a);
  const n = mktDoBuy(a, cap);
  if (n <= 0) { addLog('💸 余额不足，买不起 ' + a.name); return; }
  addLog('📈 买入 ' + a.name + ' ' + n + ' 股 @ ¥' + fmt(price));
  SFX.buy();
  refresh(); renderMarket(); save();
}""",
    tag="D3 marketBuyBulk 走统一核心",
)
rep_func(
    "marketBuyMax",
    """function marketBuyMax(a) {
  if (chHas('noInvest')) { addLog('⚠️ 本挑战【' + (CH_BY_ID[state.challenge] ? CH_BY_ID[state.challenge].name : '') + '】禁止投资，无法买卖股票。'); return; }
  if (!chStockAllowed(a)) { addLog('⚠️ 本挑战限选股池（' + chPoolNames() + '），' + a.name + ' 不在池内。'); return; }
  const cost = marketBuyPrice(a);
  if (!(cost > 0) || state.money < cost) { addLog('💸 余额不足，买不起 ' + a.name); return; }
  const want = Math.floor(state.money / cost);
  if (want <= 0) { addLog('💸 余额不足，买不起 ' + a.name); return; }
  const n = mktDoBuy(a, want);
  if (n <= 0) { addLog('💸 余额不足，买不起 ' + a.name); return; }
  addLog('💰 买满 ' + a.name + '：' + n + ' 股 @ ¥' + fmt(cost));
  SFX.buy();
  refresh(); renderMarket(); save();
}""",
    tag="D4 marketBuyMax 走统一核心",
)
rep_func(
    "marketSellAll",
    """function marketSellAll() {
  if (chHas('noInvest')) { addLog('⚠️ 本挑战【' + (CH_BY_ID[state.challenge] ? CH_BY_ID[state.challenge].name : '') + '】禁止投资，无法买卖股票。'); return; }
  let total = 0;
  let any = false;
  for (const a of MARKET_ASSETS) {
    const held = (state.market && state.market.holds && state.market.holds[a.id]) || 0;
    if (held <= 0) continue;
    any = true;
    const r = mktDoSell(a, 0);
    if (r) total += r.gain;
  }
  if (!any) { addLog('📭 你手上没有股票，无仓可清。'); return; }
  addLog(total >= 0 ? ('💸 一键清仓完成，总盈亏 +¥' + fmt(total)) : ('💸 一键清仓完成，总盈亏 -¥' + fmt(-total)));
  SFX.event();
  refresh(); renderMarket(); save();
}""",
    tag="D5 marketSellAll 走统一核心",
)
rep_func(
    "marketSmartPick",
    """function marketSmartPick() {
  const arr = MARKET_ASSETS.filter(a => chStockAllowed(a) && state.money >= marketBuyPrice(a));
  if (!arr.length) return null;
  arr.sort((x, y) => y.div - x.div);
  return arr[0];
}""",
    tag="D6 智能投资遵守股池",
)

# ═════════════════════════════════════════════════════════════
# E. 行情卡片：区间位置 + 限价委托 UI
# ═════════════════════════════════════════════════════════════
rep(
    """      <div class="se s-rate">买入 ¥0 / 卖出 ¥0 ｜ 波动 0% ｜ 回本价 ¥0</div>""",
    """      <div class="se s-rate">买入 ¥0 / 卖出 ¥0 ｜ 波动 0% ｜ 回本价 ¥0</div>
      <div class="se s-range">区间 ¥0 ~ ¥0 ｜ 当前位置 50%</div>
      <div class="se s-order">⏱ 未设限价委托</div>""",
    tag="E1a 卡片加区间与委托状态行",
)
rep(
    """      </div>
    </div>`;
}""",
    """      </div>
      <details class="mkt-ord">
        <summary>⏱ 限价委托（触价自动成交）</summary>
        <div class="mo-row">
          <label>买 ≤<input class="mo-in" type="number" min="0" step="1" placeholder="不限" data-lobuy="${a.id}"></label>
          <label>股<input class="mo-in" type="number" min="1" step="1" placeholder="1" data-loqty="${a.id}"></label>
          <label>卖 ≥<input class="mo-in" type="number" min="0" step="1" placeholder="不限" data-losell="${a.id}"></label>
          <button class="sb sb-max" data-loset="${a.id}">挂单</button>
          <button class="sb sb-sell" data-locancel="${a.id}">撤单</button>
        </div>
      </details>
    </div>`;
}""",
    tag="E1b 卡片加委托输入区",
)
rep(
    """        hold: el.querySelector('.s-hold'),
        div: el.querySelector('.s-div'),
        rate: el.querySelector('.s-rate'),""",
    """        hold: el.querySelector('.s-hold'),
        div: el.querySelector('.s-div'),
        rate: el.querySelector('.s-rate'),
        range: el.querySelector('.s-range'),
        order: el.querySelector('.s-order'),
        ordBuy: el.querySelector('[data-lobuy]'),
        ordQty: el.querySelector('[data-loqty]'),
        ordSell: el.querySelector('[data-losell]'),""",
    tag="E2 卡片引用缓存",
)
rep(
    """  box.querySelectorAll('.sort-btn').forEach(b => {
    b.onclick = () => {""",
    """  box.querySelectorAll('button[data-loset]').forEach(b => {
    b.onclick = () => {
      const a = MKT_BY_ID[b.dataset.loset];
      if (!a) return;
      const card = mktUI.cards[a.id];
      const rv = (el) => { const v = el ? parseFloat(el.value) : 0; return isFinite(v) ? v : 0; };
      setLimitOrder(a, rv(card && card.ordBuy), rv(card && card.ordSell), rv(card && card.ordQty) || 1);
    };
  });
  box.querySelectorAll('button[data-locancel]').forEach(b => {
    b.onclick = () => {
      const a = MKT_BY_ID[b.dataset.locancel];
      if (a) setLimitOrder(a, 0, 0, 1);
    };
  });
  box.querySelectorAll('.sort-btn').forEach(b => {
    b.onclick = () => {""",
    tag="E3 委托按钮事件",
)
rep(
    """    if (c.rate) c.rate.textContent = `买入 ¥${fmt(buyP)} / 卖出 ¥${fmt(sellP)} ｜ 波动 ${(a.vol * 100).toFixed(1)}% ｜ 回本价 ¥${fmt(held > 0 ? basis / held : buyP)}`;
""",
    """    if (c.rate) c.rate.textContent = `买入 ¥${fmt(buyP)} / 卖出 ¥${fmt(sellP)} ｜ 波动 ${(a.vol * 100).toFixed(1)}% ｜ 回本价 ¥${fmt(held > 0 ? basis / held : buyP)}`;
    const rg = marketRange(a);
    if (c.range) {
      c.range.textContent = rg
        ? `近 ${Math.round(rg.n * 2 / 60)} 分钟区间 ¥${fmt(rg.lo)} ~ ¥${fmt(rg.hi)} ｜ 当前位置 ${rg.pos.toFixed(0)}%`
        : '区间采样中…';
      c.range.style.color = rg ? (rg.pos <= 25 ? 'var(--green)' : (rg.pos >= 75 ? 'var(--red)' : 'var(--gold-dark)')) : 'var(--muted)';
    }
    const od = (m.orders && m.orders[a.id]) || { buy: 0, sell: 0, qty: 1 };
    if (c.order) {
      c.order.textContent = (od.buy > 0 || od.sell > 0)
        ? '⏱ 委托中：' + (od.buy > 0 ? '买 ≤ ¥' + fmt(od.buy) + '（' + od.qty + ' 股）' : '') + (od.buy > 0 && od.sell > 0 ? ' ｜ ' : '') + (od.sell > 0 ? '卖 ≥ ¥' + fmt(od.sell) : '')
        : '⏱ 未设限价委托';
      c.order.style.color = (od.buy > 0 || od.sell > 0) ? 'var(--blue)' : 'var(--muted)';
    }
    // 输入框只在没有焦点时同步，避免打断正在输入的玩家
    if (c.ordBuy && document.activeElement !== c.ordBuy) c.ordBuy.value = od.buy > 0 ? String(Math.round(od.buy)) : '';
    if (c.ordSell && document.activeElement !== c.ordSell) c.ordSell.value = od.sell > 0 ? String(Math.round(od.sell)) : '';
    if (c.ordQty && document.activeElement !== c.ordQty) c.ordQty.value = String(od.qty || 1);
""",
    tag="E4 局部更新显示区间与委托",
)
rep(
    """    const noInvest = chHas('noInvest');
    const noMoney = state.money < buyP;
    if (c.buy1)   c.buy1.disabled   = (noInvest || noMoney);
    if (c.buy10)  c.buy10.disabled  = (noInvest || state.money < buyP * 10);
    if (c.buyMax) c.buyMax.disabled = (noInvest || noMoney);""",
    """    const noInvest = chHas('noInvest');
    const noMoney = state.money < buyP;
    const noPool = !chStockAllowed(a);
    if (c.buy1)   c.buy1.disabled   = (noInvest || noMoney || noPool);
    if (c.buy10)  c.buy10.disabled  = (noInvest || state.money < buyP * 10 || noPool);
    if (c.buyMax) c.buyMax.disabled = (noInvest || noMoney || noPool);""",
    tag="E5 股池外禁买",
)
rep(
    """    const tip = noInvest ? '本挑战禁止投资' : (noMoney ? '余额不足，先去赚点钱' : '点击购买');""",
    """    const tip = noInvest ? '本挑战禁止投资' : (noPool ? '本挑战限选股池，不含该股' : (noMoney ? '余额不足，先去赚点钱' : '点击购买'));""",
    tag="E6 禁用原因提示",
)

# ═════════════════════════════════════════════════════════════
# F. 挑战内提示：限选股池
# ═════════════════════════════════════════════════════════════
rep(
    """${active.limits.includes('noInvest') ? '本挑战禁止投资，只能靠经营冲刺' : '就能<b>正常买卖股票</b>，分红照发并计入挑战进度'}。""",
    """${active.limits.includes('noInvest') ? '本挑战禁止投资，只能靠经营冲刺' : (active.limits.includes('stockPool') ? '只能投资<b>' + chPoolNames() + '</b>，分红与差价都要精挑细选' : '就能<b>正常买卖股票</b>，分红照发并计入挑战进度')}。""",
    tag="F1 挑战内限选股池提示",
)

# ═════════════════════════════════════════════════════════════
# G. 状态字段：limitSet / limitQuest
# ═════════════════════════════════════════════════════════════
rep(
    """  tradeQuest: 0,
  profitQuest: 0,
  holdQuest: 0,
  divQuest: 0,
  chTrades: 0,
  rev: 0,
  savedAt: 0,
};""",
    """  tradeQuest: 0,
  profitQuest: 0,
  holdQuest: 0,
  divQuest: 0,
  chTrades: 0,
  limitSet: 0,
  limitQuest: 0,
  rev: 0,
  savedAt: 0,
};""",
    tag="G1 初始状态加委托计数",
)
rep(
    """    tradeQuest: 0, profitQuest: 0, holdQuest: 0, divQuest: 0, chTrades: 0,
    rev: 0, savedAt: 0
  };
}""",
    """    tradeQuest: 0, profitQuest: 0, holdQuest: 0, divQuest: 0, chTrades: 0,
    limitSet: 0, limitQuest: 0,
    rev: 0, savedAt: 0
  };
}""",
    tag="G2 defaultState 加委托计数",
)
rep(
    """      tradeQuest: 0, profitQuest: 0, holdQuest: 0, divQuest: 0, chTrades: 0,
      challenge: null, chBaseTotal: 0, chDone: {}, challengeMult: 1, _chBackup: null
    });""",
    """      tradeQuest: 0, profitQuest: 0, holdQuest: 0, divQuest: 0, chTrades: 0,
      limitSet: 0, limitQuest: 0,
      challenge: null, chBaseTotal: 0, chDone: {}, challengeMult: 1, _chBackup: null
    });""",
    tag="G3 重置存档加委托计数",
)
rep(
    """  for (const k of ['clickQuest','buyQuest','critQuest','earnQuest','staffQuest','msQuest','tradeQuest','profitQuest','holdQuest','divQuest','chTrades','lifeClicks','lifeBuys','lifeStaff']) {""",
    """  for (const k of ['clickQuest','buyQuest','critQuest','earnQuest','staffQuest','msQuest','tradeQuest','profitQuest','holdQuest','divQuest','chTrades','limitSet','limitQuest','lifeClicks','lifeBuys','lifeStaff']) {""",
    tag="G4 ensureFields 数值校验",
)
rep(
    """const MERGE_MAX = ['perkPoints', 'chTrades'];""",
    """const MERGE_MAX = ['perkPoints', 'chTrades', 'limitSet', 'limitQuest'];""",
    tag="G5 合并字段",
)
rep(
    """  for (const k of ['clickQuest','buyQuest','critQuest','earnQuest','staffQuest','msQuest','tradeQuest','profitQuest','holdQuest','divQuest']) {
    if (typeof state[k] !== 'number' || state[k] < 0) state[k] = 0;
  }""",
    """  for (const k of ['clickQuest','buyQuest','critQuest','earnQuest','staffQuest','msQuest','tradeQuest','profitQuest','holdQuest','divQuest','limitSet','limitQuest']) {
    if (typeof state[k] !== 'number' || state[k] < 0) state[k] = 0;
  }""",
    tag="G6 导入存档计数校验",
)

# ═════════════════════════════════════════════════════════════
# H. 任务池：新增 2 个与限价委托联动的任务
# ═════════════════════════════════════════════════════════════
rep(
    """  { id: 'q_div',    name: '分红佬', ico: '🧧', desc: '累计获得分红 ¥1,000', target: 1000, stat: 'divQuest' },
];""",
    """  { id: 'q_div',    name: '分红佬', ico: '🧧', desc: '累计获得分红 ¥1,000', target: 1000, stat: 'divQuest' },
  { id: 'q_lset',   name: '挂单族', ico: '⏱', desc: '设置 3 次限价委托', target: 3, stat: 'limitSet' },
  { id: 'q_lexec',  name: '自动成交', ico: '⚡', desc: '限价委托自动成交 2 次', target: 2, stat: 'limitQuest' },
];""",
    tag="H1 新增 2 个任务",
)
rep(
    """    case 'divQuest': return state.divQuest || 0;
    default: return 0;""",
    """    case 'divQuest': return state.divQuest || 0;
    case 'limitSet': return state.limitSet || 0;
    case 'limitQuest': return state.limitQuest || 0;
    default: return 0;""",
    tag="H2 任务进度读取",
)
rep(
    """                 tradeQuest: 1.1, profitQuest: 1.3, holdQuest: 1.0, divQuest: 1.2 }[q.stat] || 1;""",
    """                 tradeQuest: 1.1, profitQuest: 1.3, holdQuest: 1.0, divQuest: 1.2,
                 limitSet: 1.0, limitQuest: 1.4 }[q.stat] || 1;""",
    tag="H3 任务奖励系数",
)
rep(
    """  state.holdQuest = 0;
  state.divQuest = 0;
  const seed = questSeed();""",
    """  state.holdQuest = 0;
  state.divQuest = 0;
  state.limitSet = 0;
  state.limitQuest = 0;
  const seed = questSeed();""",
    tag="H4 每日任务重置",
)

# ═════════════════════════════════════════════════════════════
# I. 成就：新增 2 个与委托/分散持仓相关的成就
# ═════════════════════════════════════════════════════════════
rep(
    """  { id: 'a37',name: '全球垄断', cond: s => multLvTotal() >= 12, prog: () => multLvTotal() / 12 },
];""",
    """  { id: 'a37',name: '全球垄断', cond: s => multLvTotal() >= 12, prog: () => multLvTotal() / 12 },
  { id: 'a38',name: '限价狙击', cond: s => (s.limitQuest || 0) >= 10, prog: s => (s.limitQuest || 0) / 10 },
  { id: 'a39',name: '四线布局', cond: s => marketDistinctHeld() >= 4, prog: () => marketDistinctHeld() / 4 },
];""",
    tag="I1 新增 2 个成就",
)
rep(
    """  a37: { cat: 'wealth',   ico: '🌐', desc: '产业线累计 12 级（倍率型升级）' },
};""",
    """  a37: { cat: 'wealth',   ico: '🌐', desc: '产业线累计 12 级（倍率型升级）' },
  a38: { cat: 'market',   ico: '🎯', desc: '限价委托自动成交 10 次' },
  a39: { cat: 'market',   ico: '🧺', desc: '同时持有 4 种不同股票' },
};""",
    tag="I2 成就说明",
)

# ═════════════════════════════════════════════════════════════
# J. 数据页：离线收益预估 + 本周 vs 上周
# ═════════════════════════════════════════════════════════════
rep(
    """    <div class="metric"><div class="v">${autoPct}%</div><div class="k">被动收益占比（估算）</div></div>""",
    """    <div class="metric"><div class="v">${autoPct}%</div><div class="k">被动收益占比（按来源统计）</div></div>""",
    tag="J0 被动占比标签",
)
rep(
    """  html += `<div class="sec-title">🏅 全局加成来源</div>""",
    """  // —— 离线收益预估：玩家最常问「我关掉游戏一小时能赚多少」——
  const offBase = ips * offlineMult() + marketDividend();
  const offHour = offBase * 3600;
  const offCap = offlineCapSecs();
  const offMax = offBase * offCap;
  html += `<div class="sec-title">😴 离线收益预估</div><div class="metric-grid">
    <div class="metric"><div class="v">¥${fmt(offHour)}</div><div class="k">离线 1 小时</div></div>
    <div class="metric"><div class="v">¥${fmt(offMax)}</div><div class="k">满上限 ${Math.round(offCap / 3600)} 小时</div></div>
    <div class="metric"><div class="v">×${offlineMult().toFixed(2)}</div><div class="k">离线倍率</div></div>
    <div class="metric"><div class="v">${Math.round(offCap / 3600)}h</div><div class="k">结算上限</div></div>
  </div>`;

  html += `<div class="sec-title">🏅 全局加成来源</div>""",
    tag="J1 离线收益预估卡片",
)
rep(
    """const SRC_DAYS_KEEP = 7;""",
    """const SRC_DAYS_KEEP = 14;""",
    tag="J2 按日归档保留 14 天",
)
rep(
    """  // 近 7 日趋势
  if (dayKeys.length) {""",
    """  // 近 7 天 vs 上一个 7 天：判断整体生意是在扩张还是萎缩
  const weekA = dayKeys.slice(-7);
  const weekB = dayKeys.slice(-14, -7);
  if (weekA.length && weekB.length) {
    const sumA = weekA.reduce((a, k) => a + sumOf(days[k]), 0);
    const sumB = weekB.reduce((a, k) => a + sumOf(days[k]), 0);
    const wDiff = sumA - sumB;
    const wTxt = sumB > 0
      ? (wDiff === 0 ? '持平' : `${wDiff > 0 ? '▲' : '▼'} ${Math.abs(wDiff / sumB * 100).toFixed(1)}%`)
      : '—';
    const wCol = (sumB > 0 && wDiff !== 0) ? (wDiff > 0 ? 'var(--red)' : 'var(--green)') : 'var(--muted)';
    html += `<div class="sec-title" style="margin-top:16px;">🗓️ 本周 vs 上周</div>
      <div class="metric-grid">
        <div class="metric"><div class="v">¥${fmt(sumA)}</div><div class="k">近 7 天</div></div>
        <div class="metric"><div class="v">¥${fmt(sumB)}</div><div class="k">上 7 天</div></div>
        <div class="metric"><div class="v" style="color:${wCol}">${wTxt}</div><div class="k">环比变化</div></div>
      </div>`;
  }

  // 近 7 日趋势
  if (dayKeys.length) {""",
    tag="J3 本周 vs 上周对比",
)

# ═════════════════════════════════════════════════════════════
# K. 存档合并：限价委托也要合并（多标签页不能互相抹掉已挂的委托）
# ═════════════════════════════════════════════════════════════
rep(
    """    merged.profit  = Math.max(mem.profit || 0, dsk.profit || 0);
    merged.dividends = Math.max(mem.dividends || 0, dsk.dividends || 0);
    state.market = merged;""",
    """    merged.profit  = Math.max(mem.profit || 0, dsk.profit || 0);
    merged.dividends = Math.max(mem.dividends || 0, dsk.dividends || 0);
    // 限价委托：逐股取「有委托的一侧」，两边都有则以内存侧为准
    merged.orders = merged.orders || {};
    for (const a of MARKET_ASSETS) {
      const mo = mem.orders && mem.orders[a.id];
      const doo = dsk.orders && dsk.orders[a.id];
      const hasMo = mo && (mo.buy > 0 || mo.sell > 0);
      const hasDo = doo && (doo.buy > 0 || doo.sell > 0);
      if (hasMo) merged.orders[a.id] = mo;
      else if (hasDo) merged.orders[a.id] = doo;
    }
    state.market = merged;""",
    tag="K1 委托纳入多标签页合并",
)

# ─────────────────────────────────────────────────────────────
# 校验后统一写文件
# ─────────────────────────────────────────────────────────────
print("▶ 校验 %d 处补丁锚点" % len(EDITS))
bad = 0
for kind, old, new, count, tag in EDITS:
    n = S.count(old)
    if n != count:
        print("  ✘ %-32s 期望 %d 处，实际 %d 处" % (tag, count, n))
        print("     " + old[:240].replace("\n", "\\n"))
        bad += 1
if bad:
    print("\n✘ %d 处锚点未命中，未写入任何改动" % bad)
    sys.exit(1)

out = S
for kind, old, new, count, tag in EDITS:
    out = out.replace(old, new)
    print("  ok  %s" % tag)

with io.open(TARGET, "w", encoding="utf-8", newline="\n") as f:
    f.write(out)

print("✔ 完成：%d 处替换，文件 %d → %d 字节" % (len(EDITS), ORIG_LEN, len(out)))
