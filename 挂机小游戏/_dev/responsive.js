/* 响应式体检：多档宽度下检查横向溢出与关键元素越界
 *
 * 技巧：Edge 无头模式视口有 489px 下限，测不了真窄屏。
 * 这里用 iframe 承载游戏 —— iframe 内部的媒体查询按 iframe 自身宽度生效，
 * 于是可以真正验证 320 / 360 / 390 等手机宽度。
 *
 * 用法：node _dev/responsive.js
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
const GAME_URL = 'file:///' + encodeURI(path.join(ROOT, '金币工厂.html').replace(/\\/g, '/'));

/* iframe 宿主页：固定宽度，跨域 file:// 同源，父页面可读取 iframe 内的 DOM */
const HOST = (w, h) => `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0;background:#fff}
iframe{width:${w}px;height:${h}px;border:0;display:block}
</style></head><body>
<iframe id="f" src="${GAME_URL}"></iframe>
<script>
window.addEventListener('load', function(){
  setTimeout(function(){
    var de = document.documentElement;
    var w = document.getElementById('f').contentWindow;
    var d = w.document;
    var de2 = d.documentElement;
    var m = { cw: de2.clientWidth, sw: de2.scrollWidth };
    function box(sel){ var e=d.querySelector(sel); if(!e) return null; var r=e.getBoundingClientRect(); return {w:Math.round(r.width),h:Math.round(r.height),t:Math.round(r.top)}; }
    m.coin = box('#coinBtn'); m.tabs = box('.tabs'); m.layout = box('.layout');
    m.right = box('.right'); m.left = box('.left'); m.sub = box('.subtitle');
    m.shopRow = box('#shopList .shop-item'); m.shopBtns = box('#shopList .btns');
    m.tabOverflow = (function(){ var t=d.querySelector('.tabs'); return t ? t.scrollWidth > t.clientWidth + 1 : false; })();
    m.tabsVisible = (function(){ var t=d.querySelector('.tabs'); return t ? Math.round(t.getBoundingClientRect().width) : 0; })();
    var wide=[];
    d.querySelectorAll('.panel,.shop-item,.metric,.tabs,.goal-bar,.toolbar,.hint,.block-tag,.stat').forEach(function(el){
      var r = el.getBoundingClientRect();
      if (r.right > de2.clientWidth + 1.5 || r.left < -1.5)
        wide.push((el.tagName+'.'+String(el.className||'')).slice(0,40)+'|l='+Math.round(r.left)+',r='+Math.round(r.right));
    });
    m.wide = wide;

    // —— 行情页也要测 ——
    // 之前只测商店页，行情大厅（指标块 / 持仓组合面板 / 排序条）从来没被量过，
    // 于是「指标块被强制 4 列」这类溢出问题一直测不出来。这里补上。
    var mkt = {};
    try {
      w.eval("switchTab('market')");
      // 造一份有持仓的存档，让持仓组合面板真的有内容
      w.eval("(function(){ state.money=5e6; state.total=8e6; state.market=null;"
        + " state.market=ensureMarket(state.market);"
        + " state.market.prices={ma1:118,ma2:66,ma3:232,ma4:800};"
        + " state.market.holds={ma1:900,ma2:1500,ma3:400,ma4:0};"
        + " state.market.cost={ma1:90000,ma2:84000,ma3:100000,ma4:0};"
        + " state.market.held=2800; renderMarket(); })()");
      mkt.metric = box('.mkt-metrics .metric');
      mkt.metricGrid = box('.mkt-metrics');
      mkt.pfRow = box('.pf-row');
      mkt.pfHead = box('.pf-head');
      mkt.sortBar = box('#mktSort');
      mkt.card = box('.sub-card');
      mkt.btnRow = box('.sub-card .mbtns');
      var mktWide = [];
      d.querySelectorAll('.mkt-metrics,.mkt-metrics .metric,.mkt-portfolio,.pf-row,.pf-head,.pf-note,.mkt-tools,.sort-bar,.sub-card,.sub-card .mbtns,.mo-row,.mo-in').forEach(function(el){
        var r = el.getBoundingClientRect();
        if (r.right > de2.clientWidth + 1.5 || r.left < -1.5)
          mktWide.push((el.tagName+'.'+String(el.className||'')).slice(0,40)+'|l='+Math.round(r.left)+',r='+Math.round(r.right));
      });
      mkt.wide = mktWide;
      mkt.gridCols = (function(){
        var g = d.querySelector('.mkt-metrics');
        if (!g) return 0;
        return getComputedStyle(g).gridTemplateColumns.split(' ').length;
      })();
    } catch (e) { mkt.err = String(e && e.message || e); }
    m.mkt = mkt;

    m.errors = (w.__errs||[]).length;
    document.title = 'PROBE::' + JSON.stringify(m);
  }, 700);
});
<\/script></body></html>`;

