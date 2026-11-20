/* 状态机逻辑自测：node web/test.js（在项目根目录或 web/ 下跑都行） */
"use strict";
const fs = require("fs");
const path = require("path");
const Engine = require("./engine.js");

const story = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "scripts", "shots", "story.json"), "utf-8"));
const CFG = story.score;

let passed = 0, failed = 0;
function eq(actual, expect, name) {
  const ok = JSON.stringify(actual) === JSON.stringify(expect);
  console.log(`${ok ? "✓" : "✗"} ${name}${ok ? "" : `　期望 ${JSON.stringify(expect)}，实得 ${JSON.stringify(actual)}`}`);
  ok ? passed++ : failed++;
}

/* ---- 条件求值 ---- */
eq(Engine.evalNext("e2_00", {}), "e2_00", "next 为字符串：直接跳转");
eq(Engine.evalNext(null, {}), null, "next 为 null：终点");
eq(Engine.evalNext([{ when: { line: "D" }, to: "a" }, { to: "b" }], { line: "D" }), "a", "条件数组：命中 when");
eq(Engine.evalNext([{ when: { line: "D" }, to: "a" }, { to: "b" }], { line: "Q" }), "b", "条件数组：落到默认");
eq(Engine.evalNext([{ when: { drink: 2, drive: 1 }, to: "x" }, { to: "y" }], { drink: 2, drive: 0 }), "y", "多键 when：不全等不命中");

/* ---- score clamp ---- */
eq(Engine.applyOption(95, {}, { score: 15, to: "t" }, CFG).score, 100, "分数上限 clamp 到 100");
eq(Engine.applyOption(10, {}, { score: -40, to: "t" }, CFG).score, 0, "分数下限 clamp 到 0");
{
  const r = Engine.applyOption(60, story.state, story.nodes.c2.options[0], CFG);   // 发送资料
  eq(r.score, 30, "c2 发送资料：60-30=30");
  eq(r.state.line, "D", "c2 发送资料：set line=D 并入状态");
}

/* ---- c5 选项的条件 to ---- */
{
  const opt = story.nodes.c5.options[1];                                            // 自己开
  eq(Engine.applyOption(60, { drink: 1 }, opt, CFG).next, "e2_05b", "c5 自己开：drink=1 → e2_05b（酒驾被查）");
  eq(Engine.applyOption(60, { drink: 2 }, opt, CFG).next, "e2_05c", "c5 自己开：drink=2 → e2_05c（醉驾带走）");
}

/* ---- 越线选择回顾：饮酒本身不算，酒驾仍算 ---- */
eq(Engine.isCrossed(story.nodes.c4.options[0]), false, "以茶代酒不算越线");
eq(Engine.isCrossed(story.nodes.c4.options[1]), false, "只喝这一杯但未开车不算越线");
eq(Engine.isCrossed(story.nodes.c4.options[2]), false, "一杯接一杯但未开车不算越线");
eq(Engine.isCrossed(story.nodes.c5.options[0]), false, "喝酒后叫代驾不算越线");
eq(Engine.isCrossed(story.nodes.c5.options[1]), true, "酒后自己开车仍算越线");
eq(Engine.isCrossed(story.nodes.c1.options[0]), true, "未显式豁免的负分选项仍按越线处理");

/* ---- r_e2end 三路 ---- */
const r_e2end = story.nodes.r_e2end.next;
eq(Engine.evalNext(r_e2end, { line: "D" }), "e2_06D", "r_e2end：line=D → 纪检谈话");
eq(Engine.evalNext(r_e2end, { line: "Q" }), "e2_06Q", "r_e2end：line=Q → 纪检组来电话");
eq(Engine.evalNext(r_e2end, { line: "S" }), "e2_06S", "r_e2end：line=S → 民警上门（默认）");
eq(Engine.evalNext(r_e2end, { line: null }), "e2_06S", "r_e2end：line=null → 民警上门（默认）");

/* ---- r_e3 全部 8 条规则 + 优先级 ---- */
const r_e3 = story.nodes.r_e3.next;
const base = { tea: 0, line: null, report: 0, drink: 0, drive: 0, confess: null, ending: null };
eq(Engine.evalNext(r_e3, { ...base, drink: 2, drive: 1, line: "S", confess: "C" }), "e3_9", "r_e3 规则1：醉驾优先（压过 line=S/confess=C）");
eq(Engine.evalNext(r_e3, { ...base, line: "S" }), "e3_3", "r_e3 规则2：卖信息线 → 结局③");
eq(Engine.evalNext(r_e3, { ...base, line: "Q", drink: 1, drive: 1 }), "e3_2", "r_e3 规则3：清白线酒驾 → 结局②");
eq(Engine.evalNext(r_e3, { ...base, line: "Q" }), "e3_1a", "r_e3 规则4：清白线 → 结局①");
eq(Engine.evalNext(r_e3, { ...base, line: "Q", drink: 1, drive: 0 }), "e3_1a", "饮酒但未驾车仍到达结局①");
eq(Engine.evalNext(r_e3, { ...base, line: "D", confess: "A", drink: 1, drive: 1 }), "e3_5", "r_e3 规则5：刷单线坦白+酒驾 → 结局⑤");
eq(Engine.evalNext(r_e3, { ...base, line: "D", confess: "A" }), "e3_4", "r_e3 规则6：刷单线坦白 → 结局④");
eq(Engine.evalNext(r_e3, { ...base, line: "D", confess: "B" }), "e3_hide", "r_e3 规则7：刷单线隐瞒 → 先问⑦");
eq(Engine.evalNext(r_e3, { ...base, line: "D", confess: "C" }), "e3_8", "r_e3 规则8（默认）：推诿 → 结局⑧");
eq(Engine.evalNext(r_e3, { ...base, drink: 2, drive: 1 }), "e3_9", "任务书用例：drink=2 且 drive=1 → e3_9");

