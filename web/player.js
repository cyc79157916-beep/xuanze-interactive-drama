/* 互动短剧播放器：人员登记、数据上报、节点播放、互动选择和条件跳转 */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const params = new URLSearchParams(location.search);
  const DEBUG = params.get("debug") === "1";
  const EP_CN = ["", "一", "二", "三"];
  const STORAGE_KEY = "chongci.participant.session";
  const PROGRESS_KEY = "chongci.playback.progress";
  const CFG = window.APP_CONFIG || { releaseVersion: "20261110-qa4-fullscreen3" };
  const ANONYMOUS_EVENTS = new Set(["video_error"]);

  let story = null;
  let state = null;
  let score = 0;
  let path = [];
  let currentId = null;
  let playT0 = 0;
  let lastPlaySecs = null;
  let participant = null;
  let sessionId = null;
  let anonymousSessionId = null;
  let recapItems = [];
  let savedProgress = null;
  let lastProgressWrite = 0;
  let playbackWatchdog = null;
  let retryAction = retryVideo;
  let completionState = "idle";
  let completionSent = false;
  let completionEventId = null;
  let flushInFlight = false;
  let flushRequested = false;
  let flushTimer = null;
  let retryAttempt = 0;
  let fullscreenUiTimer = null;
  let fullscreenWakeClick = false;

  async function init() {
    EventStore.sanitize(window.localStorage);
    $("startBtn").disabled = true;
    $("loginForm").addEventListener("submit", login);
    $("startBtn").addEventListener("click", startStory);
    $("restartBtn").addEventListener("click", restart);
    $("endRestartBtn").addEventListener("click", restart);
    $("changeUserBtn").addEventListener("click", changeUser);
    $("startChangeUserBtn").addEventListener("click", changeUser);
    $("exportEventsBtn").addEventListener("click", exportLocalEvents);
    $("clearEventsBtn").addEventListener("click", clearLocalEvents);
    $("retryUploadBtn").addEventListener("click", () => queueFlush(true));
    $("playPauseBtn").addEventListener("click", togglePlay);
    $("bigPlayBtn").addEventListener("click", () => $("video").play().catch(() => {}));
    $("fullscreenBtn").addEventListener("click", fullscreen);
    $("retryBtn").addEventListener("click", () => retryAction());
    if (/iPhone|iPad|iPod/.test(navigator.userAgent)) hide($("fullscreenBtn"));
    $("muteBtn").addEventListener("click", () => {
      const v = $("video");
      v.muted = !v.muted;
      $("muteBtn").textContent = v.muted ? "已静音" : "声音开";
    });
    $("skipBtn").addEventListener("click", finishNode);
    $("missingSkip").addEventListener("click", finishNode);
    document.addEventListener("keydown", onKey);
    document.addEventListener("fullscreenchange", handleFullscreenChange);
    window.addEventListener("resize", handleFullscreenChange);
    document.addEventListener("pointermove", showFullscreenUi);
    document.addEventListener("pointerdown", () => {
      fullscreenWakeClick = $("app").classList.contains("ui-idle");
      showFullscreenUi();
    });
    document.addEventListener("touchstart", showFullscreenUi, { passive: true });
    document.addEventListener("keydown", showFullscreenUi);
    document.addEventListener("focusin", showFullscreenUi);
    handleFullscreenChange();
    window.addEventListener("online", () => queueFlush(true));
    window.addEventListener("pagehide", () => {
      saveProgress();
      queueFlush(true);
    });

    const v = $("video");
    v.addEventListener("click", () => {
      if (fullscreenWakeClick) {
        fullscreenWakeClick = false;
        return;
      }
      togglePlay();
    });
    v.ontimeupdate = () => {
      if (!v.paused && v.readyState >= 3) {
        clearPlaybackWatchdog();
        hide($("loadingIndicator"));
      }
      if (Date.now() - lastProgressWrite > 5000) saveProgress();
      updateRecap();
      updateDebug();
    };
    v.onplay = () => {
      hide($("bigPlayBtn"));
      updatePlayButton();
    };
    v.onpause = () => {
      updatePlayButton();
      saveProgress();
    };
    v.onwaiting = handleStall;
    v.onplaying = () => {
      hide($("loadingIndicator"));
      hide($("bigPlayBtn"));
      clearPlaybackWatchdog();
    };
    v.oncanplay = () => {
      hide($("loadingIndicator"));
      clearPlaybackWatchdog();
    };

    const response = await fetch("../scripts/shots/story.json", { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    story = await response.json();
    $("startBtn").disabled = false;
    $("appTitle").textContent = story.title;
    reset();
    restoreSession();
    queueFlush();
  }

  function newSessionId() {
    if (window.crypto && window.crypto.randomUUID) return window.crypto.randomUUID();
    return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
  }

  function ownerOf(person) {
    return `${person.department}|${person.name}`;
  }

  function saveProgress(at) {
    if (!participant || !currentId || !$("endOverlay").classList.contains("hidden")) return;
    const v = $("video");
    const currentTime = Number.isFinite(at) ? at : (Number.isFinite(v.currentTime) ? v.currentTime : 0);
    savedProgress = {
      owner: ownerOf(participant),
      state,
      score,
      path,
      currentId,
      currentTime: Math.max(0, currentTime),
      anonymousSessionId,
      completionSent
    };
    try {
      localStorage.setItem(PROGRESS_KEY, JSON.stringify(savedProgress));
      sessionStorage.removeItem(PROGRESS_KEY);
      lastProgressWrite = Date.now();
    } catch (_) {
      showStorageStatus("播放进度暂时无法保存：浏览器可能已禁用本机存储。");
    }
  }

  function restoreSession() {
    try {
      const saved = JSON.parse(sessionStorage.getItem(STORAGE_KEY));
      participant = Participant.normalize(saved.participant);
      sessionId = saved.sessionId || newSessionId();
      const rawProgress = localStorage.getItem(PROGRESS_KEY) || sessionStorage.getItem(PROGRESS_KEY);
      const progress = JSON.parse(rawProgress || "null");
      if (progress && (!progress.owner || progress.owner === ownerOf(participant)) && story.nodes[progress.currentId]) {
        progress.owner = ownerOf(participant);
        savedProgress = progress;
        anonymousSessionId = progress.anonymousSessionId || null;
        completionSent = Boolean(progress.completionSent);
        localStorage.setItem(PROGRESS_KEY, JSON.stringify(progress));
      } else if (progress) {
        localStorage.removeItem(PROGRESS_KEY);
      }
      sessionStorage.removeItem(PROGRESS_KEY);
      $("startBtn").textContent = savedProgress ? "继续观看（从本段开头）" : "开始观看";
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
      const kept = JSON.parse(localStorage.getItem(PROGRESS_KEY) || "null");
      sessionStorage.removeItem(PROGRESS_KEY);
      if (kept && kept.owner === ownerOf(participant) && story && story.nodes[kept.currentId]) {
        savedProgress = kept;
      } else {
        localStorage.removeItem(PROGRESS_KEY);
        savedProgress = null;
      }
      sessionId = newSessionId();
      anonymousSessionId = savedProgress && savedProgress.anonymousSessionId || newSessionId();
      completionSent = Boolean(savedProgress && savedProgress.completionSent);
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ participant, sessionId, started: false }));
      $("loginError").textContent = "";
      $("startBtn").textContent = savedProgress ? "继续观看（从本段开头）" : "开始观看";
      track("participant_registered");
      showStart();
    } catch (e) {
      $("loginError").textContent = e.message;
    }
  }

  function showLogin() {
    clearPlaybackWatchdog();
    $("video").pause();
    $("restartBtn").disabled = true;
    hide($("startOverlay"));
    hide($("choiceOverlay"));
    hide($("endOverlay"));
    hide($("missingOverlay"));
    hide($("recapOverlay"));
    hide($("loadingIndicator"));
    hide($("bigPlayBtn"));
    hide($("skipBtn"));
    show($("loginOverlay"));
  }

  function showStart() {
    clearPlaybackWatchdog();
    $("restartBtn").disabled = true;
    hide($("loginOverlay"));
    hide($("endOverlay"));
    hide($("choiceOverlay"));
    hide($("missingOverlay"));
    hide($("loadingIndicator"));
    hide($("bigPlayBtn"));
    $("participantGreeting").textContent = `${participant.department} · ${participant.name}`;
    show($("startOverlay"));
    $("startBtn").focus();
    updateDebug();
  }

  function changeUser() {
    if ((currentId || savedProgress) && !window.confirm("当前播放进度将丢失，确定切换人员吗？")) return;
    resetParticipant();
  }

  function resetParticipant() {
    localStorage.removeItem(PROGRESS_KEY);
    sessionStorage.removeItem(STORAGE_KEY);
    sessionStorage.removeItem(PROGRESS_KEY);
    savedProgress = null;
    participant = null;
    sessionId = null;
    anonymousSessionId = null;
    completionState = "idle";
    completionSent = false;
    completionEventId = null;
    if (story) reset();
    $("loginForm").reset();
    $("loginError").textContent = "";
    showLogin();
    $("departmentInput").focus();
  }

  function startStory() {
    if (!story) return;
    hide($("startOverlay"));
    $("restartBtn").disabled = false;
    const savedSession = JSON.parse(sessionStorage.getItem(STORAGE_KEY) || "{}");
    if (savedProgress) {
      const resume = savedProgress;
      savedProgress = null;
      state = Object.assign({}, resume.state);
      score = resume.score;
      path = resume.path || [];
      anonymousSessionId = resume.anonymousSessionId || anonymousSessionId || newSessionId();
      completionSent = Boolean(resume.completionSent);
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ participant, sessionId, started: true }));
      go(resume.currentId, 0, Number(resume.currentTime) || 0);
      return;
    }
    reset();
    if (savedSession.started) {
      sessionId = newSessionId();
      anonymousSessionId = newSessionId();
    }
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ participant, sessionId, started: true }));
    track("session_started");
    go((DEBUG && params.get("node")) || story.start);
  }

  function track(event, data) {
    if (!participant) return null;
    const anonymous = ANONYMOUS_EVENTS.has(event);
    if (anonymous && !anonymousSessionId) anonymousSessionId = newSessionId();
    const now = new Date().toISOString();
    const payload = {
      schema_version: 1,
      release_version: CFG.releaseVersion,
      event,
      event_id: newSessionId(),
      occurred_at: anonymous ? now.slice(0, 10) : now,
      session_id: anonymous ? anonymousSessionId : sessionId,
      story_title: story ? story.title : "冲刺的代价·网格经理版（互动版）",
      data: event === "session_completed" ? { completed: true } : data || {}
    };
    if (!anonymous) payload.participant = participant;
    const stored = saveLocalEvent(payload);
    if (event === "session_completed") {
      completionState = stored ? "pending" : "saving";
      completionEventId = payload.event_id;
    }
    updateCompletionStatus();
    updateExportAction();
    if (TrainingCloud.enabled) {
      if (stored) queueFlush();
      else cloudAppendDirect(payload);
    } else {
      const counts = EventStore.counts(window.localStorage);
      showStorageStatus(`云端连接未建立，${counts.identity + counts.anonymous} 条事件已暂存本机。`);
    }
    return payload.event_id;
  }

  async function cloudAppendDirect(payload) {
    try {
      await TrainingCloud.append(payload);
      if (payload.event === "session_completed") completionState = "uploaded";
      updateCompletionStatus();
    } catch (error) {
      if (payload.event === "session_completed") completionState = "pending";
      const code = error && error.code ? String(error.code).replace(/^DATABASE_/, "") : "";
      const reason = code === "42501" ? "云端权限校验未通过"
        : code === "42P01" ? "云端数据表未配置" : "云端暂时不可用";
      showStorageStatus(`${reason}，完成记录仍保留在本机，请联网后重试。`);
      updateCompletionStatus();
    }
  }

  function queueFlush(immediate) {
    flushRequested = true;
    if (!TrainingCloud.enabled) {
      updateCompletionStatus();
      return;
    }
    if (flushInFlight) return;
    if (flushTimer) {
      if (!immediate) return;
      clearTimeout(flushTimer);
      flushTimer = null;
    }
    const delay = immediate || retryAttempt === 0 ? 0 : Math.min(60000, 1000 * 2 ** (retryAttempt - 1));
    flushTimer = setTimeout(runFlush, delay);
  }

  async function runFlush() {
    if (flushInFlight) return;
    flushTimer = null;
    flushInFlight = true;
    flushRequested = false;
    const result = await flushLocalEvents();
    flushInFlight = false;
    if (result && !result.ok) retryAttempt++;
    else retryAttempt = 0;
    if (flushRequested) queueFlush(true);
    else if (result && !result.ok) queueFlush();
  }

  async function flushLocalEvents() {
    try {
      const pending = EventStore.counts(window.localStorage);
      const total = pending.identity + pending.anonymous;
      if (!total) {
        updateCompletionStatus();
        updateExportAction();
        return { ok: true, remaining: 0 };
      }
      const result = await EventStore.flush(window.localStorage, payload => TrainingCloud.append(payload));
      if (result.ok) hide($("storageStatus"));
      else showStorageStatus(`部分事件尚未发送，已保留本机；网络恢复后将自动重试。`);
      updateCompletionStatus();
      updateExportAction();
      return result;
    } catch (_) {
      showStorageStatus("本机学习事件读取或发送失败，请检查本机存储和网络后重试。");
      updateCompletionStatus();
      updateExportAction();
      return { ok: false, remaining: null };
    }
  }

  function saveLocalEvent(payload) {
    try {
      const result = EventStore.append(window.localStorage, payload);
      if (!result.ok) throw new Error(result.error);
      return true;
    } catch (_) {
      showStorageStatus("本机学习记录保存失败：浏览器可能已禁用存储、存储空间不足或记录格式异常。");
      return false;
    }
  }

  function isCurrentParticipantEvent(event) {
    return participant && event.participant
      && event.participant.department === participant.department
      && event.participant.name === participant.name;
  }

  function currentCompletionEvents() {
    return EventStore.read(window.localStorage, "identity")
      .filter(event => event.event === "session_completed" && isCurrentParticipantEvent(event));
  }

  function updateExportAction() {
    try {
      if (currentCompletionEvents().length) show($("exportEventsBtn"));
      else hide($("exportEventsBtn"));
    } catch (_) {
      hide($("exportEventsBtn"));
    }
  }

  function exportLocalEvents() {
    try {
      const events = currentCompletionEvents();
      const data = {
        schema_version: 1,
        storage: "browser-local",
        identity_events: events
      };
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `冲刺的代价-完成登记-${new Date().toISOString().slice(0, 10)}.json`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      showStorageStatus(`已导出当前人员待发送的 ${events.length} 条完成登记。`);
    } catch (_) {
      showStorageStatus("导出失败：无法读取本机学习记录。");
    }
  }

  function clearLocalEvents() {
    if (!participant) return;
    try {
      const identity = EventStore.read(window.localStorage, "identity");
      const mine = identity.filter(isCurrentParticipantEvent);
      if (!window.confirm(`当前人员有 ${mine.length} 条本机事件，未发送的记录清除后无法补传。确定清除其人员信息、学习事件和播放进度吗？`)) return;
      const rest = identity.filter(event => !isCurrentParticipantEvent(event));
      localStorage.setItem(EventStore.KEYS.identity, JSON.stringify(rest));
      resetParticipant();
      showStorageStatus("当前人员的本机学习事件、人员信息和播放进度已清除，其他人员记录未改动。");
    } catch (_) {
      showStorageStatus("清除失败：无法访问本机存储。");
    }
  }

  function hasPendingCompletion() {
    return EventStore.read(window.localStorage, "identity")
      .some(event => event.event === "session_completed" && event.session_id === sessionId);
  }

  function updateCompletionStatus() {
    if (completionState === "idle") return;
    const box = $("completionStatus");
    const text = $("completionText");
    box.classList.remove("good", "bad");
    if (completionState === "saving") {
      text.textContent = "完成登记正在发送…";
      hide($("retryUploadBtn"));
      return;
    }
    try {
      if (hasPendingCompletion()) {
        text.textContent = "完成登记尚未发送成功，已保存本机。请保持页面打开并重试。";
        box.classList.add("bad");
        show($("retryUploadBtn"));
        return;
      }
      if (completionState === "pending" || completionState === "uploaded") {
        text.textContent = `完成登记已发送。编号：${completionEventId || "待核对"}`;
        box.classList.add("good");
        hide($("retryUploadBtn"));
      }
    } catch (_) {
      text.textContent = "本机记录格式异常，无法确认完成登记状态。";
      box.classList.add("bad");
      show($("retryUploadBtn"));
    }
  }

  function sendCompletion() {
    if (completionSent) return;
    completionSent = true;
    track("session_completed", { completed: true });
    saveProgress();
  }

  function showStorageStatus(message) {
    $("storageStatus").textContent = message;
    show($("storageStatus"));
  }

  function reset() {
    clearPlaybackWatchdog();
    state = Object.assign({}, story.state);
    score = story.score.start;
    path = [];
    currentId = null;
    lastPlaySecs = null;
    completionState = "idle";
    completionSent = false;
    completionEventId = null;
    updateDebug();
  }

  function restart() {
    if (!story) return showLogin();
    if (currentId && !window.confirm("当前播放进度将丢失，确定重新开始吗？")) return;
    ["startOverlay", "choiceOverlay", "missingOverlay", "recapOverlay", "endOverlay", "loadingIndicator", "bigPlayBtn"]
      .forEach(id => hide($(id)));
    localStorage.removeItem(PROGRESS_KEY);
    sessionStorage.removeItem(PROGRESS_KEY);
    savedProgress = null;
    reset();
    sessionId = newSessionId();
    anonymousSessionId = newSessionId();
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ participant, sessionId, started: true }));
    track("session_started");
    go(story.start);
  }

  function go(id, depth, resumeTime) {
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
    if (node.type === "router") return go(Engine.evalNext(node.next, state), depth + 1, resumeTime);
    if (node.type === "choice") return showChoice(id, node);
    playVideo(id, node, resumeTime);
    updateDebug();
  }

  function finishNode() {
    const node = story.nodes[currentId];
    clearPlaybackWatchdog();
    hide($("missingOverlay"));
    hide($("recapOverlay"));
    hide($("loadingIndicator"));
    hide($("bigPlayBtn"));
    if (!node || node.type) return;
    go(Engine.evalNext(node.next, state));
  }

  function handleStall() {
    if (!currentId || $("missingOverlay").classList.contains("hidden") === false) return;
    show($("loadingIndicator"));
    armPlaybackWatchdog();
  }

  function armPlaybackWatchdog() {
    clearPlaybackWatchdog();
    const id = currentId;
    playbackWatchdog = setTimeout(() => {
      const node = story.nodes[id];
      const v = $("video");
      if (currentId === id && node && !node.type && !v.paused && v.readyState < 3) {
        showMissing(id, node, "timeout");
      }
    }, 20000);
  }

  function clearPlaybackWatchdog() {
    if (playbackWatchdog) clearTimeout(playbackWatchdog);
    playbackWatchdog = null;
  }

  function playVideo(id, node, resumeTime) {
    $("nodeTitle").textContent = DEBUG ? (node.title || id) : "";
    hide($("choiceOverlay"));
    hide($("missingOverlay"));
    hide($("recapOverlay"));
    hide($("bigPlayBtn"));
    retryAction = retryVideo;
    $("retryBtn").textContent = "重试";
    saveProgress(Number(resumeTime) || 0);
    if (id === "e3_end") sendCompletion();
    if (DEBUG) show($("skipBtn"));
    else hide($("skipBtn"));
    const v = $("video");
    v.onerror = () => showMissing(id, node);
    v.onended = () => {
      clearPlaybackWatchdog();
      lastPlaySecs = (performance.now() - playT0) / 1000;
      finishNode();
    };
    v.src = `${Engine.videoFor(id, node, state)}?v=${CFG.releaseVersion}`;
    const target = Number(resumeTime) || 0;
    if (target > 0) {
      v.addEventListener("loadedmetadata", () => {
        const upperBound = Number.isFinite(v.duration) ? Math.max(0, v.duration - 0.1) : target;
        v.currentTime = Math.min(target, upperBound);
      }, { once: true });
    }
    if (id === "e3_00") startRecap();
    playT0 = performance.now();
    armPlaybackWatchdog();
    v.play().catch(() => {
      clearPlaybackWatchdog();
      hide($("loadingIndicator"));
      show($("bigPlayBtn"));
      $("nodeTitle").textContent = DEBUG ? (node.title || id) : "";
      updatePlayButton();
    });
  }

  function togglePlay() {
    const v = $("video");
    if (!v.currentSrc || !$("choiceOverlay").classList.contains("hidden")
      || !$("loginOverlay").classList.contains("hidden")
      || !$("startOverlay").classList.contains("hidden")
      || !$("endOverlay").classList.contains("hidden")) return;
    if (v.paused) v.play().catch(() => show($("bigPlayBtn")));
    else v.pause();
  }

  function updatePlayButton() {
    $("playPauseBtn").textContent = $("video").paused ? "播放" : "暂停";
  }

  function isFullscreenView() {
    const app = $("app");
    const displayModeFullscreen = window.matchMedia
      && window.matchMedia("(display-mode: fullscreen)").matches;
    const browserFullscreen = window.innerWidth >= screen.width - 20
      && window.innerHeight >= screen.height - 20;
    return document.fullscreenElement === app || displayModeFullscreen || browserFullscreen;
  }

  function showFullscreenUi() {
    const app = $("app");
    app.classList.remove("ui-idle");
    if (fullscreenUiTimer) clearTimeout(fullscreenUiTimer);
    fullscreenUiTimer = null;
    if (!isFullscreenView()) return;
    fullscreenUiTimer = setTimeout(() => {
      app.classList.add("ui-idle");
    }, 2000);
  }

  function handleFullscreenChange() {
    const app = $("app");
    if (isFullscreenView()) {
      const wasActive = app.classList.contains("fullscreen-active");
      app.classList.add("fullscreen-active");
      if (!wasActive) $("stage").focus({ preventScroll: true });
      showFullscreenUi();
      return;
    }
    if (fullscreenUiTimer) clearTimeout(fullscreenUiTimer);
    fullscreenUiTimer = null;
    fullscreenWakeClick = false;
    app.classList.remove("ui-idle", "fullscreen-active");
  }

  function fullscreen() {
    const app = $("app");
    const v = $("video");
    if (document.fullscreenElement) {
      document.exitFullscreen();
    } else if (app.requestFullscreen) {
      app.requestFullscreen().catch(() => {});
    } else if (v.webkitEnterFullscreen) {
      v.webkitEnterFullscreen();
    }
  }

  function startRecap() {
    const ids = { "①": "c1", "②": "c2", "③": "c3", "④": "c4", "⑤": "c5", "⑥": "c6" };
    const recapPath = path.length > 4 ? [path[0], ...path.slice(-3)] : path;
    recapItems = recapPath.filter(p => ids[p.no]).map(p => ({ image: ids[p.no], label: p.label }));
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
      $("recapImage").src = `../output/_refs/recap_${item.image}.jpg?v=${CFG.releaseVersion}`;
      $("recapLabel").textContent = `你选了——${item.label}`;
    }
    show($("recapImage"));
    show($("recapLabel"));
  }

  function showMissing(id, node, reason) {
    const isNew = $("missingOverlay").classList.contains("hidden");
    clearPlaybackWatchdog();
    hide($("skipBtn"));
    hide($("loadingIndicator"));
    hide($("bigPlayBtn"));
    $("missingText").textContent = DEBUG
      ? `「${node.title || id}」视频加载失败，可重试或跳过本段进行调试`
      : "视频加载失败，请检查网络后点击重试";
    if (DEBUG) show($("missingSkip"));
    else hide($("missingSkip"));
    retryAction = retryVideo;
    $("retryBtn").textContent = "重试";
    show($("retryBtn"));
    show($("missingOverlay"));
    if (isNew) {
      const v = $("video");
      track("video_error", {
        node_id: id,
        error_code: reason || (v.error && v.error.code) || "unknown"
      });
    }
  }

  function retryVideo() {
    if (!story || !story.nodes[currentId]) return;
    const v = $("video");
    playVideo(currentId, story.nodes[currentId], v.currentTime || 0);
  }

  function showChoice(id, node) {
    clearPlaybackWatchdog();
    $("video").pause();
    hide($("skipBtn"));
    hide($("loadingIndicator"));
    hide($("bigPlayBtn"));
    hide($("missingOverlay"));
    $("choiceTitle").textContent = `第${EP_CN[node.ep] || node.ep}集 · 选择${node.no}`;
    $("choicePrompt").textContent = node.prompt;
    const box = $("choiceOptions");
    box.innerHTML = "";
    node.options.forEach((opt, i) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "optionBtn";
      const key = document.createElement("span");
      key.className = "key";
      key.textContent = String(i + 1);
      btn.appendChild(key);
      btn.appendChild(document.createTextNode(opt.label));
      btn.addEventListener("click", () => pick(node, opt));
      box.appendChild(btn);
    });
    show($("choiceOverlay"));
    saveProgress(0);
    const first = box.querySelector("button");
    if (first) first.focus();
    updateDebug();
  }

  function pick(node, opt) {
    if ($("choiceOverlay").classList.contains("hidden")) return;
    const res = Engine.applyOption(score, state, opt, story.score);
    const delta = res.score - score;
    score = res.score;
    state = res.state;
    path.push({ no: node.no, prompt: node.prompt, label: opt.label, delta, crossed: (opt.score || 0) < 0 });
    hide($("choiceOverlay"));
    updateDebug();
    go(res.next);
  }

  function onKey(e) {
    if (e.ctrlKey || e.metaKey || e.altKey || e.repeat) return;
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

  function showEnding() {
    sendCompletion();
    clearPlaybackWatchdog();
    localStorage.removeItem(PROGRESS_KEY);
    sessionStorage.removeItem(PROGRESS_KEY);
    savedProgress = null;
    currentId = null;
    $("video").pause();
    hide($("skipBtn"));
    hide($("loadingIndicator"));
    hide($("bigPlayBtn"));
    const ec = state.ending;
    $("endTitle").textContent = ec ? `结局${ec} ${story.endings[ec] || ""}` : "剧终";
    $("endParticipant").textContent = participant ? `${participant.department} · ${participant.name}` : "";
    const crossed = path.filter(p => p.crossed);
    $("endScore").textContent = crossed.length ? `本局越线 ${crossed.length} 处` : "本局没有越线记录";
    $("endScore").className = crossed.length ? "bad" : "good";
    const ul = $("endPath");
    ul.innerHTML = "";
    for (const p of crossed) {
      const li = document.createElement("li");
      li.textContent = `选择${p.no}　${p.prompt} → ${p.label}`;
      ul.appendChild(li);
    }
    const info = story.ending_info && story.ending_info[ec];
    const result = info && info.result_by_line && info.result_by_line[state.line]
      || info && info.result || "";
    const law = info && info.law_by_line && info.law_by_line[state.line] || info && info.law || "";
    $("endLaw").textContent = info ? `处理结果：${result}\n相关依据：\n${law}` : "";
    const all = $("allEndingsList");
    all.innerHTML = "";
    for (const [ending, title] of Object.entries(story.endings)) {
      const item = story.ending_info[ending];
      const li = document.createElement("li");
      li.textContent = `结局${ending} ${title}：${item.summary || item.result}`;
      all.appendChild(li);
    }
    updateExportAction();
    show($("endOverlay"));
    $("endTitle").focus();
  }

  function showFatal(msg) {
    clearPlaybackWatchdog();
    hide($("loadingIndicator"));
    hide($("bigPlayBtn"));
    hide($("loginOverlay"));
    $("missingText").textContent = msg;
    hide($("missingSkip"));
    hide($("retryBtn"));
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

  init().catch(error => {
    if (error && error.code === "STORAGE_CORRUPTED") {
      retryAction = () => {
        if (!window.confirm("本机学习记录格式异常。确定删除损坏的本机记录并重新打开吗？")) return;
        EventStore.clear(window.localStorage);
        localStorage.removeItem(PROGRESS_KEY);
        sessionStorage.removeItem(STORAGE_KEY);
        location.reload();
      };
      showFatal("本机学习记录格式异常，无法继续。可清除损坏记录后重新登记。");
      $("retryBtn").addEventListener("click", () => retryAction());
      $("retryBtn").textContent = "清除损坏记录";
    } else {
      retryAction = () => location.reload();
      showFatal("剧情加载失败，请检查网络后刷新页面；仍无法打开请联系管理员。");
      $("retryBtn").textContent = "刷新页面";
    }
    show($("retryBtn"));
  });
})();
