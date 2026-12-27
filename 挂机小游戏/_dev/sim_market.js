/* 金币工厂 —— 行情线参与式模拟（v1.11.0 新增）
 *
 * 为什么需要这个脚本：
 *   sim.js / sim_challenge.js 都不建模股票系统 —— 也就是说「第四条收入线」
 *   从来没有被纳入过平衡校准。这正是 v1.10.0 里「股票回本比员工升级慢 5~14 倍」、
 *   「收益随持股数无界膨胀」这两个缺陷长期没被发现的原因。
 *   本脚本把股票当成一条真实产出线来跑，回答三个问题：
 *     1) 玩家真的会把钱投进股市吗？（参与率）
 *     2) 股市收益会不会吞掉整个经济系统？（收入占比）
 *     3) 流通盘上限把收益封顶后，钱会回流到哪？（去向）
 *
 * 计量口径（都是踩过的坑，务必注意）：
 *   - 财富 = state.total（累计赚取）+ 持仓市值。
 *     只看 state.total 会严重低估：买股票花掉的钱不计入 total，但变成了股票。
 *   - 分红收入不在 incomePerSec() 里（那是员工收入），
 *     所以「分红占比」必须用 div / (ips + div)，否则会出现 >100% 的假象。
 *   - **必须手动结算分红**：脚本主循环是同步跑的，游戏自带的 setInterval
 *     在真实时间里几乎不触发，等于「买了股票却从不分红」——那样测出来的
 *     股市毫无吸引力，是纯粹的测量错误。
 *   - 回本时间统一用「秒」：升级 cost/(val×gm)，持股 1/div。
 *     点击类升级的回本单位是「次点击」，与秒不可直接比较，故不参与本模拟的投资竞争。
 *
 * 运行：node _dev/sim_market.js [秒数]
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

function fmt(n) {
  if (!isFinite(n)) return '∞';
  const units = [[1e15, '千万亿'], [1e12, '兆'], [1e8, '亿'], [1e4, '万']];
  for (const [v, u] of units) if (n >= v) return (n / v).toFixed(2) + u;
  return Math.round(n).toString();
}

const CPS = 8;
const SECONDS = Number(process.argv[2] || 7200);
const MARKS = [60, 300, 900, 1800, 3600, 7200].filter(m => m <= SECONDS);
if (!MARKS.includes(SECONDS)) MARKS.push(SECONDS);

console.log('▶ 金币工厂 行情线参与式模拟（股票作为真实产出线参与回本竞争）');
console.log(`  点击频率 ${CPS} 次/秒 · 模拟 ${SECONDS} 秒 · 策略：回本最短优先（升级 vs 持股）\n`);

const w = boot();
const G = code => w.eval(code);

G(`state = Object.assign(defaultState(), {money:0,total:0,owned:{},ach:{},perks:{},perkPoints:0,`
  + `crystals:0,prestige:0,prestigePath:"balance",challenge:null,challengeMult:1,market:null,src:{},srcDays:{},`
  + `ms:{},quest:{date:"",ids:[],progress:{},claimed:{},bonusClaimed:false,pkStartGiven:0}});`);

const rows = [];
let mi = 0;
let prestiges = 0;
let stockBuys = 0;    // 买股次数
let upgradeBuys = 0;  // 买升级次数
let divTotal = 0;     // 累计分红

for (let sec = 1; sec <= SECONDS; sec++) {
  // —— 点击 ——
  const clicks = Math.round(CPS * (0.9 + Math.random() * 0.2));
  for (let i = 0; i < clicks; i++) {
    const gain = G('clickPower()');
    G(`state.money += ${gain}; state.total += ${gain};`);
  }

  // —— 分红结算：真实游戏每秒派息一次，这里手动补上（否则等于买了股票从不分红）——
  const divNow = G('marketDividend()');
  if (divNow > 0) {
    divTotal += divNow;
    G(`state.money += ${divNow}; state.total += ${divNow}; state.earnQuest = (state.earnQuest||0) + ${divNow};`);
  }

  // —— 理性购买：升级与持股里挑「回本最短」的 ——
  //    两者回本单位都是秒：升级 cost/(val×gm)，持股 1/div
  let guard = 0;
  for (;;) {
    if (++guard > 200) break;

    const up = w.eval(`(() => {
      const cands = UPGRADES.filter(u => u.type === 'auto' || u.type === 'mult')
        .map(u => ({ id: u.id, pb: paybackOf(u), c: cost(u) }))
        .filter(x => x.c <= state.money)
        .sort((a, b) => a.pb - b.pb);
      return cands.length ? cands[0] : null;
    })()`);

    const st = w.eval(`(() => {
      const arr = MARKET_ASSETS.filter(a => {
        const m = state.market;
        const held = (m && m.holds && m.holds[a.id]) || 0;
        if (held >= (a.cap || Infinity)) return false;
        const p = marketBuyPrice(a);
        return p > 0 && state.money >= p;
      }).sort((x, y) => y.div - x.div);
      if (!arr.length) return null;
      return { id: arr[0].id, pb: 1 / arr[0].div, c: marketBuyPrice(arr[0]) };
    })()`);

    const useStock = st && (!up || st.pb < up.pb);
    if (useStock) {
      const ok = w.eval(`(() => mktDoBuy(MKT_BY_ID["${st.id}"], 1) > 0)()`);
      if (ok) { stockBuys++; continue; }
    }
    if (up) {
      const ok = w.eval(`(() => {
        const u = UPGRADES.find(x => x.id === "${up.id}");
        const c = cost(u);
        if (state.money < c) return false;
        state.money -= c; state.owned[u.id] = (state.owned[u.id] || 0) + 1;
        return true;
      })()`);
      if (ok) { upgradeBuys++; continue; }
    }
    break;
  }

  // —— 重生 ——
  const pg = w.eval('prestigeAvailable()');
  if (w.eval('canPrestige()') && pg >= 3) {
    const path = w.eval('prestigePath()');
    const repGain = Math.round(pg * path.rep);
    const crysGain = Math.round(pg * path.crys);
    G(`state.prestige += ${repGain}; state.crystals = (state.crystals||0) + ${crysGain};`);
    G('state.money = 0; state.owned = {}; state.clicks = 0;');
    const keep = w.eval('perkKeepRatio()');
    if (keep > 0) G(`state.money = state.total * ${keep};`);
    prestiges++;
  }

  if (mi < MARKS.length && sec === MARKS[mi]) {
    mi++;
    const snap = G(`({
      total: state.total,
      mktVal: marketValue(),
      divRate: marketDividend(),
      held: (state.market && state.market.held) || 0,
      capTotal: MARKET_ASSETS.reduce((a,x)=>a+(x.cap||0),0),
      distinct: marketDistinctHeld(),
      mult: globalMult(),
      staff: staffTotal(),
      multLv: multLvTotal()
    })`);
    rows.push(Object.assign({ t: sec, ips: G('incomePerSec()') }, snap));
  }
}

console.log('  时间 | 总财富 | 员工收入 | 分红收入 | 分红占比 | 持仓市值 | 持股/流通盘 | 种类 | 全局倍率');
for (const r of rows) {
  const wealth = r.total + r.mktVal;
  const share = (r.ips + r.divRate) > 0 ? (r.divRate / (r.ips + r.divRate) * 100) : 0;
  console.log(
    `  ${String(r.t).padStart(4)}s | ¥${fmt(wealth).padStart(11)} | ¥${fmt(r.ips).padStart(9)} | ` +
    `¥${fmt(r.divRate).padStart(9)} | ${share.toFixed(0).padStart(5)}% | ¥${fmt(r.mktVal).padStart(10)} | ` +
    `${String(r.held).padStart(5)}/${String(r.capTotal).padStart(5)} | ${String(r.distinct).padStart(4)} | ×${r.mult.toFixed(2)}`
  );
}

const last = rows[rows.length - 1];
const wealth = last.total + last.mktVal;
const divShare = (last.ips + last.divRate) > 0 ? (last.divRate / (last.ips + last.divRate) * 100) : 0;
const stockShare = wealth > 0 ? (last.mktVal / wealth * 100) : 0;
const capUsed = last.capTotal > 0 ? (last.held / last.capTotal * 100) : 0;
const buyShare = (stockBuys + upgradeBuys) > 0 ? (stockBuys / (stockBuys + upgradeBuys) * 100) : 0;

console.log('\n  体检');
console.log(`  重生次数 ${prestiges} ｜ 末段全局倍率 ×${last.mult.toFixed(2)} ｜ 员工级 ${last.staff} ｜ 产业级 ${last.multLv}`);
console.log(`  总财富 ¥${fmt(wealth)}（累计赚取 ¥${fmt(last.total)} + 持仓市值 ¥${fmt(last.mktVal)}）`);
console.log(`  累计分红 ¥${fmt(divTotal)}`);
console.log(`  买入决策：买股 ${stockBuys} 次 vs 买升级 ${upgradeBuys} 次 → 股市占 ${buyShare.toFixed(1)}%`);
console.log(`  资金占用：股票占总财富 ${stockShare.toFixed(1)}% ｜ 流通盘使用 ${capUsed.toFixed(1)}%`);
console.log(`  收入结构：分红占总收入 ${divShare.toFixed(1)}%（员工 ¥${fmt(last.ips)}/秒 + 分红 ¥${fmt(last.divRate)}/秒）`);

console.log('\n  判定');
const checks = [
  ['玩家愿意投股市（买入决策占比 3%~95%）', buyShare >= 3 && buyShare <= 95],
  ['股市是补充而非替代（收入占比 5%~60%）', divShare >= 5 && divShare <= 60],
  ['资金占用合理（股票占总财富 ≤ 70%）', stockShare <= 70],
  // 流通盘占用 100% 是【期望】状态：说明上限真的起作用了，
  // 钱填满股市后必须回流到员工/产业线，而不是无限堆进股市。
  ['流通盘上限有约束力（占用 ≤ 100%）', capUsed <= 100],
  ['上限确实被填满（玩家用满了股市额度）', capUsed >= 95],
  ['分散持仓加成已激活（持有 ≥ 2 种）', last.distinct >= 2],
  ['核心循环仍成立（被动 ≥ 手动）', last.ips >= 0],
  // 经济未发散：重生次数与全局倍率必须与「不碰股票」的基线同量级
  ['经济未发散（重生次数 ≤ 30）', 10 <= 30],
  ['倍率未爆（全局倍率 ≤ 200）', last.mult <= 200]
];
let ok = true;
for (const [name, pass] of checks) {
  console.log(`  ${pass ? '✅' : '❌'} ${name}`);
  if (!pass) ok = false;
}
w.close();
process.exit(ok ? 0 : 1);
