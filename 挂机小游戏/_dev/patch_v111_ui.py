#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""金币工厂 v1.11.0 —— 界面补丁（第 2 部分）

用法：python _dev/patch_v111_ui.py

本部分修的缺陷（均由 _dev/probe.js / probe2.js 实测确认）：
  D9  股票只有「全部卖出」，无法分批止盈 / 减仓
  D10 行情页没有持仓分布视图，看不出资金压在哪种股票上
  D14 数据页「升级性价比排行」把「秒」与「次点击」两种单位混在一起排序
  D16-c 流通盘上限要看得见（卡片显示已用比例 + 满仓提示）

另外：行情大厅增加「持仓组合」面板与分散持仓加成展示。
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
# D9 + D16-c：卡片增加「卖一半」按钮 + 流通盘占用显示
# ─────────────────────────────────────────────────────────────
rep(
    """      <div class="se s-hold">持仓 0 股 ｜ 成本 ¥0 ｜ 盈亏 ¥0（0.0%）</div>
      <div class="se s-div">分红 ¥0/秒 ｜ 收益率 0%/秒</div>
      <div class="se s-rate">买入 ¥0 / 卖出 ¥0 ｜ 波动 0% ｜ 回本价 ¥0</div>
      <div class="se s-range">区间 ¥0 ~ ¥0 ｜ 当前位置 50%</div>
      <div class="se s-order">⏱ 未设限价委托</div>
      <div class="mbtns">
        <button class="sb" data-buy="${a.id}">买入1</button>
        <button class="sb" data-buy10="${a.id}">买入10</button>
        <button class="sb sb-max" data-buymax="${a.id}" title="用全部现金尽可能多地买入">买满</button>
        <button class="sb sb-sell" data-sell="${a.id}">全部卖出</button>
      </div>""",
    """      <div class="se s-hold">持仓 0 股 ｜ 成本 ¥0 ｜ 盈亏 ¥0（0.0%）</div>
      <div class="se s-cap">流通盘 0 / 0 股（0%）</div>
      <div class="se s-div">分红 ¥0/秒 ｜ 收益率 0%/秒</div>
      <div class="se s-rate">买入 ¥0 / 卖出 ¥0 ｜ 波动 0% ｜ 回本价 ¥0</div>
      <div class="se s-range">区间 ¥0 ~ ¥0 ｜ 当前位置 50%</div>
      <div class="se s-order">⏱ 未设限价委托</div>
      <div class="mbtns">
        <button class="sb" data-buy="${a.id}">买入1</button>
        <button class="sb" data-buy10="${a.id}">买入10</button>
        <button class="sb sb-max" data-buymax="${a.id}" title="用全部现金尽可能多地买入">买满</button>
        <button class="sb sb-half" data-sellhalf="${a.id}" title="卖出一半持仓，分批止盈">卖一半</button>
        <button class="sb sb-sell" data-sell="${a.id}">全部卖出</button>
      </div>""",
    tag="D9/D16-c 卡片：卖一半 + 流通盘显示",
)

# 事件绑定：卖一半
rep(
    """  box.querySelectorAll('button[data-sell]').forEach(b => {
    b.onclick = () => { const a = MKT_BY_ID[b.dataset.sell]; if (a) marketSell(a); };
  });""",
    """  box.querySelectorAll('button[data-sell]').forEach(b => {
    b.onclick = () => { const a = MKT_BY_ID[b.dataset.sell]; if (a) marketSell(a); };
  });
  box.querySelectorAll('button[data-sellhalf]').forEach(b => {
    b.onclick = () => { const a = MKT_BY_ID[b.dataset.sellhalf]; if (a) marketSellHalf(a); };
  });""",
    tag="D9 绑定卖一半按钮",
)

# 卡片引用：新增 cap / sellHalf
rep(
    """        hold: el.querySelector('.s-hold'),
        div: el.querySelector('.s-div'),""",
    """        hold: el.querySelector('.s-hold'),
        cap: el.querySelector('.s-cap'),
        div: el.querySelector('.s-div'),""",
    tag="卡片引用 +cap",
)

rep(
    """        sell: el.querySelector('[data-sell]'),""",
    """        sell: el.querySelector('[data-sell]'),
        sellHalf: el.querySelector('[data-sellhalf]'),""",
    tag="卡片引用 +sellHalf",
)

