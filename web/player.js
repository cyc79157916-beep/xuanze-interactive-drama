/* 互动短剧播放器：人员登记、数据上报、节点播放、互动选择和条件跳转 */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const params = new URLSearchParams(location.search);
  const DEBUG = params.get("debug") === "1";
  const EP_CN = ["", "一", "二", "三"];
  const STORAGE_KEY = "chongci.participant.session";
  const CFG = window.APP_CONFIG || { releaseVersion: "20261106-release10", dataEndpoint: "" };

  let story = null;
  let state = null;
  let score = 0;
  let path = [];
  let currentId = null;
  let playT0 = 0;
  let lastPlaySecs = null;
  let participant = null;
  let sessionId = null;
  let recapItems = [];

  async function init() {
    story = await (await fetch("../scripts/shots/story.json", { cache: "no-store" })).json();
    $("appTitle").textContent = story.title;
    reset();
    restoreSession();
    $("loginForm").addEventListener("submit", login);
    $("startBtn").addEventListener("click", startStory);
    $("restartBtn").addEventListener("click", restart);
    $("endRestartBtn").addEventListener("click", restart);
    $("changeUserBtn").addEventListener("click", changeUser);
    $("playPauseBtn").addEventListener("click", togglePlay);
    $("fullscreenBtn").addEventListener("click", fullscreen);
    $("muteBtn").addEventListener("click", () => {
      const v = $("video");
      v.muted = !v.muted;
      $("muteBtn").textContent = v.muted ? "🔇 已静音" : "🔊 声音开";
    });
    $("skipBtn").addEventListener("click", finishNode);
    $("missingSkip").addEventListener("click", finishNode);
    document.addEventListener("keydown", onKey);
    const v = $("video");
    v.addEventListener("click", togglePlay);
    v.ontimeupdate = () => { updateRecap(); updateDebug(); };
    v.onplay = updatePlayButton;
    v.onpause = updatePlayButton;
  }

  function newSessionId() {
    if (window.crypto && window.crypto.randomUUID) return window.crypto.randomUUID();
    return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
  }

  function restoreSession() {
    try {
      const saved = JSON.parse(sessionStorage.getItem(STORAGE_KEY));
      participant = Participant.normalize(saved.participant);
      sessionId = saved.sessionId || newSessionId();
      showStart();
    } catch (_) {
      showLogin();
    }
  }

  function login(event) {
    event.preventDefault();
    try {
      participant = Participant.normalize({
        department: $("departmentInput").value,
        name: $("nameInput").value
      });
      sessionId = newSessionId();
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ participant, sessionId }));
      $("loginError").textContent = "";
      track("participant_registered");
      showStart();
    } catch (e) {
      $("loginError").textContent = e.message;
    }
  }

  function showLogin() {
    $("video").pause();
    $("restartBtn").disabled = true;
    hide($("startOverlay"));
    hide($("choiceOverlay"));
    hide($("endOverlay"));
    hide($("missingOverlay"));
    hide($("recapOverlay"));
    hide($("scoreHud"));
    hide($("skipBtn"));
    show($("loginOverlay"));
  }

  function showStart() {
    $("restartBtn").disabled = false;
    hide($("loginOverlay"));
    hide($("endOverlay"));
    hide($("choiceOverlay"));
    hide($("missingOverlay"));
    hide($("scoreHud"));
    $("participantGreeting").textContent = `${participant.department} · ${participant.name}`;
    show($("startOverlay"));
    updateDebug();
  }

  function changeUser() {
    sessionStorage.removeItem(STORAGE_KEY);
    participant = null;
    sessionId = null;
    reset();
    $("loginForm").reset();
    $("loginError").textContent = "";
    showLogin();
    $("departmentInput").focus();
  }

  function startStory() {
    hide($("startOverlay"));
    track("session_started");
    go((DEBUG && params.get("node")) || story.start);
  }

  function track(event, data) {
    if (!CFG.dataEndpoint || !participant) return;
    const payload = {
      schema_version: 1,
      release_version: CFG.releaseVersion,
      event,
      occurred_at: new Date().toISOString(),
      session_id: sessionId,
      story_title: story.title,
      participant,
      data: data || {}
    };
    fetch(CFG.dataEndpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      keepalive: true
    }).catch(() => {});
  }

  function reset() {
    state = Object.assign({}, story.state);
    score = story.score.start;
    path = [];
    currentId = null;
    lastPlaySecs = null;
    updateHud(false);
    updateDebug();
  }

  function restart() {
    hide($("endOverlay"));
    reset();
    sessionId = newSessionId();
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ participant, sessionId }));
    track("session_started");
    go(story.start);
  }

  function go(id, depth) {
    if (!Participant.isRegistered(participant)) {
      showLogin();
      return;
    }
    depth = depth || 0;
    if (depth > 20) return showFatal("剧情图出现循环跳转，已中止");
    if (id == null) return showEnding();
    const node = story.nodes[id];
    if (!node) return showFatal(`剧情图里找不到节点：${id}`);
    currentId = id;
    if (node.ending) state.ending = node.ending;
    if (node.type === "router") return go(Engine.evalNext(node.next, state), depth + 1);
    if (node.type === "choice") return showChoice(id, node);
    playVideo(id, node);
    updateHud(false);
    updateDebug();
  }

  function finishNode() {
    const node = story.nodes[currentId];
    hide($("missingOverlay"));
    hide($("recapOverlay"));
    if (!node || node.type) return;
    go(Engine.evalNext(node.next, state));
  }

  function playVideo(id, node) {
    $("nodeTitle").textContent = DEBUG ? (node.title || id) : "";
    hide($("choiceOverlay"));
    hide($("missingOverlay"));
    hide($("recapOverlay"));
    if (DEBUG) show($("skipBtn"));
    else hide($("skipBtn"));
    const v = $("video");
    v.onerror = () => showMissing(id, node);
    v.onended = () => { lastPlaySecs = (performance.now() - playT0) / 1000; finishNode(); };
    v.src = `${Engine.videoFor(id, node, state)}?v=${CFG.releaseVersion}`;
    if (id === "e3_00") startRecap();
    playT0 = performance.now();
    v.play().catch(() => {
      $("nodeTitle").textContent = DEBUG ? `${node.title || id} · 请点击底部“播放 / 暂停”继续` : "请点击底部“播放 / 暂停”继续";
      updatePlayButton();
    });
  }

  function togglePlay() {
    const v = $("video");
    if (!v.currentSrc || !$("choiceOverlay").classList.contains("hidden")
      || !$("loginOverlay").classList.contains("hidden")
      || !$("startOverlay").classList.contains("hidden")
      || !$("endOverlay").classList.contains("hidden")) return;
    if (v.paused) v.play().catch(() => {});
    else v.pause();
  }

  function updatePlayButton() {
    $("playPauseBtn").textContent = $("video").paused ? "播放" : "暂停";
  }

  function fullscreen() {
    const stage = $("stage");
    const v = $("video");
    if (document.fullscreenElement) {
      document.exitFullscreen();
    } else if (stage.requestFullscreen) {
      stage.requestFullscreen().catch(() => {});
    } else if (v.webkitEnterFullscreen) {
      v.webkitEnterFullscreen();
    }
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
    hide($("skipBtn"));
    $("missingText").textContent = DEBUG
      ? `「${node.title || id}」视频加载失败，可跳过本段进行调试`
      : `「${node.title || id}」视频加载失败，请刷新页面或联系管理员`;
    if (DEBUG) show($("missingSkip"));
    else hide($("missingSkip"));
    show($("missingOverlay"));
  }

  function showChoice(id, node) {
    $("video").pause();
    hide($("skipBtn"));
    $("choiceTitle").textContent = `第${EP_CN[node.ep] || node.ep}集 · 选择${node.no}`;
    $("choicePrompt").textContent = node.prompt;
    const box = $("choiceOptions");
    box.innerHTML = "";
    node.options.forEach((opt, i) => {
      const btn = document.createElement("button");
      btn.type = "button";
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
    track("choice_made", { choice_no: node.no, label: opt.label, score_delta: delta, score });
    hide($("choiceOverlay"));
    updateHud(true);
    flashScore(delta);
    updateDebug();
    setTimeout(() => go(res.next), 1300);
  }

  function onKey(e) {
    const playing = currentId && story.nodes[currentId] && !story.nodes[currentId].type
      && $("choiceOverlay").classList.contains("hidden")
      && $("startOverlay").classList.contains("hidden")
      && $("loginOverlay").classList.contains("hidden")
      && $("endOverlay").classList.contains("hidden");
    if (DEBUG && (e.key === "s" || e.key === "S") && playing) {
      finishNode();
      return;
    }
    if ($("choiceOverlay").classList.contains("hidden")) return;
    const node = story.nodes[currentId];
    const i = parseInt(e.key, 10) - 1;
    if (node && node.type === "choice" && node.options[i]) pick(node, node.options[i]);
  }

  function updateHud(animate) {
    $("scoreNum").textContent = score;
    const hud = $("scoreHud");
    hud.className = "hud hidden " + (score >= 60 ? "good" : score >= 30 ? "warn" : "bad");
    if (animate) {
      hud.classList.remove("pulse");
      void hud.offsetWidth;
      hud.classList.add("pulse");
    }
  }

  function flashScore() {}

  function showEnding() {
    $("video").pause();
    hide($("skipBtn"));
    const ec = state.ending;
    $("endTitle").textContent = ec ? `结局${ec} ${story.endings[ec] || ""}` : "剧终";
    $("endParticipant").textContent = participant ? `${participant.department} · ${participant.name}` : "";
    $("endScore").textContent = `最终合规分：${score}`;
    $("endScore").className = score >= 60 ? "good" : score >= 30 ? "warn" : "bad";
    const ul = $("endPath");
    ul.innerHTML = "";
    if (!path.length) ul.innerHTML = "<li>本局没有做出选择</li>";
    for (const p of path) {
      const li = document.createElement("li");
      const sign = p.delta > 0 ? `+${p.delta}` : p.delta < 0 ? `−${Math.abs(p.delta)}` : "±0";
      li.innerHTML = `<b>选择${p.no}</b>　${p.prompt}<br>→ ${p.label}　<span class="${p.delta >= 0 ? "good" : "bad"}">${sign}</span>`;
      ul.appendChild(li);
    }
    track("ending_reached", { ending: ec, score, choices: path });
    show($("endOverlay"));
  }

  function showFatal(msg) {
    $("missingText").textContent = msg;
    hide($("missingSkip"));
    show($("missingOverlay"));
  }

  function updateDebug() {
    if (!DEBUG) return;
    show($("debugPanel"));
    const v = $("video");
    const file = v.currentSrc ? v.currentSrc.split("/").pop() : "-";
    $("debugPanel").textContent =
      `node: ${currentId}\nscore: ${score}\nsession: ${sessionId || "-"}\nvideo: ${file} ${v.currentTime.toFixed(1)}/${(v.duration || 0).toFixed(1)}s\n` +
      (lastPlaySecs == null ? "" : `上段实际播放: ${lastPlaySecs.toFixed(1)}s（墙钟）\n`)
      + JSON.stringify(state, null, 1);
  }

  function show(el) { el.classList.remove("hidden"); }
  function hide(el) { el.classList.add("hidden"); }

  init().catch(e => showFatal(`页面初始化失败：${e.message}，请刷新重试或联系管理员`));
})();
