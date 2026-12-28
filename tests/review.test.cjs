const assert = require("node:assert/strict");
const {test} = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const Review = require("../agent-harness/cli_anything/papercard/resources/review/core.js");

for (const {source, note, expect} of require("./review-cases.json")) {
  test(expect.status + " · " + note.claim, () => {
    Review.validate({title: "Test", notes: [note]});
    assert.deepEqual(Review.check(source.split(/\r\n?|\n/), note), expect);
  });
}

test("reject malformed imports", () => {
  for (const row of [null, {}, {line: 0}, {type: "unknown"}, {quote: 14}]) {
    const note = {type: "result", quote: "Sample", claim: "Point"};
    const data = !row || !Object.keys(row).length ? row : Object.assign(note, row);
    assert.throws(() => Review.validate({title: "Test", notes: [data]}));
  }
});

test("shipped sample contains only embedded resources and runnable scripts", () => {
  const html = fs.readFileSync(path.join(__dirname, "../examples/Review.html"), "utf8");
  const scripts = [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)];
  assert.equal(scripts.length, 2);
  assert.doesNotMatch(html, /<(?:script|link|iframe|img)[^>]+(?:src|href)=/i);
  const {source, document} = JSON.parse(scripts[0][2]);
  new vm.Script(scripts[1][2]);
  Review.validate(document);
  assert.equal(document.practice, true);
  for (const note of document.notes) {
    assert.equal(Review.check(source.split("\n"), note).status, "matched");
  }
});

test("the offline editor returns focus after title edits and flags invalid line numbers", () => {
  const html = fs.readFileSync(path.join(__dirname, "../examples/Review.html"), "utf8");
  assert.doesNotMatch(html, /<svg\b|<canvas\b|border-left:|placeholder=/i);
  assert.match(html, /prefers-color-scheme:\s*dark/);
  const scripts = [...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)];
  let focused;
  function element() {
    return {
      dataset:{}, children:[], textContent:"", value:"", validity:{valid:true},
      append(...nodes) { this.children.push(...nodes); },
      replaceChildren(...nodes) { this.children = nodes; },
      setAttribute(key,value) { this[key] = value; },
      getBoundingClientRect() { return {top:0, height:10}; },
      click() { this.onclick(); },
      focus() { focused = this; },
    };
  }
  const fields = Object.fromEntries([...html.matchAll(/\bid="([^"]+)"/g)].map(m => [m[1],element()]));
  fields.dataset.textContent = scripts[0][1];
  const document = {createElement:element, createDocumentFragment:element, getElementById:id => fields[id]};
  vm.runInNewContext(scripts[1][1], {document, window:{addEventListener() {}}});
  const title = fields.title.textContent;
  fields.rename.click();
  assert.equal(focused, fields.titleText);
  fields.titleText.value = "";
  fields.titleOK.click();
  assert.equal(fields.titleText["aria-invalid"], "true");
  fields.titleText.onkeydown({key:"Escape"});
  assert.equal(focused, fields.rename);
  assert.equal(fields.title.textContent, title);
  fields.rename.click();
  fields.titleText.value = "Edited title";
  fields.titleText.onkeydown({key:"Enter", isComposing:true});
  assert.equal(fields.title.textContent, title);
  fields.titleText.onkeydown({key:"Enter"});
  assert.equal(fields.title.textContent, "Edited title");
  assert.equal(focused, fields.rename);
  fields.lineNumber.value = "0";
  fields.lineNumber.valueAsNumber = 0;
  fields.lineNumber.validity.valid = false;
  fields.lineNumber.oninput();
  assert.equal(fields.lineNumber["aria-invalid"], "true");
  assert.match(fields.status.textContent, /正整数/);
  fields.lineNumber.value = "";
  fields.lineNumber.validity.valid = true;
  fields.lineNumber.oninput();
  assert.equal(fields.lineNumber["aria-invalid"], "false");
  fields.add.click();
  assert.equal(focused, fields.claim);
});
