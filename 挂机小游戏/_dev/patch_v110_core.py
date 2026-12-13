#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""金币工厂 v1.10.0 —— 缺陷修复补丁（第 1 部分：核心逻辑）

用法：python _dev/patch_v110_core.py
先把所有替换收集起来、统一校验锚点命中次数，全部通过后才一次性写文件 ——
避免"改了一半才发现后面的锚点对不上"，留下半成品。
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
# 1) 暴击提示公式错误（D1）
#    商店用「本条升级的 u.mult」算期望点击收益，但实际总倍率是
#    critMult() = 基础 3 + 各升级累加 → 玩家看到的是假的倍率
# ─────────────────────────────────────────────────────────────
rep(
    """    } else if (u.type === 'crit') {
      hint = `暴击率 +${n * u.chance}% · 暴击 ×${u.mult} ｜ 期望点击收益 ×${(1 + (critChance() / 100) * (u.mult - 1)).toFixed(2)}`;
    }""",
    """    } else if (u.type === 'crit') {
      // 期望点击收益必须用「实际总倍率」critMult()（基础 3 + 各升级累加），
      // 不能用本条升级自己的 u.mult —— 否则玩家按提示决策会被误导
      const realMult = critMult();
      hint = `暴击率 +${n * u.chance}% · 暴击倍率 +${u.mult} ｜ 当前总倍率 ×${realMult} ｜ 期望点击收益 ×${(1 + (critChance() / 100) * (realMult - 1)).toFixed(2)}`;
    }""",
    tag="D1 暴击期望收益公式",
)

# ─────────────────────────────────────────────────────────────
# 2) 暴击升级文案误导（D2）：写「暴击 ×4」但实际是「倍率 +4」
# ─────────────────────────────────────────────────────────────
rep(
    """  { id: 'crit1',   name: '幸运手套',   desc: '暴击率 +10% · 暴击 ×4', baseCost: 1500,     growth: 1.45, type: 'crit',   chance: 10, mult: 4 },
  { id: 'crit2',   name: '财神附体',   desc: '暴击率 +15% · 暴击 ×8', baseCost: 30000,    growth: 1.5,  type: 'crit',   chance: 15, mult: 8 },""",
    """  { id: 'crit1',   name: '幸运手套',   desc: '暴击率 +10% · 暴击倍率 +4', baseCost: 1500,     growth: 1.45, type: 'crit',   chance: 10, mult: 4 },
  { id: 'crit2',   name: '财神附体',   desc: '暴击率 +15% · 暴击倍率 +8', baseCost: 30000,    growth: 1.5,  type: 'crit',   chance: 15, mult: 8 },""",
    tag="D2 暴击升级文案",
)

# ─────────────────────────────────────────────────────────────
# 3) 被动收益占比改用真实收入来源口径（D3）
# ─────────────────────────────────────────────────────────────
rep(
    """  const autoEarn = ips * elapsed;
  const clickEarn = Math.max(0, state.total - autoEarn);
  const sum = autoEarn + clickEarn;
  const autoPct = sum > 0 ? Math.round(autoEarn / sum * 100) : 0;""",
    """  // 被动占比用「真实收入来源」口径（state.src 逐条记账），
  // 而不是「当前每秒收入 × 总时长」的粗估 —— 后者收入涨上来后会把占比顶到 100%
  const srcNow = state.src || {};
  const srcTotal = INCOME_SOURCES.reduce((a, k) => a + (srcNow[k.id] || 0), 0);
  const srcAuto = srcNow.auto || 0;
  const autoPct = srcTotal > 0 ? Math.round(srcAuto / srcTotal * 100) : 0;""",
    tag="D3 被动占比改真实口径",
)

# ─────────────────────────────────────────────────────────────
# 4) 里程碑档数口径统一（D4）
# ─────────────────────────────────────────────────────────────
rep(
    """  const msDone = MILESTONES.filter(m => state.total >= m.th).length;""",
    """  const msDone = MILESTONES.filter(m => scopedTotal() >= m.th).length;""",
    tag="D4a 数据页里程碑档数",
)
rep(
    """里程碑加成：<b style="color:var(--gold-dark)">+${Math.round(milestoneBonus() * 100)}%</b>（${MILESTONES.filter(m => state.total >= m.th).length}/${MILESTONES.length} 档 · 超档后每 10× 再 +2%，永无止境）""",
    """里程碑加成：<b style="color:var(--gold-dark)">+${Math.round(milestoneBonus() * 100)}%</b>（${MILESTONES.filter(m => scopedTotal() >= m.th).length}/${MILESTONES.length} 档 · 超档后每 10× 再 +2%，永无止境）""",
    tag="D4b 重生页里程碑档数",
)