eq(story.title, "选择 · 警示教育互动短剧", "作品使用中性片名及完整说明");
eq(story.nodes[story.skip_intro], story.nodes.c1, "二刷跳过背景后直接到达第二集选择①");
eq(story.nodes[story.skip_intro].type, "choice", "跳过背景入口是互动选择而非背景视频");
eq(story.endings["①"], "坚守的收获", "结局①体现真实业绩的正向收获");
eq(story.endings["⑤"], "双重代价", "结局⑤使用中性标题");
eq(story.endings["⑧"], "错上加错", "结局⑧使用非刑罚加重式标题");
eq(story.ending_info["①"].result, "未给予处分；完成全部业绩任务；获得四季度业绩奖金", "结局①完成任务并获得奖金");
eq(Object.keys(story.ending_info).length, 9, "九种结局均有处理结果和法条说明");
eq(Object.entries(story.endings).every(([e]) => story.ending_info[e].result && story.ending_info[e].law), true, "九种结局的 result/law 均非空");
eq(story.nodes.c3.options[1].label, "挂断电话，留存来电记录", "选择③拒绝出售信息后保留线索");
eq(story.ending_info["⑨"].result.includes("卖信息"), false, "结局⑨清白线不显示卖信息处理");
eq(story.ending_info["⑨"].result_by_line.S.includes("有期徒刑8个月"), true, "结局⑨卖信息线显示对应处理");
eq(story.ending_info["⑨"].result_by_line.S.includes("提供客户资料线索移送"), false, "结局⑨卖信息线不混入刷单线处理");
eq(story.ending_info["⑨"].result_by_line.D.includes("提供客户资料线索移送"), true, "结局⑨刷单线显示对应处理");

/* ---- 结局 → 法条卡视频编号 ---- */
eq(Engine.endingNum("①"), 1, "结局① → __1");
eq(Engine.endingNum("⑨"), 9, "结局⑨ → __9");
eq(Engine.videoFor("e3_law", story.nodes.e3_law, { ending: "②" }),
  "../output/final/ep3_e3_law__2.mp4", "e3_law 按结局选视频文件");
eq(Engine.videoFor("e2_04", story.nodes.e2_04, {}), "../output/final/ep2_e2_04.mp4", "普通节点视频映射");
eq(Engine.videoFor("e1", story.nodes.e1, {}), "../output/final/ep1_full.mp4", "e1 视频映射");
eq(Engine.videoFor("e3_1a", story.nodes.e3_1a, { report: 1, tea: 0 }),
  "../output/final/ep3_e3_1a__report1_tea0.mp4", "第三集按 report/tea 选择视频变体");
eq(Engine.videoFor("e3_3", story.nodes.e3_3, { drive: 1 }),
  "../output/final/ep3_e3_3__drive1.mp4", "第三集结局③按 drive 选择视频变体");
eq(Engine.videoFor("e3_9", story.nodes.e3_9, { line: "S" }),
  "../output/final/ep3_e3_9__lineS.mp4", "第三集结局⑨按 line 选择视频变体");
eq(Engine.videoFor("e2_05", story.nodes.e2_05, { drink: 1 }),
  "../output/final/ep2_e2_05__drink1.mp4", "第二集酒后按 drink 选择视频变体");
eq(Engine.videoFor("e2_05", story.nodes.e2_05, { drink: 2 }),
  "../output/final/ep2_e2_05__drink2.mp4", "第二集醉驾前按 drink 选择视频变体");
eq(Engine.videoFor("e2_06D", story.nodes.e2_06D, { drive: 0 }),
  "../output/final/ep2_e2_06D__drive0.mp4", "第二集纪检谈话按 drive 选择视频变体");
eq(Engine.videoFor("e2_06Q", story.nodes.e2_06Q, { tea: 0, drive: 1 }),
  "../output/final/ep2_e2_06Q__tea0_drive1.mp4", "第二集纪检来电按 tea/drive 选择视频变体");

