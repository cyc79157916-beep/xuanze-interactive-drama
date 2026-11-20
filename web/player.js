/* 互动短剧播放器：人员登记、数据上报、节点播放、互动选择和条件跳转 */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const params = new URLSearchParams(location.search);
  const DEBUG = params.get("debug") === "1";
  const EP_CN = ["", "一", "二", "三"];
  const STORAGE_KEY = "chongci.participant.session";
  const PROGRESS_KEY = "chongci.playback.progress";
  const CFG = window.APP_CONFIG || { releaseVersion: "20261120-release23" };
  const ANONYMOUS_EVENTS = new Set(["video_error"]);
  const CHOICE_RECAP_TITLES = {
    "①": "刘阿姨的茶叶", "②": "客户资料", "③": "陌生来电", "④": "面对劝酒",
    "⑤": "酒后驾车", "⑥": "纪检询问", "⑦": "证据面前"
  };

  let story = null;
  let state = null;
  let score = 0;
  let path = [];
  let currentId = null;
  let playT0 = 0;
  let lastPlaySecs = null;
  let participant = null;
  let deviceId = null;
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
  let introSeen = false;

  async function init() {
    deviceId = DeviceBinding.ensureDeviceId(window.localStorage);
    EventStore.sanitize(window.localStorage, deviceId);
    $("startBtn").disabled = true;
    $("loginForm").addEventListener("submit", login);
    $("startBtn").addEventListener("click", startStory);
    $("restartBtn").addEventListener("click", () => restart(false));
    $("endRestartBtn").addEventListener("click", () => restart(false));
    $("startSkipBtn").addEventListener("click", () => restart(true));
    $("skipIntroBtn").addEventListener("click", () => restart(true));
    $("changeUserBtn").addEventListener("click", changeUser);
    $("exportEventsBtn").addEventListener("click", exportLocalEvents);
    $("clearEventsBtn").addEventListener("click", clearLocalEvents);
    $("retryUploadBtn").addEventListener("click", () => queueFlush(true));
    $("playPauseBtn").addEventListener("click", togglePlay);
    $("bigPlayBtn").addEventListener("click", () => $("video").play().catch(() => {}));
    $("pauseIndicator").addEventListener("click", togglePlay);
    $("fullscreenBtn").addEventListener("click", fullscreen);
    $("retryBtn").addEventListener("click", () => retryAction());
    if (/iPhone|iPad|iPod/.test(navigator.userAgent)) hide($("fullscreenBtn"));
    $("muteBtn").addEventListener("click", () => {
      const v = $("video");
      v.muted = !v.muted;
      $("muteBtn").textContent = v.muted ? "开启声音" : "静音";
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
    window.addEventListener("online", () => {
      if (participant) syncDeviceBinding().catch(error => showStorageStatus(error.message));
      queueFlush(true);
    });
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
      const node = story && currentId && story.nodes[currentId];
      if (node && !node.type && v.currentTime > 0 && Number.isFinite(v.duration)
        && v.currentTime >= Math.max(0, v.duration - 0.15)) {
        lastPlaySecs = (performance.now() - playT0) / 1000;
        finishNode();
        return;
      }
      if (Date.now() - lastProgressWrite > 5000) saveProgress();
      updateRecap();
      updateDebug();
    };
    v.onplay = () => {
      hide($("bigPlayBtn"));
      hide($("pauseIndicator"));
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
      hide($("pauseIndicator"));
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
    await syncDeviceBinding();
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
      showStorageStatus("观看进度暂时无法保存，请检查浏览器存储设置。");
    }
  }

  function restoreSession() {
    try {
      const saved = JSON.parse(sessionStorage.getItem(STORAGE_KEY));
      participant = Participant.normalize(saved.participant);
      sessionId = saved.sessionId || newSessionId();
      introSeen = Boolean(saved.introSeen);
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
      $("startBtn").textContent = savedProgress ? "继续观看" : "开始观看";
      showStart();
    } catch (_) {
      showLogin();
    }
  }

  async function login(event) {
    event.preventDefault();
    try {
      participant = Participant.normalize({
        department: $("departmentInput").value,
        name: $("nameInput").value
      });
      await syncDeviceBinding();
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
      $("startBtn").textContent = savedProgress ? "继续观看" : "开始观看";
      track("participant_registered");
      showStart();
    } catch (e) {
      $("loginError").textContent = e.message;
    }
  }

  async function syncDeviceBinding() {
    if (!participant) return;
    const result = await DeviceBinding.bind(
      window.localStorage,
      participant,
      payload => TrainingCloud.bindDevice(payload)
    );
    deviceId = result.binding.device_id;
    if (result.cloudPending) {
      showStorageStatus("设备绑定记录将在网络恢复后自动同步。");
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
    hide($("pauseIndicator"));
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
    hide($("pauseIndicator"));
    $("participantGreeting").textContent = `${participant.department} · ${participant.name}`;
    if (introSeen && !savedProgress) show($("startSkipBtn"));
    else hide($("startSkipBtn"));
    show($("startOverlay"));
    $("startBtn").focus();
    updateDebug();
  }

  function changeUser() {
    if ((currentId || savedProgress) && !window.confirm("当前观看进度将被清除，确定切换人员吗？")) return;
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
    introSeen = false;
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
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ participant, sessionId, started: true, introSeen }));
      go(resume.currentId, 0, Number(resume.currentTime) || 0);
      return;
    }
    reset();
    if (savedSession.started) {
      sessionId = newSessionId();
      anonymousSessionId = newSessionId();
    }
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ participant, sessionId, started: true, introSeen }));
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
      story_title: story ? story.title : "选择 · 警示教育互动短剧",
      data: event === "session_completed" ? { completed: true } : data || {}
    };
    if (!anonymous) {
      payload.participant = participant;
      payload.device_id = deviceId || DeviceBinding.ensureDeviceId(window.localStorage);
    }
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
      showStorageStatus(`暂时无法连接学习记录服务，${counts.identity + counts.anonymous} 条记录已暂存本机。`);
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
      const reason = code === "42501" ? "学习记录服务权限校验未通过"
        : code === "42P01" ? "学习记录服务尚未配置" : "学习记录服务暂时不可用";
      showStorageStatus(`${reason}，学习完成记录仍保存在本机，请联网后重试。`);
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
      else showStorageStatus(`部分学习记录尚未提交，已保存在本机；网络恢复后将自动重试。`);
      updateCompletionStatus();
      updateExportAction();
      return result;
    } catch (_) {
      showStorageStatus("学习记录读取或提交失败，请检查浏览器存储设置和网络连接后重试。");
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
      showStorageStatus("学习记录暂时无法保存在本机，请检查浏览器存储权限、可用空间或记录状态。");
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
      link.download = `选择-学习完成记录-${new Date().toISOString().slice(0, 10)}.json`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      showStorageStatus(`已导出当前人员待提交的 ${events.length} 条学习完成记录。`);
    } catch (_) {
      showStorageStatus("导出失败：无法读取本机学习记录。");
    }
  }

  function clearLocalEvents() {
    if (!participant) return;
    try {
      const identity = EventStore.read(window.localStorage, "identity");
      const mine = identity.filter(isCurrentParticipantEvent);
      if (!window.confirm(`此操作将清除当前人员在本机保存的 ${mine.length} 条学习记录、登记信息和观看进度。未提交的记录清除后无法补传，且无法恢复。确定继续吗？`)) return;
      const rest = identity.filter(event => !isCurrentParticipantEvent(event));
      localStorage.setItem(EventStore.KEYS.identity, JSON.stringify(rest));
      resetParticipant();
      showStorageStatus("当前人员在本机的学习记录、登记信息和观看进度已清除，其他人员记录未受影响。");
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
      text.textContent = "正在提交学习完成记录…";
      hide($("retryUploadBtn"));
      return;
    }
    try {
      if (hasPendingCompletion()) {
        text.textContent = "学习完成记录暂未提交，已保存在本机。请保持页面打开，联网后将自动重试，也可点击“重新提交”。";
        box.classList.add("bad");
        show($("retryUploadBtn"));
        return;
      }
      if (completionState === "pending" || completionState === "uploaded") {
        text.textContent = `学习完成记录已提交。登记编号：${completionEventId || "待核对"}`;
        box.classList.add("good");
        hide($("retryUploadBtn"));
      }
    } catch (_) {
      text.textContent = "本机学习记录异常，无法确认提交状态。";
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

  function restart(skipIntro) {
    if (!story) return showLogin();
    if (currentId && !window.confirm("当前观看进度将被清除，确定重新开始吗？")) return;
    ["startOverlay", "choiceOverlay", "missingOverlay", "recapOverlay", "endOverlay", "loadingIndicator", "bigPlayBtn", "pauseIndicator"]
      .forEach(id => hide($(id)));
    localStorage.removeItem(PROGRESS_KEY);
    sessionStorage.removeItem(PROGRESS_KEY);
    savedProgress = null;
    reset();
    sessionId = newSessionId();
    anonymousSessionId = newSessionId();
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ participant, sessionId, started: true, introSeen }));
    track("session_started");
    go(skipIntro && story.skip_intro ? story.skip_intro : story.start);
  }

  function go(id, depth, resumeTime) {
    if (!Participant.isRegistered(participant)) {
      showLogin();
      return;
    }
    depth = depth || 0;
    if (depth > 20) return showFatal(DEBUG
      ? "剧情图出现循环跳转，已中止"
      : "剧情内容暂时无法加载，请刷新页面；如仍无法打开，请联系管理员。");
    if (id == null) return showEnding();
    const node = story.nodes[id];
    if (!node) return showFatal(DEBUG
      ? `剧情图里找不到节点：${id}`
      : "剧情内容暂时无法加载，请刷新页面；如仍无法打开，请联系管理员。");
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
    hide($("pauseIndicator"));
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
    hide($("pauseIndicator"));
    retryAction = retryVideo;
    $("retryBtn").textContent = "重试";
    saveProgress(Number(resumeTime) || 0);
    if (id === "e3_end") sendCompletion();
    if (DEBUG) show($("skipBtn"));
    else hide($("skipBtn"));
    const v = $("video");
    v.style.display = "block";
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
    const v = $("video");
    $("playPauseBtn").textContent = v.paused ? "播放" : "暂停";
    const node = story && currentId && story.nodes[currentId];
    const overlayOpen = ["choiceOverlay", "loginOverlay", "startOverlay", "endOverlay", "missingOverlay"]
      .some(id => !$(id).classList.contains("hidden"));
    const pausedByUser = v.paused && v.currentSrc && !v.ended && node && !node.type && !overlayOpen
      && $("bigPlayBtn").classList.contains("hidden");
    if (pausedByUser) show($("pauseIndicator"));
    else hide($("pauseIndicator"));
  }

  function isFullscreenView() {
    const app = $("app");
    const displayModeFullscreen = window.matchMedia
      && window.matchMedia("(display-mode: fullscreen)").matches;
    const finePointer = window.matchMedia && window.matchMedia("(pointer: fine)").matches;
    const browserFullscreen = finePointer && window.innerWidth >= screen.width - 20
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
    const active = isFullscreenView();
    $("fullscreenBtn").textContent = document.fullscreenElement === app ? "退出全屏" : "全屏";
    if (active) {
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
    const recapPath = Engine.recapChoices(path);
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
      $("recapLabel").textContent = `你的选择：${item.label}`;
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
    hide($("pauseIndicator"));
    $("missingText").textContent = DEBUG
      ? `「${node.title || id}」视频加载失败，可重试或跳过本段进行调试`
      : "视频暂时无法加载，请检查网络后重试。";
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
    hide($("pauseIndicator"));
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
    path.push({ no: node.no, prompt: node.prompt, label: opt.label, delta, crossed: Engine.isCrossed(opt) });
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
    introSeen = true;
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ participant, sessionId, started: true, introSeen }));
    clearPlaybackWatchdog();
    localStorage.removeItem(PROGRESS_KEY);
    sessionStorage.removeItem(PROGRESS_KEY);
    savedProgress = null;
    currentId = null;
    $("video").pause();
    $("video").style.display = "none";
    hide($("skipBtn"));
    hide($("loadingIndicator"));
    hide($("bigPlayBtn"));
    hide($("pauseIndicator"));
    const ec = state.ending;
    $("endTitle").textContent = ec ? `结局${ec} ${story.endings[ec] || ""}` : "剧终";
    $("endParticipant").textContent = participant ? `体验人员：${participant.department} · ${participant.name}` : "";
    const crossed = path.filter(p => p.crossed);
    $("endScore").textContent = crossed.length
      ? `本次剧情包含 ${crossed.length} 项越线选择`
      : "本次剧情未出现越线选择";
    $("endScore").className = crossed.length ? "bad" : "good";
    const ul = $("endPath");
    ul.innerHTML = "";
    for (const p of crossed) {
      const li = document.createElement("li");
      li.textContent = `选择${p.no}｜${CHOICE_RECAP_TITLES[p.no] || "互动选择"}：${p.label}`;
      ul.appendChild(li);
    }
    if (!crossed.length) {
      const li = document.createElement("li");
      li.textContent = "本次剧情未出现越线选择。";
      li.className = "good";
      ul.appendChild(li);
    }
    const info = story.ending_info && story.ending_info[ec];
    const result = info && info.result_by_line && info.result_by_line[state.line]
      || info && info.result || "";
    const law = info && info.law_by_line && info.law_by_line[state.line] || info && info.law || "";
    $("endLaw").textContent = info ? `剧情人物处理结果：${result}\n相关纪法依据：\n${law}` : "";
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
    hide($("pauseIndicator"));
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

  function syncOverlayState() {
    const open = ["loginOverlay", "startOverlay", "choiceOverlay", "endOverlay", "missingOverlay"]
      .some(id => !$(id).classList.contains("hidden"));
    $("app").classList.toggle("overlay-open", open);
  }

  function show(el) {
    el.classList.remove("hidden");
    if (el.classList.contains("overlay")) syncOverlayState();
  }

  function hide(el) {
    el.classList.add("hidden");
    if (el.classList.contains("overlay")) syncOverlayState();
  }

  init().catch(error => {
    if (error && error.code === "DEVICE_PERSON_MISMATCH") {
      participant = null;
      sessionId = null;
      showLogin();
      $("loginError").textContent = error.message;
      return;
    }
    if (error && error.code === "STORAGE_CORRUPTED") {
      retryAction = () => {
        if (!window.confirm("本机学习记录异常。确定清除异常记录并重新打开吗？")) return;
        EventStore.clear(window.localStorage);
        localStorage.removeItem(PROGRESS_KEY);
        sessionStorage.removeItem(STORAGE_KEY);
        location.reload();
      };
      showFatal("本机学习记录异常，暂时无法继续。可清除异常记录后重新登记。");
      $("retryBtn").addEventListener("click", () => retryAction());
      $("retryBtn").textContent = "清除异常记录";
    } else {
      retryAction = () => location.reload();
      showFatal("剧情加载失败，请检查网络后刷新页面；如仍无法打开，请联系管理员。");
      $("retryBtn").textContent = "刷新页面";
    }
    show($("retryBtn"));
  });
})();
