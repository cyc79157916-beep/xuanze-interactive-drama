"use strict";
const assert = require("assert");
const DeviceBinding = require("./device-binding.js");

function memoryStorage() {
  const values = new Map();
  return {
    getItem: key => values.has(key) ? values.get(key) : null,
    setItem: (key, value) => values.set(key, String(value)),
    removeItem: key => values.delete(key)
  };
}

const person = { department: "党建工作部", name: "测试人员" };

(async () => {
  const storage = memoryStorage();
  const deviceId = DeviceBinding.ensureDeviceId(storage);
  assert.match(deviceId, /^[0-9a-f-]{36}$/i);
  assert.strictEqual(DeviceBinding.ensureDeviceId(storage), deviceId);

  let calls = 0;
  let payloadSeen = null;
  const cloud = async payload => { calls++; payloadSeen = payload; return { status: "created" }; };
  const first = await DeviceBinding.bind(storage, person, cloud);
  assert.strictEqual(first.binding.device_id, deviceId);
  assert.strictEqual(first.cloudPending, false);
  assert.deepStrictEqual(payloadSeen, { device_id: deviceId, department: person.department, participant_name: person.name });
  await DeviceBinding.bind(storage, person, cloud);
  assert.strictEqual(calls, 1);
  await assert.rejects(() => DeviceBinding.bind(storage, { department: "测试部", name: "其他人员" }, cloud), error => error.code === "DEVICE_PERSON_MISMATCH");

  const offlineStorage = memoryStorage();
  const offline = await DeviceBinding.bind(offlineStorage, person, async () => { throw new Error("offline"); });
  assert.strictEqual(offline.cloudPending, true);
  const recovered = await DeviceBinding.bind(offlineStorage, person, cloud);
  assert.strictEqual(recovered.cloudPending, false);

  const conflictStorage = memoryStorage();
  const conflict = new Error("device_bound_to_other");
  conflict.code = "DATABASE_P0001";
  await assert.rejects(() => DeviceBinding.bind(conflictStorage, person, async () => { throw conflict; }), error => error.code === "DEVICE_PERSON_MISMATCH");

  const broken = memoryStorage();
  broken.setItem(DeviceBinding.BINDING_KEY, "not-json");
  assert.throws(() => DeviceBinding.readBinding(broken));
  console.log("设备绑定测试：11 项通过，0 失败");
})().catch(error => { console.error(error); process.exit(1); });