# 卖出函数：新增「卖一半」
rep(
    """function marketSell(a) {
  if (chHas('noInvest')) { addLog('⚠️ 本挑战【' + (CH_BY_ID[state.challenge] ? CH_BY_ID[state.challenge].name : '') + '】禁止投资，无法买卖股票。'); return; }
  const held = (state.market && state.market.holds && state.market.holds[a.id]) || 0;
  if (held <= 0) { addLog('📉 你没有持有 ' + a.name); return; }
  const price = marketPrice(a);
  const r = mktDoSell(a, 0);""",
    """function marketSell(a) {
  if (chHas('noInvest')) { addLog('⚠️ 本挑战【' + (CH_BY_ID[state.challenge] ? CH_BY_ID[state.challenge].name : '') + '】禁止投资，无法买卖股票。'); return; }
  const held = (state.market && state.market.holds && state.market.holds[a.id]) || 0;
  if (held <= 0) { addLog('📉 你没有持有 ' + a.name); return; }
  const price = marketPrice(a);
  const r = mktDoSell(a, 0);""",
    tag="marketSell 锚点（保持）",
)

rep(
    """function marketSellAll() {""",
    """// 卖出一半：分批止盈的核心操作 —— 可以只减仓一半，不必清仓离场
function marketSellHalf(a) {
  if (chHas('noInvest')) { addLog('⚠️ 本挑战【' + (CH_BY_ID[state.challenge] ? CH_BY_ID[state.challenge].name : '') + '】禁止投资，无法买卖股票。'); return; }
  const held = (state.market && state.market.holds && state.market.holds[a.id]) || 0;
  if (held <= 0) { addLog('📉 你没有持有 ' + a.name); return; }
  const n = Math.max(1, Math.floor(held / 2));
  const price = marketPrice(a);
  const r = mktDoSell(a, n);
  if (!r) { addLog('📉 卖出失败'); return; }
  addLog(r.gain >= 0
    ? '📉 减仓 ' + a.name + ' ' + r.n + ' 股（卖一半），盈利 ¥' + fmt(r.gain)
    : '📉 减仓 ' + a.name + ' ' + r.n + ' 股（卖一半），亏损 ¥' + fmt(-r.gain));
  SFX.event();
  refresh();
  renderMarket();
  save();
}

function marketSellAll() {""",
    tag="D9 新增 marketSellHalf",
)

# ─────────────────────────────────────────────────────────────
# D10：新增「持仓组合」面板 —— 持仓分布 / 成本 / 占比 / 浮动盈亏
# ─────────────────────────────────────────────────────────────
rep(
    """  <div class="sub-grid" id="mktGrid">${list.map(marketCardShell).join('')}</div>""",
    """  <div class="mkt-portfolio" id="mktPortfolio"></div>

  <div class="sub-grid" id="mktGrid">${list.map(marketCardShell).join('')}</div>""",
    tag="D10 插入持仓组合面板",
)

