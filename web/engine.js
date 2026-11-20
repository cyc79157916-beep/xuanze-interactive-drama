/* 互动剧情状态机：纯函数，浏览器和 Node 都能加载（Node 测试用） */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Engine = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const CIRCLED = "①②③④⑤⑥⑦⑧⑨";

  function clamp(v, min, max) {
    return Math.max(min, Math.min(max, v));
  }

  /* when 各键全等才命中 */
  function matchWhen(when, state) {
    return Object.entries(when || {}).every(([k, v]) => state[k] === v);
  }

  /* next / 选项的 to：字符串直接跳转；条件数组按序取第一个命中；null 为终点 */
  function evalNext(next, state) {
    if (next == null) return null;
    if (typeof next === "string") return next;
    for (const r of next) {
      if (!r.when || matchWhen(r.when, state)) return r.to;
    }
    return null;
  }

  /* 选中一个选项：分数加减（clamp 到 min/max）、set 并入状态、按新状态解析跳转目标 */
  function applyOption(score, state, option, scoreCfg) {
    const newScore = clamp(score + (option.score || 0), scoreCfg.min, scoreCfg.max);
    const newState = Object.assign({}, state, option.set || {});
    return { score: newScore, state: newState, next: evalNext(option.to, newState) };
  }

  /* 结局 ①…⑨ → 1…9（e3_law 法条卡视频文件名后缀） */
  function endingNum(ch) {
    const i = CIRCLED.indexOf(ch);
    return i < 0 ? 1 : i + 1;
  }

  function recapChoices(path) {
    return path.slice(-4);
  }

  function isCrossed(option) {
    return typeof option.crossed === "boolean" ? option.crossed : (option.score || 0) < 0;
  }

  /* 节点 → 视频文件路径（相对 web/ 页面） */
  function videoFor(nodeId, node, state) {
    if (nodeId === "e1") return "../output/final/ep1_full.mp4";
    if (nodeId === "e3_law") return `../output/final/ep3_e3_law__${endingNum(state.ending)}.mp4`;
    const variants = node.variants || [];
    const suffix = variants.length ? "__" + variants.map(k => `${k}${state[k]}`).join("_") : "";
    return `../output/final/ep${node.ep}_${nodeId}${suffix}.mp4`;
  }

  return { clamp, matchWhen, evalNext, applyOption, endingNum, recapChoices, isCrossed, videoFor, CIRCLED };
});
