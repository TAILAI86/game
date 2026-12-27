/* 金币工厂 —— 行情大厅新界面截图（人工走查用）
 * 目的：确认 v1.11.0 新增的「持仓组合面板」「流通盘占用」「卖一半按钮」排版正常。
 *
 * ⚠ 重要：Edge 无头模式有 504px 的最小视口宽度 —— 直接用 --window-size=390 截图，
 *    实际会按 489px 渲染再裁剪，画面右侧会被切掉，看起来像布局溢出（假警报）。
 *    要拍真正的手机宽度，必须用 iframe 承载（iframe 内部的媒体查询按自身宽度生效），
 *    这也是 _dev/responsive.js 一直在用的办法。
 *
 * 用法：node _dev/shot_market.js
 */
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const EDGE_CANDIDATES = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe'
];
const EDGE = EDGE_CANDIDATES.find(p => fs.existsSync(p));
if (!EDGE) { console.error('找不到浏览器'); process.exit(2); }

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, '金币工厂.html'), 'utf8');
const OUT = path.join(__dirname, 'shots');
fs.mkdirSync(OUT, { recursive: true });

const GAME_URL = 'file:///' + encodeURI(path.join(ROOT, '金币工厂.html').replace(/\\/g, '/'));

// 造一份「有股票持仓」的存档：3 种股票各持一些，第 4 种空仓（对照满仓 / 未满仓两种状态）
const SEED = `
  state.money = 5.2e6; state.total = 8.6e6;
  state.market = ensureMarket(null);
  state.market.prices = { ma1: 118, ma2: 66, ma3: 232, ma4: 800 };
  state.market.holds  = { ma1: 900, ma2: 1500, ma3: 400, ma4: 0 };
  state.market.cost   = { ma1: 90000, ma2: 84000, ma3: 100000, ma4: 0 };
  state.market.held   = 2800;
  state.market.trades = 23; state.market.wins = 9;
  state.market.profit = 62000; state.market.dividends = 41000;
  for (var i = 0; i < 150; i++) {
    state.market.hist.ma1.push(100 + Math.sin(i/9)*20 + i*0.14);
    state.market.hist.ma2.push(60  + Math.cos(i/7)*8  + i*0.06);
    state.market.hist.ma3.push(240 + Math.sin(i/11)*34 + i*0.2);
    state.market.hist.ma4.push(800 + Math.cos(i/13)*90);
  }
  state.src = { click: 1.2e5, auto: 4.6e6, offline: 8e4, event: 2.1e4,
                quest: 6e3, checkin: 9e3, div: 4.1e4, gain: 6.2e4 };
  switchTab('market'); renderMarket(); renderMoney(); renderGoal();
`;

// iframe 宿主页：固定宽度，iframe 内部按自身宽度跑媒体查询
function host(w, h) {
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0;background:#f6f7fb}
iframe{width:${w}px;height:${h}px;border:0;display:block}
</style></head><body>
<iframe id="f" src="${GAME_URL}"></iframe>
<script>
window.addEventListener('load', function(){
  setTimeout(function(){
    var w = document.getElementById('f').contentWindow;
    try { w.eval(${JSON.stringify(SEED)}); } catch(e) { document.title = 'SEED_ERR: ' + e.message; }
  }, 900);
});
<\/script></body></html>`;
}

const views = [
  { name: 'market_desktop', w: 1280, h: 1000 },
  { name: 'market_mobile', w: 390, h: 1200 }
];

console.log('▶ 行情大厅截图（iframe 精确视口，规避 Edge 无头 504px 下限）');
for (const v of views) {
  const file = path.join(OUT, '_host_' + v.name + '.html');
  fs.writeFileSync(file, host(v.w, v.h), 'utf8');
  const shot = path.join(OUT, v.name + '.png');
  try {
    execFileSync(EDGE, [
      '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
      '--allow-file-access-from-files',
      '--window-size=1500,1400', `--screenshot=${shot}`, '--virtual-time-budget=4000',
      'file:///' + encodeURI(file.replace(/\\/g, '/'))
    ], { stdio: 'ignore', timeout: 60000 });
    console.log('  ✅ ' + v.name + '（视口 ' + v.w + 'px）→ ' + shot);
  } catch (e) {
    console.log('  ❌ ' + v.name + ' 截图失败: ' + (e && e.message));
  }
  fs.unlinkSync(file);
}
console.log('完成，截图在 ' + OUT);