# 组合面板渲染函数 + 分散加成展示
rep(
    """function updateMarketValues(list) {""",
    """// 持仓组合总览：资金压在哪种股票上、各占多少、浮盈还是浮亏。
// 探针实测此前完全没有这个视图，玩家无法一眼看出自己的仓位结构。
function renderPortfolio() {
  const box = $('mktPortfolio');
  if (!box) return;
  const m = ensureMarket(state.market);
  state.market = m;
  const totalVal = marketValue();
  const totalCost = MARKET_ASSETS.reduce((acc, a) => acc + (m.cost[a.id] || 0), 0);
  const held = MARKET_ASSETS.filter(a => (m.holds[a.id] || 0) > 0);
  const distinct = held.length;
  const bonus = marketDiversifyBonus();

  if (!held.length) {
    box.innerHTML = `<div class="pf-head">🧺 持仓组合</div>
      <div class="pf-empty">还没有持仓 —— 买入后这里会显示你的仓位分布、成本与浮动盈亏。</div>`;
    return;
  }

  let rows = '';
  for (const a of MARKET_ASSETS) {
    const n = m.holds[a.id] || 0;
    if (n <= 0) continue;
    const basis = m.cost[a.id] || 0;
    const val = n * marketPrice(a);
    const pnl = val - basis;
    const pnlPct = basis > 0 ? (pnl / basis * 100) : 0;
    const share = totalVal > 0 ? (val / totalVal * 100) : 0;
    const cap = a.cap || 0;
    const used = cap > 0 ? Math.min(100, Math.round(n / cap * 100)) : 0;
    rows += `<div class="pf-row">
      <span class="pf-nm">${a.ico} ${a.name}</span>
      <span class="pf-q">${fmt(n)} 股</span>
      <span class="pf-bar"><i style="width:${share.toFixed(1)}%;background:${a.div >= 0.01 ? 'var(--gold)' : 'var(--blue)'}"></i></span>
      <span class="pf-s">${share.toFixed(1)}%</span>
      <span class="pf-v">¥${fmt(val)}</span>
      <span class="pf-p ${pnl >= 0 ? 'up' : 'down'}">${pnl >= 0 ? '+' : ''}¥${fmt(pnl)}（${pnlPct >= 0 ? '+' : ''}${pnlPct.toFixed(1)}%）</span>
      <span class="pf-cap">流通 ${cap ? used + '%' : '—'}</span>
    </div>`;
  }
  const totalPnl = totalVal - totalCost;
  box.innerHTML = `<div class="pf-head">🧺 持仓组合
      <span class="pf-sum">${distinct} 种 · 市值 ¥${fmt(totalVal)} · 成本 ¥${fmt(totalCost)} ·
      <b class="${totalPnl >= 0 ? 'up' : 'down'}">${totalPnl >= 0 ? '+' : ''}¥${fmt(totalPnl)}</b></span></div>
    ${rows}
    <div class="pf-note">🌈 分散持仓加成：每多持一种不同股票，全局收益 +2%（当前 ${distinct} 种 = <b>+${(bonus * 100).toFixed(0)}%</b>）</div>`;
}

function updateMarketValues(list) {""",
    tag="D10 持仓组合面板渲染",
)

rep(
    """  const sellAllBtn = document.getElementById('sellAllBtn');
  if (sellAllBtn) sellAllBtn.disabled = (m.held <= 0 || chHas('noInvest'));""",
    """  renderPortfolio();

  const sellAllBtn = document.getElementById('sellAllBtn');
  if (sellAllBtn) sellAllBtn.disabled = (m.held <= 0 || chHas('noInvest'));""",
    tag="D10 组合面板随刷新更新",
)

# ─────────────────────────────────────────────────────────────
# D16-c：卡片上显示流通盘占用 + 满仓时禁用买入按钮
# ─────────────────────────────────────────────────────────────
rep(
    """    if (c.hold) c.hold.textContent = `持仓 ${held} 股 ｜ 成本 ¥${fmt(basis)} ｜ 盈亏 ¥${fmt(profit)}（${pnlPct >= 0 ? '+' : ''}${pnlPct.toFixed(1)}%）`;""",
    """    if (c.hold) c.hold.textContent = `持仓 ${fmt(held)} 股 ｜ 成本 ¥${fmt(basis)} ｜ 盈亏 ¥${fmt(profit)}（${pnlPct >= 0 ? '+' : ''}${pnlPct.toFixed(1)}%）`;
    if (c.cap) {
      const cap = a.cap || 0;
      if (cap > 0) {
        const usedPct = Math.min(100, held / cap * 100);
        c.cap.textContent = `流通盘 ${fmt(held)} / ${fmt(cap)} 股（${usedPct.toFixed(0)}%）`;
        c.cap.style.color = usedPct >= 100 ? 'var(--red)' : (usedPct >= 80 ? 'var(--gold-dark)' : 'var(--muted)');
      } else {
        c.cap.textContent = '流通盘 无上限';
        c.cap.style.color = 'var(--muted)';
      }
    }""",
    tag="D16-c 卡片流通盘显示",
)

