/* 金币工厂 —— 缺陷探针（只读诊断，不修改游戏）
 *
 * 用途：在动手改之前，用可执行的方式确认「我读代码时怀疑的缺陷」是否真实存在。
 *       上一轮的教训：凭静态阅读下结论，结果改了其实没问题的地方。
 *
 * 每个探针输出三行：怀疑什么 / 实测到什么 / 判定。
 * 运行：node _dev/probe.js
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML_PATH = path.join(__dirname, '..', '金币工厂.html');
const html = fs.readFileSync(HTML_PATH, 'utf8');

function makeCtx2d() {
  const grad = { addColorStop() {} };
  const noop = () => {};
  return new Proxy({}, {
    get(t, p) {
      if (p === 'measureText') return () => ({ width: 10 });
      if (p === 'getImageData') return () => ({ data: new Uint8ClampedArray(4) });
      if (p === 'createImageData') return () => ({ data: new Uint8ClampedArray(4) });
      if (p === 'createLinearGradient' || p === 'createRadialGradient' || p === 'createPattern') return () => grad;
      if (p === 'canvas') return { width: 0, height: 0 };
      return noop;
    },
    set() { return true; }
  });
}

function makeClock(window) {
  const timers = [];
  let now = 1700000000000;
  let seq = 0;
  window.Date.now = () => now;
  const RealDate = window.Date;
  function VirtualDate(...args) {
    if (!(this instanceof VirtualDate)) return new RealDate(now).toString();
    return args.length ? new RealDate(...args) : new RealDate(now);
  }
  VirtualDate.now = () => now;
  VirtualDate.prototype = RealDate.prototype;
  VirtualDate.parse = RealDate.parse;
  VirtualDate.UTC = RealDate.UTC;
  window.Date = VirtualDate;
  window.setTimeout = function (fn, ms) { const id = ++seq; timers.push({ id, type: 'timeout', fn, at: now + (ms || 0), every: null }); return id; };
  window.clearTimeout = function (id) { const i = timers.findIndex(t => t.id === id); if (i >= 0) timers.splice(i, 1); };
  window.setInterval = function (fn, ms) { const id = ++seq; timers.push({ id, type: 'interval', fn, at: now + (ms || 0), every: Math.max(1, ms || 1) }); return id; };
  window.clearInterval = function (id) { const i = timers.findIndex(t => t.id === id); if (i >= 0) timers.splice(i, 1); };
  function advance(ms) {
    const target = now + ms;
    let guard = 0;
    for (;;) {
      if (++guard > 200000) throw new Error('虚拟时钟推进陷入死循环');
      const due = timers.filter(t => t.at <= target);
      if (!due.length) break;
      due.sort((a, b) => a.at - b.at || a.id - b.id);
      const t = due[0];
      now = Math.max(now, t.at);
      if (t.type === 'timeout') timers.splice(timers.indexOf(t), 1);
      else t.at = now + t.every;
      t.fn();
    }
    now = target;
  }
  return { advance, now: () => now };
}

function boot() {
  const consoleErrors = [];
  const vc = new VirtualConsole();
  vc.on('error', (...a) => consoleErrors.push('console.error: ' + a.map(String).join(' ')));
  vc.on('warn', () => {});
  vc.on('jsdomError', (e) => consoleErrors.push('jsdomError: ' + ((e && (e.stack || e.message)) || e)));
  let clock = null;
  const dom = new JSDOM(html, {
    runScripts: 'dangerously', pretendToBeVisual: true, url: 'https://local.test/game', virtualConsole: vc,
    beforeParse(window) {
      class FakeParam { constructor() { this.value = 0; } setValueAtTime() {} exponentialRampToValueAtTime() {} linearRampToValueAtTime() {} }
      class FakeNode { constructor() { this.frequency = new FakeParam(); this.gain = new FakeParam(); this.type = 'sine'; } connect() { return this; } disconnect() {} start() {} stop() {} }
      class FakeCtx { constructor() { this.currentTime = 0; this.destination = new FakeNode(); this.state = 'running'; } createOscillator() { return new FakeNode(); } createGain() { return new FakeNode(); } createBiquadFilter() { return new FakeNode(); } resume() {} suspend() {} }
      window.AudioContext = FakeCtx; window.webkitAudioContext = FakeCtx;
      window.HTMLCanvasElement.prototype.getContext = function () { return makeCtx2d(); };
      window.Element.prototype.scrollIntoView = function () {};
      window.URL.createObjectURL = function () { return 'blob:mock'; };
      window.URL.revokeObjectURL = function () {};
      window.confirm = function () { return true; };
      window.alert = function () {};
      clock = makeClock(window);
    }
  });
  return { dom, window: dom.window, consoleErrors, clock };
}

const { dom, window: w, consoleErrors, clock } = boot();
const G = code => w.eval(code);
const out = [];
const p = s => out.push(s);
const R = [];
function probe(title, expect, actual, bad) {
  const confirmed = bad(actual);
  R.push({ title, confirmed });
  p(`${confirmed ? '🔴 确认存在' : '✅ 未复现  '}  ${title}`);
  p(`      怀疑：${expect}`);
  p(`      实测：${actual}`);
}

/* ═══════════ D1: 多标签页合并丢失股票持仓 ═══════════ */
{
  G('state = defaultState(); state.money = 1e9;');
  G('marketBuy(MKT_BY_ID["ma1"]); marketBuy(MKT_BY_ID["ma1"]);');
  const memHolds = JSON.parse(JSON.stringify(G('state.market.holds')));
  const disk = JSON.parse(JSON.stringify(G('state')));
  disk.market.holds = { ma1: 0, ma2: 5, ma3: 0, ma4: 0 };
  disk.market.held = 5;
  disk.market.cost = { ma1: 0, ma2: 500, ma3: 0, ma4: 0 };
  disk.rev = (G('state.rev') || 0) + 5;
  G(`mergeState(${JSON.stringify(disk)})`);
  const after = JSON.parse(JSON.stringify(G('state.market.holds')));
  const lostMa1 = (after.ma1 || 0) === 0 && memHolds.ma1 > 0;
  probe('多标签页合并：另一标签页买入的股票会被整段丢弃',
    'mergeState 整个 market 取「持仓股数更多的一侧」，另一侧买入的股票连同成本一起消失',
    `内存侧持有 ma1=${memHolds.ma1} 股，磁盘侧持有 ma2=5 股；合并后 holds=${JSON.stringify(after)}`,
    () => lostMa1);
}

