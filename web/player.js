/* 互动短剧播放器：读 ../scripts/shots/story.json，按节点播放视频 / 弹出选择 / 条件跳转 */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const params = new URLSearchParams(location.search);
  const DEBUG = params.get("debug") === "1";
  const EP_CN = ["", "一", "二", "三"];

  let story = null;
  let state = null;
  let score = 0;
  let path = [];            // 本局选择记录（结局页路径回放）
  let currentId = null;
  let playT0 = 0;           // 播放入口的墙钟时间（debug 用）
  let lastPlaySecs = null;  // 上一段从起播到 ended 的实际墙钟秒数

  /* ---------------------------------------------------------- 初始化 */
  async function init() {
    story = await (await fetch("../scripts/shots/story.json", { cache: "no-store" })).json();
    $("appTitle").textContent = story.title;
    reset();
    $("startBtn").addEventListener("click", () => {
      hide($("startOverlay"));
      go(params.get("node") || story.start);
    });
    $("restartBtn").addEventListener("click", restart);
    $("endRestartBtn").addEventListener("click", restart);
    $("muteBtn").addEventListener("click", () => {
      const v = $("video");
      v.muted = !v.muted;
      $("muteBtn").textContent = v.muted ? "🔇 已静音" : "🔊 声音开";
    });
    $("skipBtn").addEventListener("click", () => finishNode());
    $("missingSkip").addEventListener("click", () => finishNode());
    document.addEventListener("keydown", onKey);
    const v = $("video");                                 // debug 面板里实时显示播放进度，便于排查
    v.ontimeupdate = () => { updateRecap(); updateDebug(); };
  }

  function reset() {
    state = Object.assign({}, story.state);
    score = story.score.start;
    path = [];
    currentId = null;
    updateHud(false);
    updateDebug();
  }

  function restart() {
    hide($("endOverlay"));
    reset();
    go(story.start);
  }

  /* ---------------------------------------------------------- 节点调度 */
  function go(id, depth) {
    depth = depth || 0;
    if (depth > 20) return showFatal("剧情图出现循环跳转，已中止");
    if (id == null) return showEnding();
    const node = story.nodes[id];
    if (!node) return showFatal(`剧情图里找不到节点：${id}`);
    currentId = id;
    if (node.ending) state.ending = node.ending;          // 到达结局节点：记下结局，供法条卡选片
    if (node.type === "router") return go(Engine.evalNext(node.next, state), depth + 1);
    if (node.type === "choice") return showChoice(id, node);
    playVideo(id, node);
    updateHud(false);
    updateDebug();
  }

  let recapItems = [];

  /* 当前视频节点播完 / 被跳过 → 按 next 跳转 */
  function finishNode() {
    const node = story.nodes[currentId];
    hide($("missingOverlay"));
    hide($("recapOverlay"));
    if (!node || node.type) return;
    go(Engine.evalNext(node.next, state));
  }

  /* ---------------------------------------------------------- 视频播放 */
  function playVideo(id, node) {
    $("nodeTitle").textContent = node.title || id;
    hide($("choiceOverlay"));
    hide($("missingOverlay"));
    hide($("recapOverlay"));
    show($("skipBtn"));
    const v = $("video");
    v.onerror = () => showMissing(id, node);              // 文件还没渲染出来：占位提示 + 可跳过
    v.onended = () => { lastPlaySecs = (performance.now() - playT0) / 1000; finishNode(); };
    v.src = `${Engine.videoFor(id, node, state)}?v=${params.get("v") || "20261105"}`;
    if (id === "e3_00") startRecap();
    playT0 = performance.now();
    v.play().catch(() => {});                             // 自动播放被拦时等用户点一下画面
  }

  function startRecap() {
    const ids = { "①": "c1", "②": "c2", "③": "c3", "④": "c4", "⑤": "c5", "⑥": "c6" };
    recapItems = path.slice(-4).filter(p => ids[p.no]).map(p => ({ image: ids[p.no], label: p.label }));
    $("recapImage").removeAttribute("src");
    delete $("recapImage").dataset.index;
    show($("recapTitle"));
    hide($("recapImage"));
    hide($("recapLabel"));
    show($("recapOverlay"));
  }

  function updateRecap() {
    if (currentId !== "e3_00" || $("recapOverlay").classList.contains("hidden")) return;
    const t = $("video").currentTime;
    if (t < 1 || !recapItems.length) return;
    const i = Math.min(Math.floor(t - 1), recapItems.length - 1);
    const item = recapItems[i];
    hide($("recapTitle"));
    if ($("recapImage").dataset.index !== String(i)) {
      $("recapImage").dataset.index = String(i);
      $("recapImage").src = `../output/_refs/recap_${item.image}.jpg`;
      $("recapLabel").textContent = `你选了——${item.label}`;
    }
    show($("recapImage"));
    show($("recapLabel"));
  }

  function showMissing(id, node) {
    show($("missingOverlay"));
    $("missingText").textContent = `「${node.title || id}」视频渲染中，请稍后再来`;
  }

  /* ---------------------------------------------------------- 选择点 */
  function showChoice(id, node) {
    const v = $("video");
    v.pause();
    hide($("skipBtn"));
    $("choiceTitle").textContent = `第${EP_CN[node.ep] || node.ep}集 · 选择${node.no}`;
    $("choicePrompt").textContent = node.prompt;
    const box = $("choiceOptions");
    box.innerHTML = "";
    node.options.forEach((opt, i) => {
      const btn = document.createElement("button");
      btn.className = "optionBtn";
      btn.innerHTML = `<span class="key">${i + 1}</span>${opt.label}`;
      btn.addEventListener("click", () => pick(node, opt));
      box.appendChild(btn);
    });
    show($("choiceOverlay"));
    updateDebug();
  }

  function pick(node, opt) {
    const res = Engine.applyOption(score, state, opt, story.score);
    const delta = res.score - score;
    score = res.score;
    state = res.state;
    path.push({ no: node.no, prompt: node.prompt, label: opt.label, delta });
    hide($("choiceOverlay"));
    updateHud(true);
    flashScore(delta);                                    // “合规分 +5 / −10”反馈动画，然后跳转
    updateDebug();
    setTimeout(() => go(res.next), 1300);
  }

  function onKey(e) {
    // 视频播放中按 s 跳过本段（审片/测试用）；选择点、开始页、结局页上不生效
    const playing = currentId && story.nodes[currentId] && !story.nodes[currentId].type
      && $("choiceOverlay").classList.contains("hidden")
      && $("startOverlay").classList.contains("hidden")
      && $("endOverlay").classList.contains("hidden");
    if ((e.key === "s" || e.key === "S") && playing) {
      finishNode();
      return;
    }
    if ($("choiceOverlay").classList.contains("hidden")) return;
    const node = story.nodes[currentId];
    const i = parseInt(e.key, 10) - 1;
    if (node && node.type === "choice" && node.options[i]) pick(node, node.options[i]);
  }

  /* ---------------------------------------------------------- HUD / 动画 */
  function updateHud(animate) {
    const el = $("scoreNum");
    el.textContent = score;
    const hud = $("scoreHud");
    hud.className = "hud " + (score >= 60 ? "good" : score >= 30 ? "warn" : "bad");
    if (animate) {
      hud.classList.remove("pulse");
      void hud.offsetWidth;                               // 重新触发 CSS 动画
      hud.classList.add("pulse");
    }
  }

  function flashScore(delta) {
    const el = $("scoreFlash");
    el.textContent = `合规分 ${delta >= 0 ? "+" : "−"}${Math.abs(delta)}`;
    el.className = "scoreFlash " + (delta >= 0 ? "up" : "down");
    void el.offsetWidth;
    el.classList.add("play");
  }

  /* ---------------------------------------------------------- 结局页 */
  function showEnding() {
    const v = $("video");
    v.pause();
    hide($("skipBtn"));
    const ec = state.ending;
    $("endTitle").textContent = ec ? `结局${ec} ${story.endings[ec] || ""}` : "剧终";
    $("endScore").textContent = `最终合规分：${score}`;
    $("endScore").className = score >= 60 ? "good" : score >= 30 ? "warn" : "bad";
    const ul = $("endPath");
    ul.innerHTML = "";
    if (!path.length) {
      ul.innerHTML = "<li>本局没有做出选择</li>";
    }
    for (const p of path) {
      const li = document.createElement("li");
      const sign = p.delta > 0 ? `+${p.delta}` : p.delta < 0 ? `−${Math.abs(p.delta)}` : "±0";
      li.innerHTML = `<b>选择${p.no}</b>　${p.prompt}<br>→ ${p.label}　<span class="${p.delta >= 0 ? "good" : "bad"}">${sign}</span>`;
      ul.appendChild(li);
    }
    show($("endOverlay"));
  }

  /* ---------------------------------------------------------- 工具 */
  function showFatal(msg) {
    $("missingText").textContent = msg;
    show($("missingOverlay"));
  }

  function updateDebug() {
    if (!DEBUG) return;
    show($("debugPanel"));
    const v = $("video");
    const file = v.currentSrc ? v.currentSrc.split("/").pop() : "-";
    $("debugPanel").textContent =
      `node: ${currentId}\nscore: ${score}\nvideo: ${file} ${v.currentTime.toFixed(1)}/${(v.duration || 0).toFixed(1)}s\n` +
      (lastPlaySecs == null ? "" : `上段实际播放: ${lastPlaySecs.toFixed(1)}s（墙钟）\n`)
      + JSON.stringify(state, null, 1);
  }

  function show(el) { el.classList.remove("hidden"); }
  function hide(el) { el.classList.add("hidden"); }

  init();
})();
