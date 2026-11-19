"use strict";
const assert = require("assert");
const { createTrainingCloud } = require("./cloud-client.js");

const calls = [];
const sdk = {
  createWorkBuddyCloud(config) {
    calls.push({ type: "init", config });
    return { database: {
      from(table) {
        return { insert: async row => { calls.push({ type: "insert", table, row }); return { error: null }; } };
      },
      rpc: async (name, args) => { calls.push({ type: "rpc", name, args }); return { data: { status: "created" }, error: null }; }
    } };
  }
};
const publicConfig = { endpoint: "https://from-public-config.example", oauthRelayBaseUrl: "https://relay.example", publishableKey: "public-test" };
const client = createTrainingCloud(sdk, publicConfig);

(async () => {
  assert.strictEqual(client.enabled, true);
  assert.strictEqual(calls[0].config.endpoint, publicConfig.endpoint);
  assert.strictEqual(calls[0].config.publishableKey, publicConfig.publishableKey);
  assert.strictEqual(calls[0].config.oauthRelayBaseUrl, publicConfig.oauthRelayBaseUrl);
  const base = { schema_version: 1, release_version: "test", event_id: "event-1", occurred_at: "2026-11-07T00:00:00Z", session_id: "s1", story_title: "测试", device_id: "4b6f8f1e-85f4-4a58-9e0e-3f4a3e25f101", data: {} };
  await client.append({ ...base, event: "session_completed", data: { completed: true, nodes: ["e2_03Qc"] }, participant: { department: "测试部", name: "测试人员" } });
  await client.append({ ...base, event: "video_error" });
  assert.strictEqual(calls[1].table, "training_identity_events");
  assert.strictEqual(calls[1].row.participant_name, "测试人员");
  assert.strictEqual(calls[1].row.event_id, "event-1");
  assert.deepStrictEqual(calls[1].row.data, { completed: true });
  assert.strictEqual(calls[1].row.device_id, base.device_id);
  assert.strictEqual(calls[2].table, "training_anonymous_events");
  assert.strictEqual("participant" in calls[2].row, false);
  assert.strictEqual("department" in calls[2].row, false);
  assert.strictEqual("participant_name" in calls[2].row, false);
  assert.strictEqual("device_id" in calls[2].row, false);
  await assert.rejects(() => client.append({ ...base, event: "choice_made" }));
  await assert.rejects(() => client.append({ ...base, event: "ending_reached" }));
  assert.strictEqual(calls.length, 3);
  const binding = await client.bindDevice({ device_id: base.device_id, department: "测试部", participant_name: "测试人员" });
  assert.strictEqual(binding.status, "created");
  assert.strictEqual(calls[3].name, "register_training_device");
  assert.deepStrictEqual(calls[3].args, { p_device_id: base.device_id, p_department: "测试部", p_participant_name: "测试人员" });
  const disabled = createTrainingCloud(null, null);
  assert.strictEqual(disabled.enabled, false);
  await assert.rejects(() => disabled.append(base));
  await assert.rejects(() => disabled.bindDevice({}));
  const slowSdk = {
    createWorkBuddyCloud() {
      return { database: { from() { return { insert: () => new Promise(() => {}) }; } } };
    }
  };
  const slowClient = createTrainingCloud(slowSdk, { ...publicConfig, requestTimeoutMs: 5 });
  await assert.rejects(() => slowClient.append({ ...base, event: "video_error" }), error => error.code === "TIMEOUT");
  const duplicateSdk = {
    createWorkBuddyCloud() {
      return { database: { from() { return { insert: async () => ({ error: { code: "DATABASE_23505" } }) }; } } };
    }
  };
  const duplicateClient = createTrainingCloud(duplicateSdk, publicConfig);
  const duplicateResult = await duplicateClient.append({ ...base, event: "video_error" });
  assert.strictEqual(duplicateResult.duplicate, true);
  console.log("云服务客户端测试：24 项通过，0 失败");
})().catch(error => { console.error(error.message); process.exit(1); });