rep(
    """    const noInvest = chHas('noInvest');
    const noMoney = state.money < buyP;
    const noPool = !chStockAllowed(a);
    if (c.buy1)   c.buy1.disabled   = (noInvest || noMoney || noPool);
    if (c.buy10)  c.buy10.disabled  = (noInvest || state.money < buyP * 10 || noPool);
    if (c.buyMax) c.buyMax.disabled = (noInvest || noMoney || noPool);
    if (c.sell)   c.sell.disabled   = (held <= 0 || noInvest);
    // 按钮禁用时说明原因，避免玩家误以为「投资功能坏了」
    const tip = noInvest ? '本挑战禁止投资' : (noPool ? '本挑战限选股池，不含该股' : (noMoney ? '余额不足，先去赚点钱' : '点击购买'));""",
    """    const noInvest = chHas('noInvest');
    const noMoney = state.money < buyP;
    const noPool = !chStockAllowed(a);
    const noRoom = mktCapRoom(a) <= 0;   // 流通盘已满
    if (c.buy1)   c.buy1.disabled   = (noInvest || noMoney || noPool || noRoom);
    if (c.buy10)  c.buy10.disabled  = (noInvest || state.money < buyP * 10 || noPool || noRoom);
    if (c.buyMax) c.buyMax.disabled = (noInvest || noMoney || noPool || noRoom);
    if (c.sell)   c.sell.disabled   = (held <= 0 || noInvest);
    if (c.sellHalf) c.sellHalf.disabled = (held <= 0 || noInvest);
    // 按钮禁用时说明原因，避免玩家误以为「投资功能坏了」
    const tip = noInvest ? '本挑战禁止投资' : (noPool ? '本挑战限选股池，不含该股'
      : (noRoom ? '该股流通盘已满，资金请投去别处'
      : (noMoney ? '余额不足，先去赚点钱' : '点击购买')));""",
    tag="D16-c 满仓禁用买入 + 卖一半禁用",
)

rep(
    """    if (c.buy10)  c.buy10.title  = noInvest ? tip : (state.money < buyP * 10 ? '余额不足' : '一次买 10 股');
    if (c.buyMax) c.buyMax.title = noInvest ? tip : (noMoney ? '余额不足，先去赚点钱' : '用全部现金尽可能多地买入');
    if (c.sell)   c.sell.title   = noInvest ? tip : (held <= 0 ? '当前没有持仓' : '卖出全部持仓');""",
    """    if (c.buy10)  c.buy10.title  = noInvest ? tip : (noRoom ? tip : (state.money < buyP * 10 ? '余额不足' : '一次买 10 股'));
    if (c.buyMax) c.buyMax.title = noInvest ? tip : (noRoom ? tip : (noMoney ? '余额不足，先去赚点钱' : '用全部现金尽可能多地买入'));
    if (c.sell)   c.sell.title   = noInvest ? tip : (held <= 0 ? '当前没有持仓' : '卖出全部持仓');
    if (c.sellHalf) c.sellHalf.title = noInvest ? tip : (held <= 0 ? '当前没有持仓' : '卖出一半持仓（分批止盈）');""",
    tag="按钮 title 补充满仓原因",
)

# 限价委托面板：卖出股数输入
rep(
    """          <label>卖 ≥<input class="mo-in" type="number" min="0" step="1" placeholder="不限" data-losell="${a.id}"></label>""",
    """          <label>卖 ≥<input class="mo-in" type="number" min="0" step="1" placeholder="不限" data-losell="${a.id}"></label>
          <label>卖<input class="mo-in" type="number" min="0" step="1" placeholder="全部" data-losellqty="${a.id}"></label>""",
    tag="D8 限价卖出股数输入框",
)

rep(
    """      setLimitOrder(a, rv(card && card.ordBuy), rv(card && card.ordSell), rv(card && card.ordQty) || 1);""",
    """      setLimitOrder(a, rv(card && card.ordBuy), rv(card && card.ordSell), rv(card && card.ordQty) || 1, rv(card && card.ordSellQty));""",
    tag="D8 挂单带上卖出股数",
)

rep(
    """        ordSell: el.querySelector('[data-losell]'),""",
    """        ordSell: el.querySelector('[data-losell]'),
        ordSellQty: el.querySelector('[data-losellqty]'),""",
    tag="卡片引用 +ordSellQty",
)

rep(
    """    if (c.ordQty && document.activeElement !== c.ordQty) c.ordQty.value = String(od.qty || 1);""",
    """    if (c.ordQty && document.activeElement !== c.ordQty) c.ordQty.value = String(od.qty || 1);
    if (c.ordSellQty && document.activeElement !== c.ordSellQty) c.ordSellQty.value = od.sellQty > 0 ? String(Math.round(od.sellQty)) : '';""",
    tag="D8 卖出股数输入回显",
)

