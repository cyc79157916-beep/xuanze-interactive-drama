"use strict";
const Participant = require("./participant.js");

let passed = 0, failed = 0;
function eq(actual, expected, name) {
  const ok = JSON.stringify(actual) === JSON.stringify(expected);
  console.log(`${ok ? "✓" : "✗"} ${name}`);
  ok ? passed++ : failed++;
}
function throws(input, expected, name) {
  try {
    Participant.normalize(input);
    eq("未报错", expected, name);
  } catch (e) {
    eq(e.message, expected, name);
  }
}

eq(Participant.normalize({ department: "  党建工作部  ", name: "  张  晓婷 " }),
  { department: "党建工作部", name: "张 晓婷" }, "去除首尾空白并合并中间空白");
throws({ department: "", name: "张三" }, "请选择单位/部门", "单位/部门必选");
throws({ department: "党建工作部", name: "" }, "请填写姓名", "姓名必填");
throws({ department: "党建工作部", name: "张" }, "姓名至少需要 2 个字符", "姓名至少两个字符");
throws({ department: "=HYPERLINK()", name: "张三" }, "部门和姓名不能以 = + - @ 开头，也不能包含 < >", "拒绝公式注入");
throws({ department: "党建工作部", name: "<img>" }, "部门和姓名不能以 = + - @ 开头，也不能包含 < >", "拒绝标签注入");
throws({ department: "党建工作部", name: "@SUM" }, "部门和姓名不能以 = + - @ 开头，也不能包含 < >", "拒绝公式前缀");
throws({ department: "部".repeat(51), name: "张三" }, "部门名称不能超过 50 个字符", "部门长度限制");
throws({ department: "党建工作部", name: "张".repeat(31) }, "姓名不能超过 30 个字符", "姓名长度限制");
eq(Participant.isRegistered(null), false, "未登记人员不得进入播放");
eq(Participant.isRegistered({ department: "党建工作部", name: "张三" }), true, "已登记人员可以进入播放");

console.log(`\n${passed} 通过，${failed} 失败`);
process.exit(failed ? 1 : 0);
