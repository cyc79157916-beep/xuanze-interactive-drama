/* WorkBuddy 云服务：官方 SDK 初始化与学习事件写入 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.TrainingCloud = factory().createTrainingCloud(root.WorkBuddyCloud, root.APP_CONFIG && root.APP_CONFIG.cloud);
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  function createTrainingCloud(sdk, publicConfig) {
    if (!sdk || !publicConfig || !publicConfig.endpoint || !publicConfig.publishableKey) {
      return {
        enabled: false,
        append: async () => { throw new Error("云服务未初始化"); },
        bindDevice: async () => { throw new Error("云服务未初始化"); }
      };
    }
    const cloud = sdk.createWorkBuddyCloud({
      endpoint: publicConfig.endpoint,
      oauthRelayBaseUrl: publicConfig.oauthRelayBaseUrl,
      publishableKey: publicConfig.publishableKey
    });
    const requestTimeoutMs = Number(publicConfig.requestTimeoutMs) || 15000;

    async function withTimeout(request) {
      let timer;
      try {
        return await Promise.race([
          request,
          new Promise((_, reject) => {
            timer = setTimeout(() => {
              const error = new Error("云端写入超时");
              error.code = "TIMEOUT";
              reject(error);
            }, requestTimeoutMs);
          })
        ]);
      } finally {
        clearTimeout(timer);
      }
    }

    async function append(payload) {
      if (payload.event === "choice_made" || payload.event === "ending_reached") {
        throw new Error("个人选择和结局不允许上传");
      }
      const anonymous = payload.event === "video_error";
      const row = {
        schema_version: payload.schema_version,
        release_version: payload.release_version,
        event: payload.event,
        event_id: payload.event_id,
        occurred_at: payload.occurred_at,
        session_id: payload.session_id,
        story_title: payload.story_title,
        data: payload.event === "session_completed" ? { completed: true } : payload.data || {}
      };
      if (!anonymous) {
        if (!payload.participant) throw new Error("实名事件缺少人员信息");
        row.department = payload.participant.department;
        row.participant_name = payload.participant.name;
        row.device_id = payload.device_id;
      }
      const table = anonymous ? "training_anonymous_events" : "training_identity_events";
      const { error } = await withTimeout(cloud.database.from(table).insert(row));
      if (error) {
        if (error.code === "23505" || error.code === "DATABASE_23505") return { ok: true, duplicate: true };
        throw error;
      }
      return { ok: true, duplicate: false };
    }

    async function bindDevice(payload) {
      const { data, error } = await withTimeout(cloud.database.rpc("register_training_device", {
        p_device_id: payload.device_id,
        p_department: payload.department,
        p_participant_name: payload.participant_name
      }));
      if (error) throw error;
      return data;
    }

    return { enabled: true, append, bindDevice };
  }

  return { createTrainingCloud };
});
