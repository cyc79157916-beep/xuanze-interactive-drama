/* 本机学习记录：实名事件与匿名事件分键保存，浏览器和 Node 均可加载 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.EventStore = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const KEYS = {
    identity: "chongci.events.identity.v1",
    anonymous: "chongci.events.anonymous.v1"
  };
  const MAX_PER_BUCKET = 2000;
  const ANONYMOUS_EVENTS = new Set(["video_error"]);
  const FORBIDDEN_EVENTS = new Set(["choice_made", "ending_reached"]);

  function bucketFor(event) {
    return ANONYMOUS_EVENTS.has(event) ? "anonymous" : "identity";
  }

  function corrupted() {
    const error = new Error("本机学习记录格式异常");
    error.code = "STORAGE_CORRUPTED";
    return error;
  }

  function read(storage, bucket) {
    try {
      const value = JSON.parse(storage.getItem(KEYS[bucket]) || "[]");
      if (!Array.isArray(value)) throw corrupted();
      return value;
    } catch (error) {
      if (error && error.code === "STORAGE_CORRUPTED") throw error;
      throw corrupted();
    }
  }

  function append(storage, payload) {
    const bucket = bucketFor(payload.event);
    try {
      if (FORBIDDEN_EVENTS.has(payload.event)) throw new Error("该事件类型不允许保存或上传");
      const events = read(storage, bucket);
      if (payload.event_id && events.some(event => event.event_id === payload.event_id)) {
        return { ok: true, bucket, count: events.length, duplicate: true };
      }
      events.push(payload);
      storage.setItem(KEYS[bucket], JSON.stringify(events.slice(-MAX_PER_BUCKET)));
      return { ok: true, bucket, count: Math.min(events.length, MAX_PER_BUCKET), duplicate: false };
    } catch (error) {
      return { ok: false, bucket, error: error && error.message ? error.message : "本机存储不可用" };
    }
  }

  function withEventId(event) {
    if (event.event_id) return event;
    const eventId = ["legacy", event.session_id || "unknown", event.occurred_at || "unknown", event.event]
      .join("-").slice(0, 100);
    return Object.assign({}, event, { event_id: eventId });
  }

  function sanitize(storage, deviceId) {
    const identity = read(storage, "identity")
      .filter(event => !FORBIDDEN_EVENTS.has(event.event))
      .map(event => event.event === "session_completed"
        ? Object.assign({}, event, { data: { completed: true } })
        : event)
      .map(withEventId)
      .map(event => !event.device_id && deviceId ? Object.assign({}, event, { device_id: deviceId }) : event);
    const anonymous = read(storage, "anonymous")
      .filter(event => event.event === "video_error")
      .map(withEventId);
    storage.setItem(KEYS.identity, JSON.stringify(identity));
    storage.setItem(KEYS.anonymous, JSON.stringify(anonymous));
    return { identity: identity.length, anonymous: anonymous.length };
  }

  function remove(storage, payload) {
    const bucket = bucketFor(payload.event);
    const events = read(storage, bucket);
    const remaining = events.filter(event => {
      if (payload.event_id && event.event_id) return event.event_id !== payload.event_id;
      return JSON.stringify(event) !== JSON.stringify(payload);
    });
    storage.setItem(KEYS[bucket], JSON.stringify(remaining));
  }

  async function flush(storage, appendCloud) {
    let flushed = 0;
    let failed = 0;
    for (const bucket of ["identity", "anonymous"]) {
      const events = read(storage, bucket);
      for (const event of events) {
        try {
          await appendCloud(event);
          remove(storage, event);
          flushed++;
        } catch (_) {
          failed++;
        }
      }
    }
    const pending = counts(storage);
    return { ok: failed === 0, flushed, remaining: pending.identity + pending.anonymous };
  }

  function exportAll(storage) {
    return {
      schema_version: 1,
      storage: "browser-local",
      identity_events: read(storage, "identity"),
      anonymous_events: read(storage, "anonymous")
    };
  }

  function clear(storage) {
    storage.removeItem(KEYS.identity);
    storage.removeItem(KEYS.anonymous);
  }

  function counts(storage) {
    return {
      identity: read(storage, "identity").length,
      anonymous: read(storage, "anonymous").length
    };
  }

  return { KEYS, MAX_PER_BUCKET, bucketFor, read, append, sanitize, remove, flush, exportAll, clear, counts };
});