/* ═══════════ D2: 卖出返还 60% 与实际投入不同口径 ═══════════ */
{
  G('state = defaultState(); state.perks = { pk_discount: 8 }; state.owned.click1 = 3;');
  const refund = G('sellRefund(UPGRADES.find(u=>u.id==="click1"))');
  const nextCost = G('cost(UPGRADES.find(u=>u.id==="click1"))');
  // 第 4 级的真实投入 = 第 3 级时的价格（用当时的成长率）
  const paidReal = G(`(function(){
    const u = UPGRADES.find(x=>x.id==="click1");
    const g = Math.max(1.0001, u.growth * perkGrowth());
    return Math.floor(u.baseCost * Math.pow(g, 2) * perkDiscount());
  })()`);
  const ratio = paidReal > 0 ? refund / paidReal : 0;
  probe('卖出返还：标称 60%，但与「通货膨胀 + 批量议价」后的真实投入不同口径',
    'sellRefund 用 baseCost × g^(n-1)，漏乘 perkDiscount()，打折天赋下会多拿钱',
    `满级议价天赋下：第 4 级真实投入 ¥${paidReal}，卖出返还 ¥${refund} → 返还比例 ${(ratio*100).toFixed(1)}%（标称 60%），下一级价格 ¥${nextCost}`,
    () => ratio > 0.62);
}

/* ═══════════ D3: 限价买单在余额不足时被撤销 ═══════════ */
{
  G('state = defaultState(); state.money = 1e6;');
  G('setLimitOrder(MKT_BY_ID["ma1"], 1, 0, 10);');
  G('state.money = 0; state.market.prices.ma1 = 0.5;');
  G('mktRunLimitOrders();');
  const order = G('state.market.orders.ma1');
  probe('限价委托：余额不足时委托被静默撤销',
    'mktRunLimitOrders 触价后 mktDoBuy 返回 0（钱不够）→ 仍执行 o.buy = 0 撤单，玩家还没攒够钱的委托直接消失',
    `余额 0 时股价跌破限价触发成交失败 → 委托 buy=${order ? order.buy : 'null'}（期望：委托保留，等有钱再成交）`,
    () => !order || order.buy === 0);
}

