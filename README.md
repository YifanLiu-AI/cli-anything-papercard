# PaperCard · 论文精读卡

[![PaperCard review](https://github.com/YifanLiu-AI/cli-anything-papercard/actions/workflows/review.yml/badge.svg)](https://github.com/YifanLiu-AI/cli-anything-papercard/actions/workflows/review.yml)
[![离线核对页](docs/badges/offline.svg)](examples/Review.html)
[![CLI 使用 Python 3.11 或更高版本](docs/badges/python.svg)](agent-harness/setup.py)
[![封装代码 MIT](docs/badges/license.svg)](LICENSE)

把论文的方法原图、关键结果和你的解读整理成中文卡片。组会上有人问「这个数字从哪儿来？」点一下笔记，就能把摘录和上下文放在一起看。

**[下载离线练习卡](https://github.com/YifanLiu-AI/cli-anything-papercard/raw/refs/heads/main/examples/Review.html)** · [用自己的论文](#用自己的论文) · [生成带原图的完整卡片](#生成带原图的完整卡片) · [English CLI guide](agent-harness/cli_anything/papercard/README.md)

![虚构练习，左侧记录查找笔记的时间变化，右侧给出原文摘录和实验限制](docs/review.svg)

## 先试一张卡

把 [Review.html](examples/Review.html) 保存到电脑上，用浏览器打开。只需这一个文件，无需安装软件或登录。若 GitHub 显示源码，点文件右上角的 **Download raw file**。

在这份虚构练习里，一次查找从 32 秒缩短到 18 秒。点第二条笔记，你会看到一个容易忽略的条件，实验没有记录建立索引的时间。第一次使用真的更省时吗？

把第一条观点的 **18** 改成 **8**。页面会指出摘录里找不到这个数字。改回后，即使把「降到」写成「升到」，数字仍然能对上。比较方向和结论是否成立，留给读者对照原句判断。

## 用自己的论文

1. 点 **换原文**，选择 UTF-8 的 TXT 或 Markdown。已有项目可直接选 `cards/sources/论文编号/paper.txt`。
2. 在原文的同一行内选一段文字，点 **用选中的原文做摘录**。写下你想讲的一句话，标成「原文结果」「个人解读」或「待讨论」。
3. 点 **打印卡片** 带去组会，或 **下载批注 JSON** 继续编辑。下次先换原文，再读入批注。刷新前记得保存。

文件留在浏览器里。批注包含摘录，命令行导出的核对页包含完整原文，分享前请确认授权。

### 在命令行复查

克隆仓库后，下面这组命令只用 Python 标准库。最后一条会在当前目录新建 `my-review.html`。

```bash
git clone https://github.com/YifanLiu-AI/cli-anything-papercard.git
cd cli-anything-papercard
python3 scripts/review.py examples/notes.json --source examples/example.txt --html my-review.html
```

你会看到 `"matched": 3`。把 [练习原文](examples/example.txt) 和 [练习批注](examples/notes.json) 换成自己的文件即可复查。详见 [批注格式、返回值和行号变更](docs/review.md)。

## 生成带原图的完整卡片

完整 CLI 从论文正文和你选定的方法原图生成中文卡片，附 16 节可展开的精读记录。使用 macOS 或 Linux，准备 Python 3.11+、uv、Node.js 和 npm。在仓库根目录执行下面的命令，将路径和 arXiv 编号换成自己的，先从图像列表中选出方法图。

```bash
uv tool install ./agent-harness
cli-anything-papercard project init ./cards
cli-anything-papercard -p ./cards backend install
cli-anything-papercard source inspect ./paper.html
cli-anything-papercard -p ./cards paper add ./paper.html --id 2607.15275 --figure-index 1
cli-anything-papercard -p ./cards --dry-run run
```

`--figure-index 1` 表示列表中第一张图。也可用 `--figure ./method.png` 明确指定原图。导入 TXT 或 Markdown 时需要另给位图，PDF 请先提取正文和原图。传入 arXiv 编号或链接时，CLI 会联网获取 HTML。

已有下载的批注？直接与这篇论文导入时保存的正文核对，无需模型。

```bash
cli-anything-papercard -p ./cards --json source check papercard-notes.json --id 2607.15275
```

**真正生成前**，请先看 [模型与渠道设置](agent-harness/cli_anything/papercard/README.md#model-credentials)。`run` 会复用有效响应，缺少文案时会把正文等材料发给你配置的模型服务，可能产生费用。确认预演结果后再执行。

```bash
cli-anything-papercard -p ./cards run
```

用浏览器打开 `cards/output/论文卡片.html`，同一目录还会生成 `论文卡片.md` 和 `inline.html`。需要给 AI 助手安装[配套技能](skills/cli-anything-papercard/SKILL.md)时，另执行 `npx skills add YifanLiu-AI/cli-anything-papercard --skill cli-anything-papercard`。

## 参与开发

| 要找的内容 | 位置 |
| --- | --- |
| 产品需求和使用场景 | [docs/PRD.md](docs/PRD.md) |
| 可编辑的练习素材 | [examples/](examples/) |
| 命令、来源处理、模型生成与核对逻辑 | [agent-harness/cli_anything/papercard/](agent-harness/cli_anything/papercard/) |
| 核对页模板和浏览器脚本 | [resources/review/](agent-harness/cli_anything/papercard/resources/review/) |
| 复现测试和更新样卡 | [docs/review.md](docs/review.md#开发与复现) |

封装代码采用 [MIT](LICENSE)。随包提供的原始审计器、界面组件及辅助工具保留[各自的许可](THIRD_PARTY_NOTICES.md)。