# 委托状态文案带上卖出股数
rep(
    """      c.order.textContent = (od.buy > 0 || od.sell > 0)
        ? '⏱ 委托中：' + (od.buy > 0 ? '买 ≤ ¥' + fmt(od.buy) + '（' + od.qty + ' 股）' : '') + (od.buy > 0 && od.sell > 0 ? ' ｜ ' : '') + (od.sell > 0 ? '卖 ≥ ¥' + fmt(od.sell) : '')
        : '⏱ 未设限价委托';""",
    """      c.order.textContent = (od.buy > 0 || od.sell > 0)
        ? '⏱ 委托中：' + (od.buy > 0 ? '买 ≤ ¥' + fmt(od.buy) + '（' + od.qty + ' 股）' : '') + (od.buy > 0 && od.sell > 0 ? ' ｜ ' : '') + (od.sell > 0 ? '卖 ≥ ¥' + fmt(od.sell) + (od.sellQty > 0 ? '（' + od.sellQty + ' 股）' : '（全部）') : '')
        : '⏱ 未设限价委托';""",
    tag="D8 委托文案带股数",
)

# ─────────────────────────────────────────────────────────────
# D14：ROI 排行拆分「秒」与「次点击」两种单位
#
#   探针实测：同一张排行表里 auto 的 pb=45.5（秒）与 click 的 pb=13.6（次点击）
#   混在一起排序 —— 两个单位不可比，排序结果没有意义。
#   拆成两张表：被动/倍率按秒排，点击按次点击排。
# ─────────────────────────────────────────────────────────────
rep(
    """  html += `<div class="sec-title" style="margin-top:16px;">💹 升级性价比（回本时间越短越划算）</div>`;  const rows = UPGRADES.filter(u => u.type === 'auto' || u.type === 'click' || u.type === 'mult')
    .map(u => ({ u, pb: paybackOf(u) }))
    .sort((a, b) => a.pb - b.pb);
  const best = rows.length ? rows[0].pb : Infinity;
  for (const r of rows) {
    const isAuto = r.u.type === 'auto';
    const isMult = r.u.type === 'mult';
    const txt = isAuto ? fmtPayback(r.pb) : (isMult ? fmtPayback(r.pb) : `${Math.ceil(r.pb)} 次点击`);
    const cls = r.pb === best ? ' best' : '';
    const fastCls = r.pb <= 60 ? ' fast' : (r.pb > 3600 ? ' slow' : '');
    const label = isMult ? ` <span style="color:var(--gold-dark);font-size:11px">倍率</span>` : '';
    html += `<div class="roi-row${cls}">
      <span class="rn">${r.u.name}${label} <span style="color:var(--blue);font-size:11px">Lv.${state.owned[r.u.id] || 0}</span></span>
      <span class="rb">¥${fmt(cost(r.u))}</span>
      <span class="rt${fastCls}">回本 ${txt}</span></div>`;
  }""",
    """  // 回本时间有「秒」（被动/倍率）与「次点击」两种单位，不可直接混排 ——
  // 拆成两张表，各自按本表单位排序，否则排行结果没有可比性。
  const secRows = UPGRADES.filter(u => u.type === 'auto' || u.type === 'mult')
    .map(u => ({ u, pb: paybackOf(u) }))
    .sort((a, b) => a.pb - b.pb);
  const best = secRows.length ? secRows[0].pb : Infinity;
  html += `<div class="sec-title" style="margin-top:16px;">💹 升级性价比 · 被动与倍率（按回本秒数）</div>`;
  for (const r of secRows) {
    const isMult = r.u.type === 'mult';
    const txt = fmtPayback(r.pb);
    const cls = r.pb === best ? ' best' : '';
    const fastCls = r.pb <= 60 ? ' fast' : (r.pb > 3600 ? ' slow' : '');
    const label = isMult ? ` <span style="color:var(--gold-dark);font-size:11px">倍率</span>` : '';
    html += `<div class="roi-row${cls}">
      <span class="rn">${r.u.name}${label} <span style="color:var(--blue);font-size:11px">Lv.${state.owned[r.u.id] || 0}</span></span>
      <span class="rb">¥${fmt(cost(r.u))}</span>
      <span class="rt${fastCls}">回本 ${txt}</span></div>`;
  }
  const clickRows = UPGRADES.filter(u => u.type === 'click')
    .map(u => ({ u, pb: paybackOf(u) }))
    .sort((a, b) => a.pb - b.pb);
  const bestClick = clickRows.length ? clickRows[0].pb : Infinity;
  html += `<div class="sec-title" style="margin-top:12px;">🖱️ 点击升级性价比（按回本次数，单位与上表不同）</div>`;
  for (const r of clickRows) {
    const cls = r.pb === bestClick ? ' best' : '';
    html += `<div class="roi-row${cls}">
      <span class="rn">${r.u.name} <span style="color:var(--blue);font-size:11px">Lv.${state.owned[r.u.id] || 0}</span></span>
      <span class="rb">¥${fmt(cost(r.u))}</span>
      <span class="rt">回本 ${Math.ceil(r.pb)} 次点击</span></div>`;
  }""",
    tag="D14 ROI 排行拆分两种单位",
)

