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
