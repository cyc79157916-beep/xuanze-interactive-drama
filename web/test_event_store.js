"use strict";
const assert = require("assert");
const EventStore = require("./event-store.js");

function memoryStorage() {
  const values = new Map();
  return {
    getItem: key => values.has(key) ? values.get(key) : null,
    setItem: (key, value) => values.set(key, String(value)),
    removeItem: key => values.delete(key)
  };
}

const storage = memoryStorage();
const named = { event: "participant_registered", participant: { department: "测试部", name: "测试人员" } };
const videoError = { event: "video_error", data: { node_id: "e1" } };
assert.strictEqual(EventStore.append(storage, named).bucket, "identity");
assert.strictEqual(EventStore.append(storage, { event: "choice_made" }).ok, false);
assert.strictEqual(EventStore.append(storage, { event: "ending_reached" }).ok, false);
assert.strictEqual(EventStore.append(storage, { event: "session_started" }).bucket, "identity");
assert.strictEqual(EventStore.append(storage, { event: "session_completed" }).bucket, "identity");
assert.strictEqual(EventStore.append(storage, videoError).bucket, "anonymous");
const exported = EventStore.exportAll(storage);
assert.strictEqual(exported.identity_events.length, 3);
assert.strictEqual(exported.anonymous_events.length, 1);
assert.strictEqual(exported.anonymous_events.some(event => event.participant), false);
assert.deepStrictEqual(EventStore.counts(storage), { identity: 3, anonymous: 1 });
EventStore.clear(storage);
assert.deepStrictEqual(EventStore.counts(storage), { identity: 0, anonymous: 0 });

const broken = memoryStorage();
broken.setItem(EventStore.KEYS.identity, "not-json");
assert.throws(() => EventStore.read(broken, "identity"), error => error.code === "STORAGE_CORRUPTED");
const denied = { getItem: () => null, setItem: () => { throw new Error("denied"); }, removeItem: () => {} };
assert.strictEqual(EventStore.append(denied, named).ok, false);

const legacy = memoryStorage();
legacy.setItem(EventStore.KEYS.identity, JSON.stringify([
  { event: "session_completed", data: { completed: true, nodes: ["e2_03Qc"], watched_seconds: 500 } },
  { event: "choice_made", data: { label: "卖信息" } }
]));
legacy.setItem(EventStore.KEYS.anonymous, JSON.stringify([
  { event: "ending_reached", data: { ending: "③" } },
  videoError
]));
EventStore.sanitize(legacy);
assert.deepStrictEqual(EventStore.read(legacy, "identity")[0].data, { completed: true });
assert.strictEqual(EventStore.read(legacy, "identity").length, 1);
const sanitizedAnonymous = EventStore.read(legacy, "anonymous");
assert.strictEqual(sanitizedAnonymous.length, 1);
assert.strictEqual(sanitizedAnonymous[0].event, "video_error");
assert.deepStrictEqual(sanitizedAnonymous[0].data, videoError.data);
const legacyIds = [
  EventStore.read(legacy, "identity")[0].event_id,
  EventStore.read(legacy, "anonymous")[0].event_id
];
assert.ok(legacyIds[0]);
assert.ok(legacyIds[1]);
assert.ok(legacyIds.every(id => id.length <= 100));
EventStore.sanitize(legacy);
assert.deepStrictEqual([
  EventStore.read(legacy, "identity")[0].event_id,
  EventStore.read(legacy, "anonymous")[0].event_id
], legacyIds);
EventStore.sanitize(legacy, "device-1");
assert.strictEqual(EventStore.read(legacy, "identity")[0].device_id, "device-1");
EventStore.sanitize(legacy, "device-2");
assert.strictEqual(EventStore.read(legacy, "identity")[0].device_id, "device-1");

(async () => {
  const flushing = memoryStorage();
  EventStore.append(flushing, named);
  EventStore.append(flushing, videoError);
  const done = await EventStore.flush(flushing, async () => ({ ok: true }));
  assert.strictEqual(done.ok, true);
  assert.strictEqual(done.flushed, 2);
  assert.deepStrictEqual(EventStore.counts(flushing), { identity: 0, anonymous: 0 });
  EventStore.append(flushing, named);
  const stopped = await EventStore.flush(flushing, async () => { throw new Error("offline"); });
  assert.strictEqual(stopped.ok, false);
  assert.strictEqual(stopped.remaining, 1);
  assert.deepStrictEqual(EventStore.counts(flushing), { identity: 1, anonymous: 0 });

  const partial = memoryStorage();
  const first = { ...named, event_id: "first" };
  const second = { ...named, event_id: "second" };
  EventStore.append(partial, first);
  EventStore.append(partial, second);
  EventStore.append(partial, first);
  assert.strictEqual(EventStore.counts(partial).identity, 2);
  let uploads = 0;
  const partialResult = await EventStore.flush(partial, async () => {
    if (++uploads === 2) throw new Error("rejected");
  });
  assert.strictEqual(partialResult.ok, false);
  assert.strictEqual(partialResult.flushed, 1);
  assert.deepStrictEqual(EventStore.read(partial, "identity"), [second]);

  const concurrent = memoryStorage();
  EventStore.append(concurrent, first);
  await EventStore.flush(concurrent, async () => {
    EventStore.append(concurrent, second);
  });
  assert.deepStrictEqual(EventStore.read(concurrent, "identity"), [second]);
  console.log("本机学习记录测试：38 项通过，0 失败");
})().catch(error => { console.error(error.message); process.exit(1); });