/* ---- 整线走查：清白线（应到达结局①）和醉驾线（应到达结局⑨）---- */
function walk(picks, start) {
  let score = CFG.start;
  let state = { ...base };
  let id = start || story.start;
  const trail = [];
  for (let step = 0; step < 100 && id != null; step++) {
    const node = story.nodes[id];
    trail.push(id);
    if (node.ending) state.ending = node.ending;
    if (node.type === "router") { id = Engine.evalNext(node.next, state); continue; }
    if (node.type === "choice") {
      const opt = node.options[picks[id] ?? 0];
      const r = Engine.applyOption(score, state, opt, CFG);
      score = r.score; state = r.state; id = r.next; continue;
    }
    id = Engine.evalNext(node.next, state);
  }
  return { score, state, trail };
}
{
  const w = walk({ c1: 1, c2: 1, c3: 0, c4: 0 });          // 婉拒、拒绝、报告、以茶代酒
  eq(w.state.ending, "①", "整线走查·清白线：到达结局①");
  eq(w.trail.includes("e2_06Q") && w.trail.includes("e3_1a") && w.trail.includes("e3_end"), true, "清白线路径经过 e2_06Q/e3_1a/e3_end");
  eq(w.trail[w.trail.length - 1], "e3_end", "清白线终点是片尾字幕");
  eq(Engine.endingNum(w.state.ending), 1, "清白线法条卡用 __1");
  eq(w.score, CFG.start + 5 + 15 + 15 + 5, "清白线记分：60+5+15+15+5=100");
}
{
  const w = walk({ c1: 0, c2: 0, c4: 2, c5: 1, c6: 2 });   // 收茶、发资料、喝开了、自己开、推诿
  eq(w.state.ending, "⑨", "整线走查·醉驾线：到达结局⑨");
  eq(w.trail.includes("e2_05c") && w.trail.includes("e3_9"), true, "醉驾线路径经过 e2_05c/e3_9");
  eq(w.score, Math.max(0, 60 - 10 - 30 - 20 - 30), "醉驾线记分：60-10-30-20-30=0（clamp）");
  eq(w.trail.includes("c6"), false, "醉驾线不经过纪检谈话 c6（直接被带走）");
}

{
  const missing = [];
  const endingsSeen = new Set();
  let completed = 0;
  function visit(id, state, score, depth) {
    if (depth > 100) return missing.push(`循环跳转：${id}`);
    if (id == null) {
      completed++;
      endingsSeen.add(state.ending);
      return;
    }
    const node = story.nodes[id];
    if (node.ending) state = { ...state, ending: node.ending };
    if (node.type === "router") return visit(Engine.evalNext(node.next, state), state, score, depth + 1);
    if (node.type === "choice") {
      for (const opt of node.options) {
        const r = Engine.applyOption(score, state, opt, CFG);
        visit(r.next, r.state, r.score, depth + 1);
      }
      return;
    }
    const file = Engine.videoFor(id, node, state);
    if (!fs.existsSync(path.resolve(__dirname, file))) missing.push(`${id}: ${file}`);
    visit(Engine.evalNext(node.next, state), state, score, depth + 1);
  }
  visit(story.start, { ...base }, CFG.start, 0);
  eq(missing, [], "全部剧情路径的视频文件均存在");
  eq(completed, 64, "全部 64 条观看路径均可达");
  eq(endingsSeen.size, 9, "9 种结局全部可达");
}

{
  const recapPaths = [];
  function visitRecap(id, currentState, currentScore, choices, recap) {
    if (id == null) {
      recapPaths.push(recap);
      return;
    }
    if (id === "e3_00") recap = choices;
    const node = story.nodes[id];
    if (node.type === "router") {
      visitRecap(Engine.evalNext(node.next, currentState), currentState, currentScore, choices, recap);
      return;
    }
    if (node.type === "choice") {
      for (const opt of node.options) {
        const r = Engine.applyOption(currentScore, currentState, opt, CFG);
        visitRecap(r.next, r.state, r.score, [...choices, { no: node.no }], recap);
      }
      return;
    }
    visitRecap(Engine.evalNext(node.next, currentState), currentState, currentScore, choices, recap);
  }
  visitRecap(story.start, { ...base }, CFG.start, [], null);
  eq(recapPaths.length, 64, "第三集回顾测试覆盖全部 64 条观看路径");
  eq(recapPaths.every(choices => {
    const recap = Engine.recapChoices(choices);
    return recap.length <= 4 && recap.some(choice => choice.no === "②");
  }), true, "第三集回顾不超过 4 项且全部包含选择②");
  eq(recapPaths.every(choices => {
    const recap = Engine.recapChoices(choices);
    return recap.every((choice, i) => choice === choices[choices.length - recap.length + i]);
  }), true, "第三集回顾顺序与实际选择顺序一致");
}

console.log(`\n${passed} 通过，${failed} 失败`);
process.exit(failed ? 1 : 0);
