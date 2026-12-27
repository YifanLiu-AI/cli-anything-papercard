"use strict";
const Review = (() => {
  function numbers(text) {
    const pattern = /[+−-]?(?:[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?[%％]?/g;
    return (text.match(pattern) || []).map(s => s.replace("−", "-").replace("％", "%"));
  }

  function validate(doc) {
    if (!doc || typeof doc.title !== "string" || !doc.title.trim()) {
      throw new Error("请填写卡片标题 title。");
    }
    if ("practice" in doc && typeof doc.practice !== "boolean") {
      throw new Error("practice 应为布尔值。");
    }
    if (!Array.isArray(doc.notes) || !doc.notes.length) {
      throw new Error("notes 至少需要一条批注。");
    }
    doc.notes.forEach((note, i) => {
      if (!note || !["result", "analysis", "question"].includes(note.type) ||
          typeof note.quote !== "string" || typeof note.claim !== "string" ||
          ("line" in note && (!Number.isSafeInteger(note.line) || note.line < 1))) {
        throw new Error(`第 ${i + 1} 条批注格式有误，请检查 type、claim、quote 和 line。`);
      }
    });
  }

  function check(lines, note) {
    const claim = note.claim.trim(), quote = note.quote.trim();
    if (!claim || !quote || /[\r\n]/.test(quote)) return {status: "incomplete"};
    const hits = [];
    lines.forEach((text, i) => { if (text.includes(quote)) hits.push(i + 1); });
    if (!hits.length) return {status: "missing"};
    if (note.line !== undefined && !hits.includes(note.line)) {
      return {status: "moved", candidates: hits.slice(0, 5)};
    }
    if (note.line === undefined && hits.length > 1) {
      return {status: "ambiguous", candidates: hits.slice(0, 5)};
    }
    const line = note.line || hits[0];
    if (note.type === "result") {
      const evidence = new Set(numbers(quote));
      const absent = [...new Set(numbers(claim).filter(s => !evidence.has(s)))];
      if (absent.length) return {status: "numbers", line, absent};
    }
    return {status: "matched", line};
  }

  return {validate, check};
})();
if (typeof module !== "undefined") module.exports = Review;
