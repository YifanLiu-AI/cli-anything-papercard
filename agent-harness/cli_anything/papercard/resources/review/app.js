(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const element = (tag, text) => {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    return el;
  };
  const labels = {result: "原文结果", analysis: "个人解读", question: "待讨论"};
  const blank = () => ({type: "result", claim: "", quote: ""});
  const initial = JSON.parse($("dataset").textContent);
  let doc = initial.document, lines = initial.source.split(/\r\n?|\n/);
  let selected = 0, full = false, dirty = false, results = [];
  const current = () => doc.notes[selected];
  const state = () => {
    const text = dirty ? "有未下载的修改" : "";
    if ($("state").textContent !== text) $("state").textContent = text;
  };
  const notify = text => {
    $("notice").textContent = text;
    $("notice").hidden = !text;
  };
  const noteButton = (note, index) => {
    const button = element("button");
    button.append(element("span", String(index + 1).padStart(2, "0") + "　" + labels[note.type]),
      element("strong"), element("b", note.claim || "未填观点"));
    button.onclick = () => {
      selected = index;
      full = false;
      display();
    };
    return button;
  };

  function explain(result) {
    switch (result.status) {
      case "invalid": return "行号应为正整数，或留空。";
      case "matched": return "已定位至第 " + result.line + " 行" +
        (current().type === "result" && /\d/.test(current().claim) ? " · 数字一致" : "");
      case "incomplete": return /[\r\n]/.test(current().quote.trim()) ? "摘录跨行，请保留单行文字。" : "观点或摘录未填完整。";
      case "missing": return "原文中未找到摘录，请核对标点和空格。";
      case "ambiguous": return "多行匹配，需指定行号。";
      case "moved": return "摘录与所填行号不符。";
      case "numbers": return "第 " + result.line + " 行摘录缺少数字 " + result.absent.join("、");
    }
  }

  // Preserve text selections and scroll position while the user edits the claim.
  let previousView;
  function showSource(result) {
    const panel = $("source");
    const oldScroll = panel.scrollTop;
    const anchor = result.line || result.candidates?.[0];
    const quote = current().quote.trim();
    if (previousView && previousView.lines === lines && previousView.anchor === anchor &&
        previousView.full === full && previousView.quote === quote) return;
    previousView = {lines, anchor, full, quote};
    const start = !full && anchor ? Math.max(0, anchor - 3) : 0;
    const end = !full && anchor ? Math.min(lines.length, anchor + 2) : lines.length;
    const fragment = document.createDocumentFragment();
    let mark;
    for (let i = start; i < end; i++) {
      const row = element("p");
      const text = element("span");
      text.dataset.line = i + 1;
      const pos = anchor === i + 1 ? lines[i].indexOf(quote) : -1;
      if (pos >= 0) {
        mark = element("mark", quote);
        text.append(lines[i].slice(0, pos), mark, lines[i].slice(pos + quote.length));
      } else text.textContent = lines[i];
      row.append(element("small", i + 1), text);
      fragment.append(row);
    }
    panel.replaceChildren(fragment);
    panel.scrollTop = oldScroll;
    if (mark) {
      const bounds = panel.getBoundingClientRect(), pos = mark.getBoundingClientRect();
      panel.scrollTop += pos.top - bounds.top - Math.max(0, (panel.clientHeight - pos.height) / 2);
    }
    $("toggle").hidden = !anchor || lines.length <= 5;
    $("toggle").textContent = full ? "只看上下文" : "展开全文";
  }

  function paint() {
    const matched = results.filter(r => r.status === "matched").length;
    $("count").textContent = matched + " / " + results.length;
    const result = results[selected];
    const row = $("notes").children[selected];
    row.children[0].textContent = String(selected + 1).padStart(2, "0") + "　" + labels[current().type];
    row.children[2].textContent = current().claim || "未填观点";
    results.forEach((r, i) => {
      const button = $("notes").children[i];
      button.setAttribute("aria-pressed", i === selected ? "true" : "false");
      const marker = button.children[1];
      marker.className = r.status === "matched" ? "" : "warn";
      marker.textContent = r.status === "matched" ? "第 " + r.line + " 行" : "待核对";
    });
    $("status").textContent = explain(result);
    $("status").className = result.status === "matched" ? "" : "warn";
    $("feedback").textContent = result.status === "matched" ? "" : explain(result);
    $("lineNumber").setAttribute("aria-invalid", String(["invalid", "moved"].includes(result.status)));
    $("meaning").textContent = current().type === "result" ? "核对范围 · 摘录与数字" : "核对范围 · 摘录";
    state();
    $("candidates").replaceChildren(...(result.candidates || []).map(n => {
      const button = element("button", "定位到第 " + n + " 行");
      button.onclick = () => { $("lineNumber").value = n; edit(); $("source").focus(); };
      return button;
    }));
    showSource(result);
  }

  function updateTitle() {
    $("title").textContent = doc.title;
    document.title = doc.title + " · PaperCard";
    $("badge").textContent = doc.practice ? "阅读练习　/　虚构数据" : "我的精读卡";
  }

  function display() {
    updateTitle();
    $("type").value = current().type;
    $("claim").value = current().claim;
    $("quote").value = current().quote;
    $("lineNumber").value = current().line ?? "";
    $("remove").disabled = doc.notes.length < 2;
    $("editIndex").textContent = "编辑第 " + (selected + 1) + " 条";
    if ($("notes").children.length !== doc.notes.length) {
      $("notes").replaceChildren(...doc.notes.map(noteButton));
    }
    results = doc.notes.map(note =>
      note.line !== undefined && (!Number.isSafeInteger(note.line) || note.line < 1)
        ? {status: "invalid"} : Review.check(lines, note));
    paint();
  }

  function edit() {
    dirty = true;
    notify("");
    const input = $("lineNumber");
    const note = current();
    note.type = $("type").value;
    note.claim = $("claim").value;
    note.quote = $("quote").value;
    if (input.value === "" && !input.validity.badInput) delete note.line;
    else note.line = input.valueAsNumber;
    if (note.line !== undefined && (!input.validity.valid || !Number.isSafeInteger(note.line))) {
      results[selected] = {status: "invalid"};
    } else {
      results[selected] = Review.check(lines, note);
    }
    paint();
  }
  for (const id of ["claim", "quote", "lineNumber", "type"]) $(id).oninput = edit;
  $("toggle").onclick = () => { full = !full; showSource(results[selected]); };
  $("add").onclick = () => {
    doc.notes.push(blank());
    selected = doc.notes.length - 1;
    dirty = true;
    display();
    $("notes").scrollTop = $("notes").scrollHeight;
    $("claim").focus();
  };
  $("remove").onclick = () => {
    if (doc.notes.length < 2 || !confirm("移除当前批注？")) return;
    doc.notes.splice(selected, 1);
    selected = Math.min(selected, doc.notes.length - 1);
    dirty = true;
    display();
    $("notes").children[selected].focus();
  };
  $("useSelection").onmousedown = event => event.preventDefault();
  $("useSelection").onclick = () => {
    const selection = window.getSelection();
    const lineOf = node => (node?.nodeType === 1 ? node : node?.parentElement)?.closest("[data-line]");
    const line = lineOf(selection.anchorNode);
    if (!line || line !== lineOf(selection.focusNode) || !selection.toString().trim()) {
      $("feedback").textContent = $("status").textContent = "未选中单行摘录。";
      $("status").className = "warn";
      return;
    }
    $("quote").value = selection.toString().trim();
    $("lineNumber").value = line.dataset.line;
    full = false;
    edit();
    $("quote").focus();
  };
  $("rename").onclick = () => {
    $("editTitle").hidden = false;
    $("titleText").setAttribute("aria-invalid", "false");
    $("titleText").value = doc.title;
    $("titleText").focus();
  };
  $("titleOK").onclick = () => {
    const title = $("titleText").value.trim();
    if (!title) {
      $("titleText").setAttribute("aria-invalid", "true");
      $("titleText").focus();
      return notify("标题不能为空。");
    }
    doc.title = title;
    dirty = true;
    $("editTitle").hidden = true;
    updateTitle();
    state();
    $("rename").focus();
    notify("");
  };
  $("titleCancel").onclick = () => {
    $("editTitle").hidden = true;
    $("rename").focus();
    notify("");
  };
  $("titleText").onkeydown = e => {
    if (e.isComposing) return;
    if (e.key === "Enter") $("titleOK").click();
    if (e.key === "Escape") $("titleCancel").click();
  };

  let readId = 0;
  function openFile(prefix, apply) {
    const input = $(prefix + "File");
    $(prefix + "Load").onclick = () => input.click();
    input.onchange = async () => {
      const file = input.files[0];
      if (!file) return;
      input.value = "";
      const id = ++readId;
      try {
        const text = new TextDecoder("utf-8", {fatal: true}).decode(await file.arrayBuffer());
        if (id !== readId) return;
        if (!text.trim()) throw new Error("文件为空，请换一份。");
        if (!apply(text, file.name)) return;
        notify("");
        $("notes").replaceChildren();
        $("editTitle").hidden = true;
        selected = 0;
        full = false;
        display();
        $("claim").focus();
      } catch (error) {
        if (id !== readId) return;
        $(prefix + "Load").focus();
        notify(error instanceof SyntaxError ? "无法解析批注 JSON，请检查文件格式。" :
          error instanceof TypeError ? "请使用 UTF-8 编码的文本文件。" : error.message);
      }
    };
  }

  let sourceName = doc.title;
  $("fresh").onclick = () => {
    if (!confirm("清空当前笔记并沿用这份原文？如需保留笔记，请先下载批注。")) return;
    readId++;
    doc = {title: sourceName, notes: [blank()], practice: !!doc.practice};
    dirty = true;
    selected = 0;
    full = false;
    $("editTitle").hidden = true;
    notify("");
    display();
    $("claim").focus();
  };
  openFile("source", (text, name) => {
    if (doc.practice) {
      if (dirty && !confirm("换原文会清空练习笔记，继续吗？")) return false;
      doc = {title: name, notes: [blank()]};
      dirty = false;
    }
    sourceName = name;
    lines = text.split(/\r\n?|\n/);
    return true;
  });
  openFile("notes", text => {
    const imported = JSON.parse(text);
    Review.validate(imported);
    if (dirty && !confirm("当前编辑尚未下载，确定替换批注吗？")) return false;
    doc = imported;
    dirty = false;
    return true;
  });
  $("save").onclick = () => {
    try { Review.validate(doc); } catch (error) { notify(error.message); return; }
    const text = JSON.stringify(doc, null, 2) + "\n";
    const blob = new Blob([text], {type: "application/json"});
    const link = element("a");
    link.href = URL.createObjectURL(blob);
    link.download = "papercard-notes.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    dirty = false;
    state();
    $("state").textContent = "已请求下载 papercard-notes.json";
    notify("");
  };

  function printCard() {
    const output = $("printed");
    output.replaceChildren(element("p", "PaperCard　/　" + $("badge").textContent), element("h1", doc.title));
    doc.notes.forEach((note, i) => {
      const article = element("article"), r = results[i];
      article.append(
        element("p", String(i + 1) + "　" + labels[note.type] + "　" +
          (r.line ? "第 " + r.line + " 行　" : "") + (r.status === "matched" ? "摘录已定位" : "待核对")),
        element("h2", note.claim || "（未填写）"),
        element("blockquote", note.quote || "（未摘录）")
      );
      output.append(article);
    });
  }
  $("print").onclick = () => { printCard(); window.print(); };
  window.addEventListener("beforeprint", printCard);
  window.addEventListener("beforeunload", event => {
    if (!dirty) return;
    event.preventDefault();
    event.returnValue = true;
  });
  Review.validate(doc);
  display();
})();