const WIDTHS = [320, 360, 390, 414, 480, 600, 768, 1024, 1440];
let fail = 0;

console.log('▶ 响应式体检（iframe 精确视口）');
for (const w of WIDTHS) {
  const file = path.join(__dirname, 'shots', `_resp_${w}.html`);
  fs.writeFileSync(file, HOST(w, 900), 'utf8');
  const url = 'file:///' + encodeURI(file.replace(/\\/g, '/'));
  let dom = '';
  try {
    dom = execFileSync(EDGE, [
      '--headless=new', '--disable-gpu', '--no-sandbox', '--allow-file-access-from-files',
      '--virtual-time-budget=4000', '--window-size=1500,1000', '--dump-dom', url
    ], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], timeout: 60000, maxBuffer: 64 * 1024 * 1024 });
  } catch (e) { console.log(`  ${w}px  测量失败: ${e.message}`); fail++; continue; }
  const m = dom.match(/PROBE::(\{[\s\S]*?\})<\/title>/);
  fs.unlinkSync(file);
  if (!m) { console.log(`  ${w}px  未取到测量值`); fail++; continue; }
  let r; try { r = JSON.parse(m[1].replace(/&quot;/g, '"')); } catch (e) { console.log(`  ${w}px  解析失败`); fail++; continue; }
  const overflow = r.sw > r.cw + 1;
  const wide = r.wide || [];
  const mkt = r.mkt || {};
  const mktWide = mkt.wide || [];
  // 行情页的指标块在窄屏必须换列
  // （iframe 宽度与媒体查询宽度一致，这里按视口宽度判定允许的最大列数）
  const cols = mkt.gridCols || 0;
  const maxCols = r.cw <= 400 ? 2 : (r.cw <= 900 ? 2 : 4);
  const colsOk = cols === 0 || cols <= maxCols;
  const bad = overflow || wide.length > 0 || mktWide.length > 0 || !colsOk;
  if (bad) fail++;
  console.log(
    `  ${String(w).padStart(4)}px | 溢出 ${overflow ? '❌ ' + r.sw + '>' + r.cw : '✅ 无'}` +
    ` | 越界 ${wide.length ? '❌ ' + wide.slice(0, 2).join(' ') : '✅ 0'}` +
    ` | 金币钮 ${r.coin ? r.coin.w + 'px' : '?'}` +
    ` | 商店行 ${r.shopRow ? r.shopRow.w + 'px' : '?'}` +
    ` | 按钮区 ${r.shopBtns ? r.shopBtns.w + 'px' : '?'}` +
    ` | 标签横滑 ${r.tabOverflow ? '是' : '否'}` +
    ` | 行情越界 ${mktWide.length ? '❌ ' + mktWide.slice(0, 2).join(' ') : '✅ 0'}` +
    ` | 行情指标 ${cols || '?'}列(≤${maxCols}) ${colsOk ? '✅' : '❌'}` +
    ` | 持仓行 ${mkt.pfRow ? mkt.pfRow.w + 'px' : '—'}`
  );
}
console.log(fail ? `\n❌ ${fail} 档存在布局问题` : '\n✅ 全部宽度均无横向溢出与元素越界');
process.exit(fail ? 1 : 0);
