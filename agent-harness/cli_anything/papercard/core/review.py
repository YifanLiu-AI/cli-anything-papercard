"""Offline quote and number checks. All inputs are local, UTF-8 files."""
import argparse
import json
from pathlib import Path
import re
import sys

ASSETS = Path(__file__).resolve().parents[1] / "resources" / "review"
NUMBER = re.compile(r"[+−-]?(?:[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?[%％]?")
TYPES = ("result", "analysis", "question")


def numbers(text):
    return [m.replace("−", "-").replace("％", "%") for m in NUMBER.findall(text)]


def check_note(lines, note):
    if not isinstance(note, dict) or note.get("type") not in TYPES:
        raise ValueError("type 请填写 result、analysis 或 question。")
    if any(not isinstance(note.get(k), str) for k in ("quote", "claim")):
        raise ValueError("claim 和 quote 都应是字符串。")
    line = note.get("line")
    if "line" in note and (type(line) is not int or not 1 <= line <= 2**53 - 1):
        raise ValueError("line 应为从 1 开始的整数。")
    quote, claim = note["quote"].strip(), note["claim"].strip()
    if not quote or not claim or "\n" in quote or "\r" in quote:
        return {"status": "incomplete"}
    hits = [i for i, text in enumerate(lines, start=1) if quote in text]
    if not hits:
        return {"status": "missing"}
    if line is not None and line not in hits:
        return {"status": "moved", "candidates": hits[:5]}
    if line is None and len(hits) > 1:
        return {"status": "ambiguous", "candidates": hits[:5]}
    chosen = line or hits[0]
    if note["type"] == "result":
        evidence = set(numbers(quote))
        absent = list(dict.fromkeys(n for n in numbers(claim) if n not in evidence))
        if absent:
            return {"status": "numbers", "line": chosen, "absent": absent}
    return {"status": "matched", "line": chosen}


def evaluate(source, document):
    if not source.strip():
        raise ValueError("请提供非空的原文。")
    if not isinstance(document, dict) or not isinstance(document.get("title"), str) or not document["title"].strip():
        raise ValueError("请填写卡片标题 title。")
    if "practice" in document and type(document["practice"]) is not bool:
        raise ValueError("practice 应为布尔值。")
    notes = document.get("notes")
    if not isinstance(notes, list) or not notes:
        raise ValueError("notes 至少需要一条批注。")
    lines = re.split(r"\r\n?|\n", source)
    rows = []
    for index, note in enumerate(notes, start=1):
        try:
            rows.append({"index": index, **check_note(lines, note)})
        except ValueError as exc:
            raise ValueError(f"第 {index} 条批注：{exc}") from None
    matched = sum(row["status"] == "matched" for row in rows)
    return {"ok": matched == len(rows), "matched": matched, "total": len(rows), "results": rows}


def render(source, document):
    # Only this JSON block contains user input. Never interpolate it into JS or HTML.
    data = json.dumps({"source": source, "document": document}, ensure_ascii=False, separators=(",", ":"))
    data = data.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    template = (ASSETS / "page.html").read_text(encoding="utf-8")
    for filename in ("style.css", "core.js", "app.js"):
        template = template.replace("{{" + filename + "}}", (ASSETS / filename).read_text(encoding="utf-8"))
    return template.replace("{{data}}", data)


def run(notes, source, html=None, dry_run=False):
    try:
        document = json.loads(Path(notes).read_text(encoding="utf-8-sig"))
        content = Path(source).read_text(encoding="utf-8-sig")
    except json.JSONDecodeError as exc:
        raise ValueError(f"批注 JSON 无法解析，请检查第 {exc.lineno} 行。") from None
    except (OSError, UnicodeError):
        raise ValueError("请检查原文与批注文件是否可读，并使用 UTF-8 编码。") from None
    result = evaluate(content, document)
    if html is not None:
        path = Path(html)
        if path.suffix.lower() != ".html":
            raise ValueError("请为核对页指定 .html 文件名。")
        if path.exists() or path.is_symlink():
            raise ValueError("输出文件已存在，请换一个新文件名。")
        if not dry_run:
            try:
                with path.open("x", encoding="utf-8", newline="\n") as out:
                    out.write(render(content, document))
            except OSError:
                raise ValueError("无法新建核对页，请确认输出目录存在且可写。") from None
        result["planned_html" if dry_run else "html"] = str(path)
    return result


def main():
    parser = argparse.ArgumentParser(description="用本地原文逐条核对批注，输出 JSON。")
    parser.add_argument("notes", type=Path, help="批注 JSON")
    parser.add_argument("--source", type=Path, required=True, help="UTF-8 原文 TXT 或 Markdown")
    parser.add_argument("--html", type=Path, help="另存核对页，包含原文全文")
    parser.add_argument("--dry-run", action="store_true", help="只核对，不写文件")
    args = parser.parse_args()
    try:
        result = run(args.notes, args.source, args.html, args.dry_run)
    except ValueError as exc:
        result = {"ok": False, "error": str(exc)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
