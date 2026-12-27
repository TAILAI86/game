/* 金币工厂 —— 缺陷探针 · 第二轮（针对上一轮未复现的 4 项做更严谨的验证）
 *
 * 上一轮 probe.js 有 4 项「未复现」，其中 D6（成就页重绘）很可能是因为
 * MutationObserver 回调是异步投递、测试没等一拍就断言了 —— 属于探针自身的假阴性。
 * 这里改用「函数包装计数」等同步手段重测。
 *
 * 运行：node _dev/probe2.js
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
      return noop;
    },
    set() { return true; }
  });
}

function boot() {
  const vc = new VirtualConsole();
  vc.on('error', () => {});
  vc.on('warn', () => {});
  vc.on('jsdomError', () => {});
  const dom = new JSDOM(html, {
    runScripts: 'dangerously', pretendToBeVisual: true, url: 'https://local.test/game', virtualConsole: vc,
    beforeParse(window) {
      class FakeParam { constructor() { this.value = 0; } setValueAtTime() {} exponentialRampToValueAtTime() {} linearRampToValueAtTime() {} }
      class FakeNode { constructor() { this.frequency = new FakeParam(); this.gain = new FakeParam(); this.type = 'sine'; } connect() { return this; } disconnect() {} start() {} stop() {} }
      class FakeCtx { constructor() { this.currentTime = 0; this.destination = new FakeNode(); this.state = 'running'; } createOscillator() { return new FakeNode(); } createGain() { return new FakeNode(); } createBiquadFilter() { return new FakeNode(); } resume() {} suspend() {} }
      window.AudioContext = FakeCtx; window.webkitAudioContext = FakeCtx;
      window.HTMLCanvasElement.prototype.getContext = function () { return makeCtx2d(); };
      window.Element.prototype.scrollIntoView = function () {};
      window.confirm = function () { return true; };
      window.alert = function () {};
    }
  });
  return dom.window;
}

const w = boot();
const G = code => w.eval(code);
const out = [];
const R = [];
function probe(title, expect, actual, bad) {
  const confirmed = bad(actual);
  R.push({ title, confirmed });
  out.push(`${confirmed ? '🔴 确认存在' : '✅ 未复现  '}  ${title}`);
  out.push(`      怀疑：${expect}`);
  out.push(`      实测：${actual}`);
}

/* ═══════ P11: 每次点击是否都全量重建成就 DOM（改用同步计数） ═══════ */
{
  G('state = defaultState(); state.money = 1e6; state.total = 1e6;');
  G('window.__achCalls = 0; const __orig = window.renderAch; window.renderAch = function(){ window.__achCalls++; return __orig.apply(this, arguments); };');
  for (let i = 0; i < 10; i++) w.doClick(null);
  const calls = G('window.__achCalls');
  probe('性能：每次点击都全量重建成就 DOM',
    'refresh() 无条件调用 renderAch()，而 renderAch() 会 innerHTML="" 重建 39 个成就卡片',
    `10 次点击触发 renderAch() ${calls} 次（每次点击都重建 39 张卡片）`,
    () => calls >= 10);
}

/* ═══════ P12: 成就页进度条是否会实时更新（switchTab 是否调用 renderAch） ═══════ */
{
  G('state = defaultState(); state.money = 1e6; state.total = 1e6;');
  G('window.__achCalls = 0; const __orig = window.renderAch; window.renderAch = function(){ window.__achCalls++; return __orig.apply(this, arguments); };');
  G('window.switchTab("ach");');
  const onTab = G('window.__achCalls');
  probe('成就页：切到成就页时是否主动重绘',
    'switchTab() 对其它页签都调 renderXxx，唯独没有 renderAch() —— 成就进度条可能显示旧数据',
    `switchTab("ach") 触发 renderAch() ${onTab} 次`,
    () => onTab === 0);
}

/* ═══════ P13: 数据页 ROI 排行是否混用「秒」与「次点击」两种单位排序 ═══════ */
{
  // 必须检查**真实渲染出来的 DOM**，而不是在探针里复刻一遍排序逻辑
  // （上一版就是这么写的，导致修复后探针仍在报「确认存在」——探针自身的假阳性）
  G('state = defaultState(); state.money = 1e6; state.total = 1e6; state.owned = {auto1: 5, click1: 3};');
  G('window.switchTab("stats");');
  const statsHtml = G('document.getElementById("statsBox").innerHTML');
  const secIdx = statsHtml.indexOf('按回本秒数');
  const clickIdx = statsHtml.indexOf('按回本次数');
  const secPart = secIdx >= 0 ? statsHtml.slice(secIdx, clickIdx >= 0 ? clickIdx : undefined) : '';
  const clickPart = clickIdx >= 0 ? statsHtml.slice(clickIdx) : '';
  const secHasClickUnit = /次点击/.test(secPart);
  const clickHasSecUnit = /回本\s*\d+\s*(秒|分|小时)/.test(clickPart);
  probe('数据页「升级性价比排行」把两种单位混在一起排序',
    'paybackOf() 对 auto/mult 返回「秒」、对 click 返回「次点击」，若在同一张表里按 pb 排序，两个单位不可比',
    secIdx >= 0 && clickIdx >= 0
      ? `已拆成两张表：「按回本秒数」区段含「次点击」=${secHasClickUnit}，「按回本次数」区段含秒单位=${clickHasSecUnit}`
      : `未找到两个独立区段（秒区段 idx=${secIdx}，点击区段 idx=${clickIdx}）`,
    () => !(secIdx >= 0 && clickIdx >= 0) || secHasClickUnit || clickHasSecUnit);
}

