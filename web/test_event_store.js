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
const anonymous = { event: "choice_made", data: { choice_no: "①" } };
assert.strictEqual(EventStore.append(storage, named).bucket, "identity");
assert.strictEqual(EventStore.append(storage, anonymous).bucket, "anonymous");
assert.strictEqual(EventStore.append(storage, { event: "ending_reached" }).bucket, "anonymous");
assert.strictEqual(EventStore.append(storage, { event: "session_started" }).bucket, "identity");
assert.strictEqual(EventStore.append(storage, { event: "session_completed" }).bucket, "identity");
assert.strictEqual(EventStore.append(storage, { event: "video_error" }).bucket, "anonymous");
assert.strictEqual(EventStore.read(storage, "anonymous").pop().event, "video_error");
EventStore.remove(storage, { event: "video_error" });
const exported = EventStore.exportAll(storage);
assert.strictEqual(exported.identity_events.length, 3);
assert.strictEqual(exported.anonymous_events.length, 2);
assert.strictEqual(exported.anonymous_events.some(event => event.participant), false);
assert.deepStrictEqual(EventStore.counts(storage), { identity: 3, anonymous: 2 });
EventStore.clear(storage);
assert.deepStrictEqual(EventStore.counts(storage), { identity: 0, anonymous: 0 });

const broken = memoryStorage();
broken.setItem(EventStore.KEYS.identity, "not-json");
assert.deepStrictEqual(EventStore.read(broken, "identity"), []);
const denied = { getItem: () => null, setItem: () => { throw new Error("denied"); }, removeItem: () => {} };
assert.strictEqual(EventStore.append(denied, named).ok, false);

(async () => {
  const flushing = memoryStorage();
  EventStore.append(flushing, named);
  EventStore.append(flushing, anonymous);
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
  console.log("本机学习记录测试：26 项通过，0 失败");
})().catch(error => { console.error(error.message); process.exit(1); });
