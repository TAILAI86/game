/* 金币工厂 —— 行情线经济体检
 *
 * 背景：sim.js / sim_challenge.js 都没有建模股票系统，
 *       意味着「第四条收入线」从来没做过平衡校准。
 *       这个脚本专门回答：把一笔现金投进股市 vs 投进员工升级，谁的边际收益更高？
 *
 * 运行：node _dev/balance_market.js
 */

const MARKET_ASSETS = [
  { id: 'ma1', name: '深空矿业', base: 100, vol: 0.030, div: 0.0022 },
  { id: 'ma2', name: '奶茶连锁', base: 60,  vol: 0.018, div: 0.0040 },
  { id: 'ma3', name: '蓝天航空', base: 240, vol: 0.026, div: 0.0018 },
  { id: 'ma4', name: '坦克工坊', base: 800, vol: 0.042, div: 0.0014 },
];
const AUTO = [
  { id: 'auto1', name: '兼职小时工', baseCost: 100,    growth: 1.25, val: 2 },
  { id: 'auto2', name: '收银小妹',   baseCost: 800,    growth: 1.28, val: 10 },
  { id: 'auto3', name: '进货经理',   baseCost: 6000,   growth: 1.30, val: 60 },
  { id: 'auto4', name: '连锁分店',   baseCost: 50000,  growth: 1.32, val: 400 },
  { id: 'auto5', name: '上市集团',   baseCost: 500000, growth: 1.35, val: 3000 },
];

/* 把全部现金按「回本最短」贪心投入员工升级，返回每秒收入 */
function bestAutoIncome(cash) {
  const owned = {};
  let ips = 0, spent = cash;
  // 贪心：每次买当前回本最短且买得起的那一级
  for (let iter = 0; iter < 400; iter++) {
    let best = null, bestPb = Infinity;
    for (const u of AUTO) {
      const n = owned[u.id] || 0;
      const c = u.baseCost * Math.pow(u.growth, n);
      if (c > spent) continue;
      const pb = c / u.val;              // 回本秒数
      if (pb < bestPb) { bestPb = pb; best = { u, c }; }
    }
    if (!best) break;
    spent -= best.c;
    owned[best.u.id] = (owned[best.u.id] || 0) + 1;
    ips += best.u.val;
  }
  return { ips, spent };
}

/* 把全部现金按基准价买成股票，返回每秒分红 */
function bestStockIncome(cash) {
  let div = 0, spent = 0;
  for (const a of MARKET_ASSETS) {
    const n = Math.floor(cash / a.base);
    if (n <= 0) continue;
    spent += n * a.base;
    div += n * a.base * a.div;
  }
  return { div, spent };
}

console.log('▶ 行情线经济体检（不含 globalMult 倍率，纯基准价）\n');

console.log('  现金      | 员工升级 每秒 | 股票分红 每秒 | 倍率差   | 股票最优回本');
console.log('  --------- | -------------- | -------------- | -------- | ------------');
const cashLevels = [1e3, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9];
for (const cash of cashLevels) {
  const a = bestAutoIncome(cash);
  const s = bestStockIncome(cash);
  const bestDiv = Math.max(...MARKET_ASSETS.map(x => x.base * x.div));
  const ratio = a.ips > 0 ? s.div / a.ips : 0;
  console.log(
    `  ¥${String(cash).padStart(9)} | ${String(Math.round(a.ips)).padStart(12)} | ` +
    `${String(Math.round(s.div)).padStart(14)} | ${(ratio >= 1 ? '×' + ratio.toFixed(1) : '×' + ratio.toFixed(2)).padStart(8)} | ` +
    `${(1 / bestDiv).toFixed(0)} 秒`
  );
}

console.log('\n  —— 单只股票的分红回本（回本 = 股价 / (股价 × div) = 1/div，与股价无关）——');
for (const a of MARKET_ASSETS) {
  console.log(`  ${a.name.padEnd(6)} 基准价 ¥${String(a.base).padStart(4)}  分红率 ${(a.div * 100).toFixed(2)}%/秒  回本 ${(1 / a.div).toFixed(0)} 秒  波动 ${(a.vol * 100).toFixed(1)}%`);
}
console.log('\n  —— 员工升级的边际回本（第 1 级）——');
for (const u of AUTO) {
  console.log(`  ${u.name.padEnd(6)} ¥${String(u.baseCost).padStart(6)} → +${String(u.val).padStart(4)}/秒  回本 ${(u.baseCost / u.val).toFixed(0)} 秒  涨价 ${(u.growth - 1) * 100}%/级`);
}

console.log('\n  —— 若要让「最优股票」的回本与「最优员工升级」持平，div 应为 ——');
const bestAutoPb = Math.min(...AUTO.map(u => u.baseCost / u.val));
console.log(`  目标回本 ≈ ${bestAutoPb} 秒 → div ≈ ${(1 / bestAutoPb).toFixed(5)}（当前最优 ma2 = 0.0040）`);
console.log('  注意：分红按「当前股价百分比」计，回本 = 1/div，与股价高低无关；');
console.log('        股价涨跌影响的是「持股收益率」与「低买高卖的差价」，不是回本速度。');
