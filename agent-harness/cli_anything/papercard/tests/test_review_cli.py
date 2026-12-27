"""Local CLI integration using a synthetic paper, without a backend or model."""
import json
from click.testing import CliRunner
from PIL import Image

from cli_anything.papercard.papercard_cli import cli


def invoke(*args, code=0):
    result = CliRunner().invoke(cli, ["--json", *map(str, args)])
    assert result.exit_code == code, result.output
    return json.loads(result.output)


def make_notes(tmp_path, claim):
    notes = tmp_path / "notes.json"
    notes.write_text(json.dumps({
        "title": "演示",
        "notes": [{"type": "result", "claim": claim, "quote": "18 秒"}],
    }), encoding="utf-8")
    return notes


def test_dry_run_and_issue_report(tmp_path):
    source = tmp_path / "example.md"
    source.write_text("演示 18 秒。", encoding="utf-8-sig")
    notes = make_notes(tmp_path, "8 秒")
    html = tmp_path / "report.html"
    args = ["source", "check", notes, "--source", source, "--html", html]
    assert invoke("--dry-run", *args, code=1)["planned_html"] == str(html)
    assert not html.exists()
    report = invoke(*args, code=1)
    assert report["results"][0]["absent"] == ["8"]
    original = html.read_bytes()
    assert "演示 18 秒".encode() in original
    assert "已存在" in invoke(*args, code=1)["error"]
    assert html.read_bytes() == original
    assert invoke("source", "check", notes, code=1)["ok"] is False
    assert invoke(*args, "--id", "0000.00000", code=1)["ok"] is False


def test_local_source_and_duplicate_image_captions(tmp_path):
    root = tmp_path / "cards"
    image = tmp_path / "my figure.png"
    Image.new("RGB", (4, 3), "white").save(image)
    source = tmp_path / "file.html"
    source.write_text(
        '<article><h1>测试样稿</h1><p>用时 18 秒</p>'
        '<figure><img src="my%20figure.png"><figcaption>第一次展示</figcaption></figure>'
        '<figure><img src="my%20figure.png"><figcaption>第二次展示</figcaption></figure></article>',
        encoding="utf-8",
    )
    invoke("project", "init", root)
    key = "0000.00000"
    invoke("-p", root, "paper", "add", source, "--id", key, "--figure-index", 2)
    caption = root / "sources" / key / "figure.json"
    assert json.loads(caption.read_text(encoding="utf-8"))["caption"] == "第二次展示"
    manifest = (root / "project.json").read_bytes()
    notes = make_notes(tmp_path, "18 秒")
    args = ["-p", root, "source", "check", notes, "--id"]
    assert invoke(*args, key + "v1")["matched"] == 1
    assert invoke(*args, "0000.99999", code=1)["ok"] is False
    assert (root / "project.json").read_bytes() == manifest
    source.write_text(source.read_text(encoding="utf-8").replace("%20", " "), encoding="utf-8")
    invoke("-p", root, "paper", "add", source, "--id", "0000.00001", "--figure", image)
    other = root / "sources" / "0000.00001" / "figure.json"
    assert json.loads(other.read_text(encoding="utf-8"))["caption"] == "第一次展示"


def test_invalid_notes(tmp_path):
    broken = tmp_path / "broken.json"
    broken.write_text("{", encoding="utf-8")
    result = invoke("source", "check", broken, "--source", broken, code=1)
    assert "JSON" in result["error"]