# ─────────────────────────────────────────────────────────────
# CSS：持仓组合面板 + 卖一半按钮样式
# ─────────────────────────────────────────────────────────────
rep(
    """  .sub-card .mbtns .sb-max { background: var(--blue); }
  .sub-card .mbtns .sb-sell { background: #8b93a3; }""",
    """  .sub-card .mbtns .sb-max { background: var(--blue); }
  .sub-card .mbtns .sb-half { background: #f0a13a; }
  .sub-card .mbtns .sb-sell { background: #8b93a3; }
  /* 持仓组合面板：资金分布一眼可见 */
  .mkt-portfolio {
    border: 1px solid var(--border); border-left: 3px solid var(--gold);
    border-radius: 10px; background: var(--panel); padding: 10px 12px; margin-bottom: 10px;
  }
  .pf-head { font-size: 13px; font-weight: 700; color: var(--text); display: flex; flex-wrap: wrap; gap: 8px; align-items: baseline; }
  .pf-head .pf-sum { font-size: 11px; font-weight: 400; color: var(--muted); }
  .pf-head .pf-sum b.up { color: var(--red); }
  .pf-head .pf-sum b.down { color: var(--green); }
  .pf-empty { font-size: 12px; color: var(--muted); margin-top: 6px; line-height: 1.6; }
  .pf-row {
    display: flex; align-items: center; gap: 7px; font-size: 12px;
    margin-top: 7px; padding-top: 7px; border-top: 1px dashed var(--border);
  }
  .pf-row .pf-nm { flex: 0 0 84px; font-weight: 700; }
  .pf-row .pf-q { flex: 0 0 66px; text-align: right; color: var(--muted); }
  .pf-row .pf-bar { flex: 1 1 40px; min-width: 30px; height: 8px; background: #eef0f4; border-radius: 4px; overflow: hidden; }
  .pf-row .pf-bar i { display: block; height: 100%; border-radius: 4px; }
  .pf-row .pf-s { flex: 0 0 42px; text-align: right; color: var(--muted); font-size: 11px; }
  .pf-row .pf-v { flex: 0 0 74px; text-align: right; color: var(--gold-dark); font-weight: 700; }
  .pf-row .pf-p { flex: 0 0 128px; text-align: right; font-weight: 700; font-size: 11px; }
  .pf-row .pf-p.up { color: var(--red); }
  .pf-row .pf-p.down { color: var(--green); }
  .pf-row .pf-cap { flex: 0 0 58px; text-align: right; font-size: 11px; color: var(--muted); }
  .pf-note { font-size: 11px; color: var(--muted); margin-top: 9px; padding-top: 7px; border-top: 1px dashed var(--border); line-height: 1.6; }
  .pf-note b { color: var(--gold-dark); }
  html[data-theme="dark"] .pf-row .pf-bar { background: #3a4156; }
  @media (max-width: 640px) {
    .pf-row { flex-wrap: wrap; gap: 5px; }
    .pf-row .pf-nm { flex: 1 1 100%; }
    .pf-row .pf-bar { flex: 1 1 60px; }
    .pf-row .pf-p { flex: 1 1 auto; text-align: right; }
  }""",
    tag="CSS：持仓组合面板",
)

