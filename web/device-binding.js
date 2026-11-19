/* 轻量设备绑定：只使用浏览器生成的随机设备号，不读取 IP 或硬件指纹 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.DeviceBinding = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const DEVICE_KEY = "chongci.device.id.v1";
  const BINDING_KEY = "chongci.device.binding.v1";
  const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

  function newUuid() {
    if (!globalThis.crypto) throw new Error("当前浏览器不支持设备编号生成");
    if (globalThis.crypto.randomUUID) return globalThis.crypto.randomUUID();
    const bytes = new Uint8Array(16);
    globalThis.crypto.getRandomValues(bytes);
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    const hex = [...bytes].map(value => value.toString(16).padStart(2, "0")).join("");
    return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
  }

  function ensureDeviceId(storage) {
    const current = storage.getItem(DEVICE_KEY);
    if (current && UUID_RE.test(current)) return current;
    const deviceId = newUuid();
    storage.setItem(DEVICE_KEY, deviceId);
    return deviceId;
  }

  function readBinding(storage) {
    const raw = storage.getItem(BINDING_KEY);
    if (!raw) return null;
    const binding = JSON.parse(raw);
    if (!binding || !UUID_RE.test(binding.device_id || "") || !binding.department || !binding.participant_name) {
      throw new Error("本机设备绑定记录异常，请检查浏览器存储后重试");
    }
    return binding;
  }

  function saveBinding(storage, binding) {
    storage.setItem(BINDING_KEY, JSON.stringify(binding));
  }

  function samePerson(binding, participant) {
    return binding.department === participant.department && binding.participant_name === participant.name;
  }

  function conflictError() {
    const error = new Error("当前设备已绑定其他人员。请使用本人常用设备，或联系管理员处理。");
    error.code = "DEVICE_PERSON_MISMATCH";
    return error;
  }

  async function bind(storage, participant, bindCloud) {
    const deviceId = ensureDeviceId(storage);
    const current = readBinding(storage);
    if (current && !samePerson(current, participant)) throw conflictError();
    const binding = current || {
      device_id: deviceId,
      department: participant.department,
      participant_name: participant.name,
      bound_at: new Date().toISOString(),
      cloudBound: false
    };
    if (binding.cloudBound) return { binding, cloudPending: false };
    if (typeof bindCloud === "function") {
      try {
        await bindCloud({
          device_id: deviceId,
          department: binding.department,
          participant_name: binding.participant_name
        });
        binding.cloudBound = true;
        binding.last_synced_at = new Date().toISOString();
        saveBinding(storage, binding);
        return { binding, cloudPending: false };
      } catch (error) {
        const code = String(error && error.code || "").replace(/^DATABASE_/, "");
        if (code === "P0001" || code === "DEVICE_PERSON_MISMATCH") throw conflictError();
      }
    }
    binding.cloudBound = false;
    saveBinding(storage, binding);
    return { binding, cloudPending: true };
  }

  return { DEVICE_KEY, BINDING_KEY, ensureDeviceId, readBinding, samePerson, bind };
});