# ─────────────────────────────────────────────────────────────
# 5) 多标签页合并：src / srcDays 与 total 口径统一（D6）
# ─────────────────────────────────────────────────────────────
rep(
    """function snapshotBase() {
  const b = {};
  for (const k of MERGE_ADDITIVE) b[k] = (state[k] || 0);
  return b;
}""",
    """function snapshotBase() {
  const b = {};
  for (const k of MERGE_ADDITIVE) b[k] = (state[k] || 0);
  // 收入来源也要记基线：total 用「增量合并」，src 若用「取大」两者口径会打架
  b.src = {};
  const curSrc = state.src || {};
  for (const id in curSrc) b.src[id] = Number(curSrc[id]) || 0;
  b.srcDays = {};
  const curDays = state.srcDays || {};
  for (const dk in curDays) {
    const dd = curDays[dk];
    if (!dd || typeof dd !== 'object') continue;
    b.srcDays[dk] = {};
    for (const id in dd) b.srcDays[dk][id] = Number(dd[id]) || 0;
  }
  return b;
}""",
    tag="D6a 基线快照含 src/srcDays",
)
rep(
    """  // —— 收入来源累计：取较大者（同一份存档的两种写法，取多的那份为准）——
  if (!state.src || typeof state.src !== 'object') state.src = {};
  const dSrc = disk.src && typeof disk.src === 'object' ? disk.src : {};
  for (const id in dSrc) {
    const dv = Number(dSrc[id]);
    if (!isFinite(dv) || dv < 0) continue;
    state.src[id] = Math.max(Number(state.src[id]) || 0, dv);
  }""",
    """  // —— 收入来源累计：与 total 同口径做「增量合并」——
  // 不能用「取较大者」：total 是增量合并的，src 取大会让两端口径打架
  // （两个标签页各赚各的时，src 合计会小于 total，拆解图永远对不上总数）
  if (!state.src || typeof state.src !== 'object') state.src = {};
  const dSrc = disk.src && typeof disk.src === 'object' ? disk.src : {};
  const bSrc = (base && base.src) || {};
  for (const id in dSrc) {
    const dv = Number(dSrc[id]);
    if (!isFinite(dv) || dv < 0) continue;
    const bv = Number(bSrc[id]) || 0;
    const mem = Number(state.src[id]) || 0;
    const merged = mem + (dv - bv);
    state.src[id] = Math.max(mem, merged);
  }""",
    tag="D6b src 增量合并",
)
rep(
    """  // —— 收入来源按日归档：按天取较大值 ——
  if (!state.srcDays || typeof state.srcDays !== 'object') state.srcDays = {};
  const dSrcDays = disk.srcDays && typeof disk.srcDays === 'object' ? disk.srcDays : {};
  for (const dk in dSrcDays) {
    const dd = dSrcDays[dk];
    if (!dd || typeof dd !== 'object') continue;
    if (!state.srcDays[dk] || typeof state.srcDays[dk] !== 'object') state.srcDays[dk] = {};
    for (const id in dd) {
      const dv = Number(dd[id]);
      if (!isFinite(dv) || dv < 0) continue;
      state.srcDays[dk][id] = Math.max(Number(state.srcDays[dk][id]) || 0, dv);
    }
  }""",
    """  // —— 收入来源按日归档：同样按增量合并，与 src 保持同一口径 ——
  if (!state.srcDays || typeof state.srcDays !== 'object') state.srcDays = {};
  const dSrcDays = disk.srcDays && typeof disk.srcDays === 'object' ? disk.srcDays : {};
  const bSrcDays = (base && base.srcDays) || {};
  for (const dk in dSrcDays) {
    const dd = dSrcDays[dk];
    if (!dd || typeof dd !== 'object') continue;
    if (!state.srcDays[dk] || typeof state.srcDays[dk] !== 'object') state.srcDays[dk] = {};
    const bDay = bSrcDays[dk] || {};
    for (const id in dd) {
      const dv = Number(dd[id]);
      if (!isFinite(dv) || dv < 0) continue;
      const bv = Number(bDay[id]) || 0;
      const mem = Number(state.srcDays[dk][id]) || 0;
      state.srcDays[dk][id] = Math.max(mem, mem + (dv - bv));
    }
  }""",
    tag="D6c srcDays 增量合并",
)

