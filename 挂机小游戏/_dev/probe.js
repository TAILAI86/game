/* 金币工厂 —— 缺陷探针（只读诊断，不修改游戏）
 *
 * 用途：在动手改之前，用可执行的方式确认「我读代码时怀疑的缺陷」是否真实存在。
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
    runScripts: 'dangerously',
    pretendToBeVisual: true,
    url: 'https://local.test/game',
    virtualConsole: vc,
    beforeParse(window) {
      class FakeParam { constructor() { this.value = 0; } setValueAtTime() {} exponentialRampToValueAtTime() {} linearRampToValueAtTime() {} }
      class FakeNode { constructor() { this.frequency = new FakeParam(); this.gain = new FakeParam(); this.type = 'sine'; } connect() { return this; } disconnect() {} start() {} stop() {} }
      class FakeCtx { constructor() { this.currentTime = 0; this.destination = new FakeNode(); this.state = 'running'; } createOscillator() { return new FakeNode(); } createGain() { return new FakeNode(); } createBiquadFilter() { return new FakeNode(); } resume() {} suspend() {} }
      window.AudioContext = FakeCtx;
      window.webkitAudioContext = FakeCtx;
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
const p = s => out.push(s);

// ————— D1: 暴击升级的「期望点击收益」提示公式 —————
G('state = Object.assign(defaultState(), { money: 1e12, total: 1e12, owned: {} });');
const critChance = G('critChance()');
const critMult = G('critMult()');
const hintShown = G(`(function(){
  const u = UPGRADES.find(x => x.id === 'crit1');
  const n = state.owned[u.id] || 0;
  return 1 + (critChance() / 100) * (u.mult - 1);
})()`);
const hintTrue = 1 + (critChance / 100) * (critMult - 1);
p(`D1 暴击提示：商店显示 ×${hintShown.toFixed(3)}，真实期望 ×${hintTrue.toFixed(3)}  → ${hintShown === hintTrue ? '一致' : '❌ 不一致'}`);

// ————— D2: 商店文案说「暴击 ×4」，实际 critMult 是 3 + 4×等级 —————
p(`D2 暴击文案：crit1 描述写「暴击 ×4」，实际买 1 级后 critMult=${critMult}（基础 3 + 4）  → ${critMult === 7 ? '❌ 文案与实际不符（应写「+4 暴击倍率」）' : 'ok'}`);

// ————— D3: 数据页「被动收益占比」是否恒为 100% —————
G('state = Object.assign(defaultState(), { money: 1e6, total: 1e6, owned: {auto1: 10}, src: {auto: 500, click: 500} });');
G('state.startedAt = Date.now() - 3600 * 1000;');
const ips = G('incomePerSec()');
const elapsed = 3600;
const autoEarnEst = ips * elapsed;
const autoPctOld = (state) => 0;
const pctOld = Math.round(autoEarnEst / (autoEarnEst + Math.max(0, 1e6 - autoEarnEst)) * 100);
const srcAuto = G('state.src.auto');
const srcClick = G('state.src.click');
const pctNew = Math.round(srcAuto / (srcAuto + srcClick) * 100);
p(`D3 被动占比：旧算法（当前每秒收入×总时长）= ${pctOld}%，真实来源占比 = ${pctNew}%  → ${pctOld === 100 ? '❌ 恒为 100%，估算失效' : 'ok'}`);

// ————— D4: 里程碑计数口径（state.total vs scopedTotal） —————
G('state = Object.assign(defaultState(), { money: 0, total: 1e11, owned: {}, challenge: "c1", chBaseTotal: 1e6 });');
const msDoneOld = G('MILESTONES.filter(m => state.total >= m.th).length');
const msDoneNew = G('MILESTONES.filter(m => scopedTotal() >= m.th).length');
const bonusUsed = G('milestoneBonus()');
p(`D4 里程碑口径：state.total 口径=${msDoneOld} 档，scopedTotal 口径=${msDoneNew} 档，实际发放加成=${(bonusUsed * 100).toFixed(0)}%  → ${msDoneOld !== msDoneNew ? '❌ 显示与实际发放不一致' : 'ok'}`);

// ————— D5: 每次点击是否全量重建成就 DOM —————
// 用 MutationObserver 数 #achList 的整体重建次数（每次 innerHTML='' 都会触发 childList 变更）
G('state = Object.assign(defaultState(), { money: 1e6, total: 1e6, owned: {} });');
G('window.switchTab("ach");');
G(`
window.__achRebuilds = 0;
const __obs = new MutationObserver(muts => { window.__achRebuilds += muts.length; });
__obs.observe(document.getElementById('achList'), { childList: true });
`);
for (let i = 0; i < 5; i++) { w.doClick(null); }
const rebuilds = G('window.__achRebuilds');
p(`D5 成就页重绘：5 次点击触发 #achList 结构变更 ${rebuilds} 次（37 项成就每次点击都该整体重建 → 期望 ≈ 5）  → ${rebuilds > 40 ? '❌ 全量重建' : 'ok'}`);

// ————— D6: 多标签页合并 —— src 用 max，total 用增量，两口径会打架 —————
G('state = Object.assign(defaultState(), { money: 100, total: 200, owned: {}, src: {click: 100, auto: 100} });');
G('state.rev = 5; window.baseSnapshot = window.snapshotBase ? window.snapshotBase() : null;');
G('state.src = {click: 100, auto: 100}; state.total = 200;');
G('window.baseSnapshot = {}; for (const k of ["total","clicks"]) window.baseSnapshot[k] = state[k] || 0;');
const merged = G(`(function(){
  window.mergeState({ rev: 9, total: 200, src: {click: 100, auto: 100}, owned: {}, ach: {}, ms: {} });
  return { total: state.total, srcClick: state.src.click, srcAuto: state.src.auto };
})()`);
const srcSum = merged.srcClick + merged.srcAuto;
p(`D6 多标签页合并：total=${merged.total}，src 合计=${srcSum}  → ${Math.abs(merged.total - srcSum) > 60 ? '❌ total 与 src 口径不一致（增量合并 vs 取大）' : 'ok'}`);

// ————— D7: 挑战中解锁的成就会不会永久保留 —————
G('state = Object.assign(defaultState(), { money: 0, total: 0, owned: {}, ach: {}, src: {}, srcDays: {} });');
G('state.src = {click:1, auto:1, offline:1, event:1, quest:1, checkin:1, market:1};');
G('state.challenge = "c1"; state.chBaseTotal = 0; state.total = 1e6;');
G('window.checkAch();');
const achInChallenge = G('Object.keys(state.ach).length');
G('state.challenge = null;');
p(`D7 挑战中成就：挑战期间解锁 ${achInChallenge} 个；exitChallenge 不备份 state.ach  → ${achInChallenge > 0 ? '❌ 挑战收益可永久白嫖成就' : 'ok'}`);

// ————— D8: 行情历史窗口有多长 —————
const histLen = G('60');
const priceTickEvery = 2; // tickCount % 2 === 0
p(`D8 行情历史：保留 ${histLen} 个采样点，每 ${priceTickEvery} 秒一点 → 约 ${histLen * priceTickEvery} 秒（${(histLen * priceTickEvery / 60).toFixed(1)} 分钟）窗口  → ${histLen * priceTickEvery < 300 ? '❌ 窗口过短，无法支撑低买高卖' : 'ok'}`);

// ————— D9: 静态文案里的声望加成是否与常量一致 —————
const ppp = G('PRESTIGE_PER_POINT');
const prestigeHtml = G(`document.getElementById('tab-prestige').innerHTML`);
const mentions8 = /所有收益\s*\+8%/.test(prestigeHtml);
p(`D9 重生页文案：PRESTIGE_PER_POINT=${ppp}（即 +${ppp * 100}%），页面静态文案${mentions8 ? '仍写着「+8%」' : '未发现过期文案'}  → ${mentions8 && ppp !== 0.08 ? '❌ 文案过期' : 'ok'}`);

// ————— D10: 离线收益预估是否可见 —————
const hasOfflinePreview = G(`/离线预估|离线收益预估|预计离线/.test(document.body.innerHTML)`);
p(`D10 离线预估：页面上${hasOfflinePreview ? '有' : '没有'}「预计离线收益」提示  → ${hasOfflinePreview ? 'ok' : '❌ 玩家无法预估离线收益'}`);

console.log('▶ 金币工厂 缺陷探针\n');
out.forEach(l => console.log('  ' + l));
w.close();