/* ═══════════ D4: 成就「八线全开」实为 7 条线 ═══════════ */
{
  const n = G('INCOME_SOURCES.length');
  const nm = G('ACHIEVEMENTS.find(a=>a.id==="a34").name');
  const desc = G('ACH_META["a34"].desc');
  probe('成就命名：「八线全开」与实际收入线条数不符',
    'INCOME_SOURCES 只有 7 条，但成就名与文案都写「八线」',
    `INCOME_SOURCES.length=${n}，成就名「${nm}」，条件文案「${desc}」`,
    () => n !== 8 && /八/.test(nm));
}

/* ═══════════ D5: offlineBest 未包含分红 ═══════════ */
{
  const src = G('applyOffline.toString()');
  const incDiv = /offlineBest\s*=\s*Math\.max\([^)]*all/.test(src) || /offlineBest[\s\S]{0,80}all/.test(src);
  probe('离线收益：offlineBest（成就 a9「单次离线收益」）未含股票分红',
    'applyOffline 只用 gain（员工收益）更新 offlineBest，玩家纯靠分红离线时成就永远不达成',
    incDiv ? 'offlineBest 已包含分红' : 'applyOffline 中 offlineBest 仅由 gain（员工部分）更新，分红 divGain 未计入',
    () => !incDiv);
}

/* ═══════════ D6: 每次点击都全量重建成就 DOM ═══════════ */
{
  G('state = defaultState(); state.money = 1e6; state.total = 1e6;');
  G('window.switchTab("ach");');
  G(`window.__achRebuilds = 0;
     const __obs = new MutationObserver(muts => { window.__achRebuilds += muts.length; });
     __obs.observe(document.getElementById('achList'), { childList: true });`);
  for (let i = 0; i < 5; i++) w.doClick(null);
  const rebuilds = G('window.__achRebuilds');
  probe('性能：每次点击都全量重建 39 个成就卡片',
    'refresh() 无条件调用 renderAch()，而 renderAch() 会 list.innerHTML="" 重建整个成就列表',
    `5 次点击触发 #achList 结构变更 ${rebuilds} 次（39 项成就每次点击都整体重建）`,
    () => rebuilds > 40);
}

/* ═══════════ D7: 自动采购与数据页 ROI 推荐口径不一致 ═══════════ */
{
  G('state = defaultState(); state.money = 1e6; state.owned.auto1 = 30;');
  const autoPick = G(`(() => { const arr = UPGRADES.filter(u => autoSelOn(u) && state.money >= cost(u)).sort((a,b)=>cost(a)-cost(b)); return arr[0] ? arr[0].id : null; })()`);
  const roiRows = G(`(() => {
    const rows = UPGRADES.filter(u => u.type === 'auto' || u.type === 'click' || u.type === 'mult')
      .map(u => ({ u, pb: paybackOf(u) })).sort((a,b)=>a.pb-b.pb);
    return rows.slice(0,3).map(r => r.u.id);
  })()`);
  probe('自动采购策略：买的升级与游戏自己推荐的「回本最短」不是同一个',
    'autoBuy() 按价格升序买最便宜的；数据页 ROI 表按 paybackOf() 排序推荐——两套口径不一致',
    `自动采购首先买 ${autoPick}；数据页 ROI 前三名为 ${JSON.stringify(roiRows)}（ROI 表把「秒」与「次点击」两种单位混在一起排序）`,
    () => autoPick !== roiRows[0]);
}

/* ═══════════ D8: 限价卖出忽略股数 ═══════════ */
{
  const src = G('mktRunLimitOrders.toString()');
  const sellsAll = /mktDoSell\(a,\s*0\)/.test(src);
  probe('限价卖出：无法指定卖出股数',
    'setLimitOrder 收了 qty，但卖出限价触发时执行 mktDoSell(a, 0) 一次性清仓，qty 对卖出无效',
    sellsAll ? '限价卖出触发时调用 mktDoSell(a, 0) → 全部清仓' : '卖出限价可指定股数',
    () => sellsAll);
}

