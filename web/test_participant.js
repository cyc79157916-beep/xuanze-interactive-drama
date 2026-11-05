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
throws({ department: "", name: "张三" }, "请填写部门名称", "部门必填");
throws({ department: "党建工作部", name: "" }, "请填写姓名", "姓名必填");
throws({ department: "部".repeat(51), name: "张三" }, "部门名称不能超过 50 个字符", "部门长度限制");
throws({ department: "党建工作部", name: "张".repeat(31) }, "姓名不能超过 30 个字符", "姓名长度限制");

console.log(`\n${passed} 通过，${failed} 失败`);
process.exit(failed ? 1 : 0);