# ─────────────────────────────────────────────────────────────
# 行情大厅说明文案：同步新机制
# ─────────────────────────────────────────────────────────────
rep(
    """    📈 <span class="hl">挑战期间照常可以投资</span>，分红与卖出差价都计入挑战进度——只有「无股之徒」挑战例外。
    </div>""",
    """    📈 <span class="hl">挑战期间照常可以投资</span>，分红与卖出差价都计入挑战进度——只有「无股之徒」挑战例外。<br>
    📦 每支股票都有<span class="hl">流通盘上限</span>，买到上限后该股不能再买——股市收益因此有天花板，闲钱填满后请转向员工与产业线。<br>
    🌈 <span class="hl">分散持仓加成</span>：每多持有一种不同股票，全局收益 +2%（最多 4 种 +8%）。
    </div>""",
    tag="行情说明补充新机制",
)

# 投资心得补充
rep(
    """    ⑤ 交易次数 ${m.trades} 次 ｜ 盈利卖出 ${m.wins} 次 ｜ 累计盈亏 ¥${fmt(m.profit)} ｜ 累计分红 ¥${fmt(m.dividends || 0)}。`;""",
    """    ⑤ 交易次数 ${m.trades} 次 ｜ 盈利卖出 ${m.wins} 次 ｜ 累计盈亏 ¥${fmt(m.profit)} ｜ 累计分红 ¥${fmt(m.dividends || 0)}。<br>
    ⑥ 持有多种不同股票可享<span class="hl">分散持仓加成</span>（每种 +2% 全局收益），比死磕一只更划算。`;""",
    tag="投资心得补充分散加成",
)

# ─────────────────────────────────────────────────────────────
# 数据页：全局加成来源加上「分散持仓」
# ─────────────────────────────────────────────────────────────
rep(
    """    <div class="metric"><div class="v">+${Math.round((multBonus() - 1) * 100)}%</div><div class="k">产业线（Lv.${multLvTotal()}）</div></div>""",
    """    <div class="metric"><div class="v">+${Math.round((multBonus() - 1) * 100)}%</div><div class="k">产业线（Lv.${multLvTotal()}）</div></div>
    <div class="metric"><div class="v">+${Math.round(marketDiversifyBonus() * 100)}%</div><div class="k">分散持仓（${marketDistinctHeld()} 种）</div></div>""",
    tag="全局加成来源 +分散持仓",
)

rep(
    """    <div class="own">产业线加成：<b style="color:var(--gold-dark)">+${Math.round((multBonus() - 1) * 100)}%</b>（连锁加盟 / 产业集团 / 资本帝国 / 全球垄断 —— 倍率型升级，让财富曲线指数化）</div>""",
    """    <div class="own">产业线加成：<b style="color:var(--gold-dark)">+${Math.round((multBonus() - 1) * 100)}%</b>（连锁加盟 / 产业集团 / 资本帝国 / 全球垄断 —— 倍率型升级，让财富曲线指数化）</div>
    <div class="own">分散持仓加成：<b style="color:var(--gold-dark)">+${Math.round(marketDiversifyBonus() * 100)}%</b>（每持一种不同股票 +2%，当前 ${marketDistinctHeld()} 种）</div>""",
    tag="重生页 +分散持仓",
)

# 版本号
rep(
    """  <h1>💰 金币工厂<span class="ver">v1.10.0</span></h1>""",
    """  <h1>💰 金币工厂<span class="ver">v1.11.0</span></h1>""",
    tag="版本号 v1.11.0",
)

rep(
    """    <b>金币工厂 v1.5.0</b> ｜ 单文件网页游戏，双击即玩<br>""",
    """    <b>金币工厂 v1.11.0</b> ｜ 单文件网页游戏，双击即玩<br>
    <span class="v">📦 流通盘上限</span><b>【新增】</b>每支股票有流通盘上限，股市收益不再无限膨胀，闲钱该往哪投由你决定<br>
    <span class="v">🌈 分散持仓</span><b>【新增】</b>每多持一种不同股票，全局收益 +2%（最多 +8%），别把闲钱全押一只<br>
    <span class="v">💱 差价分账</span><b>【新增】</b>收入来源拆解把「分红」与「低买高卖差价」分开记账，收益结构更清楚<br>""",
    tag="设置页版本号 +新特性",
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

print("✅ 已应用 %d 处改动：%d → %d 字节（+%d）" % (len(EDITS), ORIG_LEN, len(S), len(S) - ORIG_LEN))
for old, new, count, tag in EDITS:
    print("   · " + tag)