/* ═══════════ D9: 股票只有「全部卖出」，无部分卖出 ═══════════ */
{
  const card = G('marketCardShell(MKT_BY_ID["ma1"])');
  const hasPartial = /data-sellhalf|data-sellq|data-sell10/.test(card);
  const hasAll = /data-sell=/.test(card);
  probe('仓位管理：股票无法部分卖出',
    '只有「全部卖出」，玩家不能分批止盈 / 减仓，mktDoSell 本身支持 qty 但 UI 未暴露',
    `卡片含「全部卖出」=${hasAll}，含部分卖出按钮=${hasPartial}`,
    () => hasAll && !hasPartial);
}

/* ═══════════ D10: 无投资组合总览 ═══════════ */
{
  const hasPortfolio = G('typeof renderPortfolio === "function"');
  const hasAlloc = /占比|配置|组合/.test(G('document.getElementById("marketBox").innerHTML'));
  probe('行情大厅：没有持仓分布视图',
    '只有 4 个汇总数字，无法一眼看出资金压在哪种股票上、哪种占比过高',
    `存在 renderPortfolio=${hasPortfolio}，行情面板出现「占比/配置/组合」字样=${hasAlloc}`,
    () => !hasPortfolio && !hasAlloc);
}

/* ═══════════ D11: 股市收益率 vs 员工升级回本（数值平衡） ═══════════ */
{
  const cmp = G(`(() => {
    const rows = [];
    for (const a of MARKET_ASSETS) {
      rows.push({ kind:'stock', name:a.name, paybackSec: 1 / a.div });
    }
    for (const u of UPGRADES.filter(x=>x.type==='auto')) {
      rows.push({ kind:'auto', name:u.name, paybackSec: u.baseCost / u.val });
    }
    return rows;
  })()`);
  const bestStock = Math.min(...cmp.filter(r=>r.kind==='stock').map(r=>r.paybackSec));
  const bestAuto = Math.min(...cmp.filter(r=>r.kind==='auto').map(r=>r.paybackSec));
  const worstStock = Math.max(...cmp.filter(r=>r.kind==='stock').map(r=>r.paybackSec));
  probe('数值平衡：股票分红的回本时间全面劣于员工升级',
    '分红率 = 股价百分比/秒 → 回本 = 1/div（与股价无关）；若 1/div 明显大于员工的 baseCost/val，理性玩家永远不该买股票',
    `最优股票回本 ${bestStock.toFixed(0)} 秒，最差 ${worstStock.toFixed(0)} 秒；最优员工升级回本 ${bestAuto.toFixed(0)} 秒 → 股票被员工升级碾压 ${(bestStock/bestAuto).toFixed(1)}~${(worstStock/bestAuto).toFixed(1)} 倍`,
    () => bestStock > bestAuto * 1.5);
}

/* ═══════════ D12: 挑战退出后成就回滚 ═══════════ */
{
  G('state = defaultState(); state.chTrades = 12; state.ach = {};');
  G('enterChallenge("c1");');
  G('checkAch();');
  const inCh = G('!!state.ach["a35"]');
  G('exitChallenge(false);');
  const after = G('!!state.ach["a35"]');
  probe('挑战退出：永久性成就被误删',
    'exitChallenge 恢复 state.ach = b.ach，挑战中解锁的成就被删；注释称「真正永久的成就会自动解锁回来」',
    `挑战内解锁 a35(挑战股神)=${inCh}，退出后 a35=${after}（chTrades 未回滚，理论上应重新解锁）`,
    () => inCh && !after);
}

/* ═══════════ D13: 成就文案与数值一致性 ═══════════ */
{
  const stat = G('INCOME_SOURCES.length');
  const intro = G('document.getElementById("marketBox").innerHTML');
  probe('行情说明文案是否覆盖限价委托',
    'v1.10.0 新增了限价委托，但行情大厅的说明折叠块里可能没提',
    /限价/.test(intro) ? '说明里已提及限价委托' : '说明折叠块中未出现「限价」字样',
    () => !/限价/.test(intro));
}

console.log('▶ 金币工厂 缺陷探针（只读诊断）\n');
out.forEach(l => console.log('  ' + l));
const bad = R.filter(r => r.confirmed).length;
console.log(`\n  合计 ${R.length} 个探针，确认存在 ${bad} 个，未复现 ${R.length - bad} 个`);
if (consoleErrors.length) {
  console.log('\n  ⚠️ 控制台错误：');
  consoleErrors.forEach(e => console.log('    ' + e));
} else {
  console.log('  探针期间无 console.error / 未捕获异常');
}
w.close();