/* ═══════ P14: 收入来源拆解把「分红」与「卖出差价」混为一条 ═══════ */
{
  const srcIds = G('INCOME_SOURCES.map(s => s.id)');
  const sellSrc = G(`mktDoSell.toString().match(/addSource\\('([^']+)'/)[1]`);
  const divSrc = G(`marketPayDividend.toString().match(/addSource\\('([^']+)'/)[1]`);
  const same = sellSrc === divSrc;
  probe('收入来源拆解：股票分红与卖出差价被记成同一条线',
    'mktDoSell（差价收益）与 marketPayDividend（分红）都写进 addSource("market")，拆解图无法区分二者',
    `INCOME_SOURCES=${JSON.stringify(srcIds)}；卖出差价记入 '${sellSrc}'，分红记入 '${divSrc}' → ${same ? '两者混为一条' : '已区分'}`,
    () => same);
}

/* ═══════ P15: 卖出升级返还是否超过「实际投入的 60%」 ═══════ */
{
  G('state = defaultState(); state.perks = { pk_discount: 8 }; state.owned.auto1 = 3;');
  const refund = G('sellRefund(UPGRADES.find(u => u.id === "auto1"))');
  const paid = G(`(function(){
    const u = UPGRADES.find(x => x.id === "auto1");
    const g = Math.max(1.0001, u.growth * perkGrowth());
    return Math.floor(u.baseCost * Math.pow(g, 2) * perkDiscount());
  })()`);
  const ratio = paid > 0 ? refund / paid : 0;
  probe('卖出返还：折扣天赋下返还额超过实际投入的 60%',
    'sellRefund() 用 baseCost × g^(n-1) 计算，漏乘 perkDiscount()，而 cost() 乘了 —— 玩家实付少了，返还却按原价算',
    `满级批量议价（-24%）下：第 4 级实付 ¥${paid}，卖出返还 ¥${refund} → 返还/实付 = ${(ratio * 100).toFixed(1)}%（标称 60%）`,
    () => ratio > 0.62);
}

/* ═══════ P16: 成就「八线全开」实际要求几条线 ═══════ */
{
  const n = G('INCOME_SOURCES.length');
  const desc = G('ACH_META["a34"].desc');
  probe('成就文案：「八线全开」与实际收入线条数不符',
    'INCOME_SOURCES 只有 7 条，但成就名与条件文案都写「八线」',
    `INCOME_SOURCES.length=${n}，条件文案「${desc}」`,
    () => n !== 8);
}

/* ═══════ P17: 股票上限缺失导致收益无界（数值平衡） ═══════ */
{
  const cap = G('typeof MARKET_ASSETS[0].cap !== "undefined"');
  const divRate = G('MARKET_ASSETS.map(a => a.div)');
  const payback = divRate.map(d => Math.round(1 / d));
  const autoPb = G('Math.min(...UPGRADES.filter(u => u.type === "auto").map(u => u.baseCost / u.val))');
  probe('数值平衡：股票分红回本慢于员工升级，且持股数量无上限',
    '股息率是「股价百分比/秒」→ 回本 = 1/div 与股价无关；若 1/div 明显大于员工升级回本，理性玩家不会买股票；'
    + '而持股数没有流通盘上限，收益随本金无限线性膨胀',
    `股票回本 ${Math.min(...payback)}~${Math.max(...payback)} 秒（1/div），最优员工升级回本 ${autoPb} 秒 → 股票慢 ${(Math.min(...payback) / autoPb).toFixed(1)}~${(Math.max(...payback) / autoPb).toFixed(1)} 倍；`
    + `流通股上限字段 ${cap ? '已存在' : '不存在'}（收益随持股数无界增长）`,
    () => Math.min(...payback) > autoPb && !cap);
}

console.log('▶ 金币工厂 缺陷探针 · 第二轮\n');
out.forEach(l => console.log('  ' + l));
const bad = R.filter(r => r.confirmed).length;
console.log(`\n  合计 ${R.length} 个探针，确认存在 ${bad} 个，未复现 ${R.length - bad} 个`);
w.close();
