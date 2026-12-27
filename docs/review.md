# 用原文核对阅读笔记

## 一条批注怎样写

下载 [练习卡](../examples/Review.html)，在浏览器里编辑后点「下载批注 JSON」。也可以参照[样例批注](../examples/notes.json)手写。下面这一条对应[示例文本](../examples/example.txt)的第 4 行。

```json
{
  "title": "临时索引能帮人更快找到一条笔记吗？",
  "practice": true,
  "notes": [
    {
      "type": "result",
      "claim": "临时索引的中位用时是 18 秒。",
      "quote": "临时索引的中位用时为 18 秒。",
      "line": 4
    }
  ]
}
```

自己的论文请省略 `practice`。练习卡用这个标记显示「虚构数据」，第一次换原文时也会清空练习批注。换自己的原文时，页面会保留笔记供复查。点「新卡片」可清空笔记并沿用当前原文。

| 字段 | 怎么填 |
| --- | --- |
| `type` | `result` 表示原文结果，`analysis` 表示个人解读，`question` 表示待讨论的问题 |
| `claim` | 用自己的话写一条观点或问题 |
| `quote` | 从同一行复制连续文字，保留内部标点、大小写和空格 |
| `line` | 可选，从 1 开始计数，空行也算。原句只出现于一行时可省略 |

正文使用 UTF-8 纯文本。Markdown 按源文本匹配。核对已导入的 HTML 时，用项目保存的 `paper.txt`，它的分行可能与浏览器里的排版不同。原文里同一行出现多次相同文字时，页面展示该行第一处，建议把摘录扩展到足以区分的位置。

## 看懂检查结果

```bash
python3 scripts/review.py examples/notes.json --source examples/example.txt
```

安装了 CLI 后也可执行 `cli-anything-papercard --json source check examples/notes.json --source examples/example.txt`。对已有项目，用 `-p ./cards` 指定项目，把 `--source 文件名` 换成 `--id 论文编号`。

| `status` | 下一步 |
| --- | --- |
| `matched` | 已定位原句。继续读上下文，核对单位、方向和解释 |
| `numbers` | `absent` 列出结果里有、摘录里没有的数字。检查抄写或补足摘录 |
| `missing` | 核对原文版本、空格、断行和标点 |
| `ambiguous` | 多行出现同一句，补行号或延长摘录 |
| `moved` | 旧行号不再匹配，结合 `candidates` 重新阅读，最多列出前五个匹配行 |
| `incomplete` | 补齐观点和摘录，摘录仅限一行 |

结果数字按写法逐项查找，`8` 与 `18`、`7` 与 `-7`、`13` 与 `13%` 都不同。允许英文或全角百分号、常用的两种负号。不会自动换算单位或等价表达，也不会判断数字与哪个实验条件对应。个人解读和问题只定位摘录。

正常返回时，`results` 按批注顺序列出详情。所有条目通过字面核对时退出码为 `0`，有待核对项或输入错误时返回非零。输入格式错误时读取 `error`。可选 `--html 新文件.html`，即使某条摘录待核对，也能用生成的页面继续编辑。命令拒绝覆盖已有文件。加入全局 `--dry-run` 可预演而不写文件。

## 开发与复现

在仓库根目录运行。独立样卡只用 Python 标准库，浏览器规则测试使用 Node.js 24。两套检查共同读取 [review-cases.json](../tests/review-cases.json)。

```bash
python3 -B -m unittest discover -s tests -v
node --test tests/review.test.cjs
```

修改页面模板、脚本或练习数据后，先输出一份新文件，查看差异后再更新仓库内的样卡。

```bash
python3 scripts/review.py examples/notes.json --source examples/example.txt --html review-next.html
diff -u examples/Review.html review-next.html
```

完整 CLI 使用项目自带的 [requirements.lock](../requirements.lock)。以下检查覆盖本地导入、重复图片的图注、已导入原文与命令行退出码。

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.lock
uv pip install --python .venv/bin/python --no-deps -e ./agent-harness
.venv/bin/python -m pytest -q agent-harness/cli_anything/papercard/tests -k "not actual_backend"
```

真实卡片渲染还需要 Node 依赖和独立 Chromium，具体见[原有集成测试说明](../agent-harness/cli_anything/papercard/tests/TEST.md)。