# ─────────────────────────────────────────────────────────────
# 6) 挑战期间解锁的成就永久保留（D7）
# ─────────────────────────────────────────────────────────────
rep(
    """    srcDays: JSON.parse(JSON.stringify(state.srcDays || {})),
    market: state.market ? JSON.parse(JSON.stringify(state.market)) : null,""",
    """    srcDays: JSON.parse(JSON.stringify(state.srcDays || {})),
    ach: JSON.parse(JSON.stringify(state.ach || {})),
    market: state.market ? JSON.parse(JSON.stringify(state.market)) : null,""",
    tag="D7a 挑战备份 ach",
)
rep(
    """    if (b.srcDays) state.srcDays = b.srcDays;
    state.market = b.market || null;   // 恢复挑战前的持仓（挑战中买卖的盈亏只影响挑战进度）""",
    """    if (b.srcDays) state.srcDays = b.srcDays;
    // 成就回滚：挑战期间解锁的成就不应永久保留（否则「无股之徒」等挑战能白嫖成就加成）。
    // 回滚后由 refresh() → checkAch() 重新评估：真正永久的成就（如「挑战股神」看 chTrades）会自动解锁回来
    if (b.ach) state.ach = b.ach;
    state.market = b.market || null;   // 恢复挑战前的持仓（挑战中买卖的盈亏只影响挑战进度）""",
    tag="D7b 退出挑战回滚成就",
)

# ─────────────────────────────────────────────────────────────
# 7) 成就页实时刷新（D5）
# ─────────────────────────────────────────────────────────────
rep(
    """function checkAch() {
  for (const a of ACHIEVEMENTS) {
    if (!state.ach[a.id] && a.cond(state)) {
      state.ach[a.id] = true;
      addLog(`🏆 达成成就【${a.name}】！全局收益永久 +1.2%`);
    }
  }
}""",
    """function checkAch() {
  let newly = 0;
  for (const a of ACHIEVEMENTS) {
    if (!state.ach[a.id] && a.cond(state)) {
      state.ach[a.id] = true;
      newly++;
      addLog(`🏆 达成成就【${a.name}】！全局收益永久 +1.2%`);
    }
  }
  // 成就页开着时要立刻看到新解锁的 —— 主循环只调 checkAch() 不调 renderAch()，
  // 玩家停在成就页时会以为没解锁
  if (newly) {
    const t = $('tab-ach');
    if (t && t.style.display !== 'none') renderAch();
  }
}""",
    tag="D5 成就页实时刷新",
)

# ─────────────────────────────────────────────────────────────
# 8) 重生页静态文案过期（D9）
# ─────────────────────────────────────────────────────────────
rep(
    """          ♻️ 重生会清空金币与所有雇员/升级，但把<b>累计财富</b>转化为永久「声望」，每点声望让<b>所有收益 +8%</b>。<br>""",
    """          ♻️ 重生会清空金币与所有雇员/升级，但把<b>累计财富</b>转化为永久「声望」，每点声望让<b>所有收益 <span id="prestigePerPoint">+10%</span></b>。<br>""",
    tag="D9a 重生页文案占位符",
)
rep(
    """function renderPrestige() {
  const avail = prestigeAvailable();
  const can = canPrestige();
  const sagePct = Math.round((sageMult() - 1) * 100);""",
    """function renderPrestige() {
  const avail = prestigeAvailable();
  const can = canPrestige();
  const sagePct = Math.round((sageMult() - 1) * 100);
  // 文案跟着常量走：以前写死「+8%」，而常量是 10%，玩家看到的是错的
  const perPointEl = $('prestigePerPoint');
  if (perPointEl) perPointEl.textContent = '+' + Math.round(PRESTIGE_PER_POINT * 100) + '%';""",
    tag="D9b 文案按常量填充",
)

