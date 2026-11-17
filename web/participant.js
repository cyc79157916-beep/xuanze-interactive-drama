(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Participant = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  function normalize(input) {
    const department = String(input && input.department || "").trim().replace(/\s+/g, " ");
    const name = String(input && input.name || "").trim().replace(/\s+/g, " ");
    if (!department) throw new Error("请选择单位/部门");
    if (!name) throw new Error("请填写姓名");
    const unsafe = /^[=+\-@\t\r]|[<>]/;
    if (unsafe.test(department) || unsafe.test(name)) throw new Error("部门和姓名不能以 = + - @ 开头，也不能包含 < >");
    if (name.length < 2) throw new Error("姓名至少需要 2 个字符");
    if (department.length > 50) throw new Error("部门名称不能超过 50 个字符");
    if (name.length > 30) throw new Error("姓名不能超过 30 个字符");
    return { department, name };
  }

  function isRegistered(input) {
    return Boolean(input && input.department && input.name);
  }

  return { normalize, isRegistered };
});