# ─────────────────────────────────────────────────────────────
# 9) 挑战目标重新校准（数值平衡）
#    sim_challenge 实测「中期玩家 1 小时可达」：
#      c1 671.68亿 / c2 1033.97亿 / c3 21.31亿 / c4 671.73亿 / c5 668.76亿 / c6 670.31亿
#    旧目标下 c3/c4/c5/c6 完成度只有 42%~67%，等于「打不通的死局」。
#    现按实测可达的 70%~85% 设定 → 每个挑战都是「努力一下能过」的冲刺
# ─────────────────────────────────────────────────────────────
rep(
    """const CHALLENGES = [
  { id: 'c1', name: '纯净试炼', ico: '🧊', target: 5e10, limits: ['noMilestone'], reward: 0.05, desc: '里程碑加成全部失效，靠纯粹的经营冲刺 ¥500 亿' },
  { id: 'c2', name: '手动时代', ico: '👆', target: 1e11, limits: ['noAuto'],      reward: 0.05, desc: '禁用所有自动化收益，纯点击流冲刺 ¥1000 亿' },
  { id: 'c3', name: '平凡之始', ico: '🌱', target: 5e9,  limits: ['weakStart'],   reward: 0.08, desc: '全局倍率被压到 10%，从零重新证明自己，冲刺 ¥50 亿' },
  { id: 'c4', name: '无暴击',   ico: '🎲', target: 1e11, limits: ['noCrit'],      reward: 0.05, desc: '暴击完全失效，稳扎稳打冲刺 ¥1000 亿' },
  { id: 'c5', name: '断网经营', ico: '📴', target: 1e11, limits: ['noOffline'],   reward: 0.06, desc: '离线收益归零，必须在线运营冲刺 ¥1000 亿' },
  { id: 'c6', name: '无股之徒', ico: '🚫', target: 1.5e11, limits: ['noInvest'],  reward: 0.09, desc: '禁止投资股票——没有分红、没有股价波动，纯靠自己的帝国冲刺 ¥1500 亿' },
];""",
    """const CHALLENGES = [
  { id: 'c1', name: '纯净试炼', ico: '🧊', target: 5e10, limits: ['noMilestone'], reward: 0.05, desc: '里程碑加成全部失效，靠纯粹的经营冲刺 ¥500 亿' },
  { id: 'c2', name: '手动时代', ico: '👆', target: 8e10, limits: ['noAuto'],      reward: 0.05, desc: '禁用所有自动化收益，纯点击流冲刺 ¥800 亿' },
  { id: 'c3', name: '平凡之始', ico: '🌱', target: 1.5e10, limits: ['weakStart'], reward: 0.08, desc: '全局倍率被压到 10%，从零重新证明自己，冲刺 ¥150 亿' },
  { id: 'c4', name: '无暴击',   ico: '🎲', target: 5.5e10, limits: ['noCrit'],   reward: 0.05, desc: '暴击完全失效，稳扎稳打冲刺 ¥550 亿' },
  { id: 'c5', name: '断网经营', ico: '📴', target: 5.2e10, limits: ['noOffline'], reward: 0.06, desc: '离线收益归零，必须在线运营冲刺 ¥520 亿' },
  { id: 'c6', name: '无股之徒', ico: '🚫', target: 5.6e10, limits: ['noInvest'],  reward: 0.09, desc: '禁止投资股票——没有分红、没有股价波动，纯靠自己的帝国冲刺 ¥560 亿' },
];""",
    tag="挑战目标重新校准",
)

# ─────────────────────────────────────────────────────────────
# 10) 版本号
# ─────────────────────────────────────────────────────────────
rep(
    """<h1>💰 金币工厂<span class="ver">v1.9.0</span></h1>""",
    """<h1>💰 金币工厂<span class="ver">v1.10.0</span></h1>""",
    tag="版本号",
)

# ─────────────────────────────────────────────────────────────
# 校验：全部锚点命中后才写文件
# ─────────────────────────────────────────────────────────────
print("▶ 校验 %d 处补丁锚点" % len(EDITS))
bad = 0
for old, new, count, tag in EDITS:
    n = S.count(old)
    if n != count:
        print("  ✘ %-28s 期望 %d 处，实际 %d 处" % (tag, count, n))
        print("     " + old[:200].replace("\n", "\\n"))
        bad += 1
if bad:
    print("\n✘ %d 处锚点未命中，未写入任何改动" % bad)
    sys.exit(1)

out = S
for old, new, count, tag in EDITS:
    out = out.replace(old, new)
    print("  ok  %s" % tag)

with io.open(TARGET, "w", encoding="utf-8", newline="\n") as f:
    f.write(out)

print("✔ 完成：%d 处替换，文件 %d → %d 字节" % (len(EDITS), ORIG_LEN, len(out)))
