# PaperCard · 论文精读卡

[![PaperCard tests](https://github.com/YifanLiu-AI/cli-anything-papercard/actions/workflows/review.yml/badge.svg)](https://github.com/YifanLiu-AI/cli-anything-papercard/actions/workflows/review.yml)
[![Python 3.11+](docs/badges/python.svg)](agent-harness/setup.py)
[![MIT](docs/badges/license.svg)](LICENSE)

把一篇论文或一组论文做成可离线翻阅的中文卡片。**先看方法原图、三步讲解和实验对照表，再展开 16 节精读。** 组会上可以直接翻页讲，写笔记时可以回到 Markdown，沿着图号、表号和章节找原文。

[English guide](agent-harness/cli_anything/papercard/README.md) · [给 AI 助手的技能](skills/cli-anything-papercard/SKILL.md) · [产品说明](docs/PRD.md) · [复现与测试](docs/reproduce.md)

## 一张卡里有什么

| 想弄清的问题 | 卡片里看哪里 |
| --- | --- |
| 解决的是什么问题？ | 一句话结论、实际困难和论文里的例子 |
| 方法到底怎么跑？ | 三段方法拆解和你选定的完整原图。第 07–09 节展开输入、输出、模块和必要公式 |
| 结果是和谁比的？ | 对照表、指标解释和图表出处。第 10 节逐项看基线、数据、预算和实验条件 |
| 结论能用到哪儿？ | 第 11–16 节分别讲结果含义、作者承认的局限、读者分析、迁移思路和待验证的研究设想 |

## 安装

在 macOS 或 Linux 上准备好 uv、Python 3.11+、Node.js 和 npm。首次安装需要联网，下面用 Python 3.12 和仓库锁定的依赖版本。

```bash
git clone https://github.com/YifanLiu-AI/cli-anything-papercard.git
cd cli-anything-papercard
uv tool install --python 3.12 -c requirements.lock ./agent-harness
cli-anything-papercard --help
```

如果希望助手替你操作 CLI，再安装配套的技能说明。

```bash
npx skills add YifanLiu-AI/cli-anything-papercard --skill cli-anything-papercard
```

## 做第一张卡

### 1. 建一个论文集，先看看原文里有哪些图

保存论文 HTML 时保留图片的目录结构。以 `paper.html` 为例，最后一条命令会列出标题、章节、原图、图注、表格和公式。页面写了 `<base href="figures/">` 时，`src="method.png"` 指向 `figures/method.png`。

```bash
cli-anything-papercard project init ./cards
cli-anything-papercard -p ./cards backend install
cli-anything-papercard --json source inspect ./paper.html
```

构建工具用项目自带的 [package-lock.json](agent-harness/cli_anything/papercard/resources/package-lock.json) 安装在独立目录。已有兼容环境时，可以在初始化项目时加 `--node-root 路径`。

### 2. 选定方法图并导入

把下面的编号、版本和图像序号换成你的论文信息。`--figure-index 2` 取上一步 `figures` 列表中的第二张图片。一个 Figure 可能包含多张图，选图时请对照 `caption` 和 `url`。

```bash
cli-anything-papercard -p ./cards paper add ./paper.html --id 2607.15275 --version v1 --figure-index 2
cli-anything-papercard -p ./cards paper list
cli-anything-papercard -p ./cards --json --dry-run run
```

也可以换下面任一种来源。每篇论文只需执行一次 `paper add`。

| 手头有什么 | 如何导入 |
| --- | --- |
| arXiv 编号、arXiv 或 alphaXiv 链接 | 把 `./paper.html` 换成编号或链接，省略 `--id`。CLI 会下载对应版本的 arXiv HTML。可用 `--figure ./method.png` 指定已保存的原图 |
| 本地 HTML 和单独保存的图 | 用 `--figure ./method.png` 或原图 URL 代替 `--figure-index`。程序会把位图转为 PNG，保留整幅图 |
| TXT 或 Markdown | 指定 `--id` 和 `--figure`。可用 `--name` 补充题名、`--tag` 标记论文方向 |
| PDF | 先用随仓库提供的 [prepare_paper.py](agent-harness/cli_anything/papercard/resources/nature-paper-card/scripts/prepare_paper.py) 等工具提取正文，核对文本并另存原图，再按文本方式导入 |

要复现指定版本，建议直接提供带版本的编号，例如 `2607.15275v1`。`--version` 可以指定卡片上显示的版本。省略时，程序依次检查编号、下载后的论文地址和正文。没有明确依据时卡片显示「版本未知」。

在 `cards/sources/编号/` 可以核对正文 `paper.txt`、原图 `figure.png`、图注 `figure.json` 和证据清单 `inventory.json`。HTML 表格里的单元格会按行保留在 `table_rows`，便于对照表头、单位和基线。图片里的数值仍要看原图。

### 3. 生成、审计、导出

预演里的 `call` 表示需要模型生成，`reuse` 表示已有匹配结果。生成通过 Messages API 调用 `claude-sonnet-5-5`，提交论文正文、图注和证据清单。原图文件留在本地，导出时再嵌入卡片。

使用你有权访问的模型服务，在私密环境里配置 `PAPERCARD_SJK_BASE_URL` 和 `PAPERCARD_SJK_API_KEY`。如果需要备用渠道，再配置对应的 `PAPERCARD_SJC_*` 变量。[渠道和凭据说明](agent-harness/cli_anything/papercard/README.md#model-credentials)

已有符合[格式约定](agent-harness/cli_anything/papercard/resources/prompt.md)的模型结果时，先运行 `cli-anything-papercard -p ./cards response import 2607.15275 ./response.json`，再预演确认 `reuse`。确认所有待生成的论文都允许上传并接受相应费用后执行下面的命令。

```bash
cli-anything-papercard -p ./cards run
```

打开 **`cards/output/论文卡片.html`** 即可阅读。继续添加其他论文，再执行 `run`，原有的有效文案会被复用。如果输入或提示词变了，先检查差异，再决定是否用 `generate --id 编号 --force` 重新付费生成。

```text
cards/
├── project.json             论文目录、版本、配置和变更历史
├── sources/                 原始材料、方法图与证据清单
├── responses/               逐篇文案和来源记录
├── audits/                  逐篇结构与出处审计报告
└── output/
    ├── 论文卡片.html         可单独分享的离线页面
    ├── inline.html          沿用宿主主题的页面
    ├── 论文卡片.md           合并的 Markdown
    ├── cards/               每篇一份 Markdown
    └── provenance.json      本次构建使用的文案来源
```

单独分享 HTML 后，点方法图仍可离线放大。原图来自网络时，图下的「论文原图」会链接到原始地址。分享 Markdown 时请一起带上 `output/` 下的 PNG，保留相对路径。结构审计通过后，仍请对照原文检查实验条件、数字和解释。

## 常用操作

全局参数 `-p`、`--json`、`--dry-run` 放在子命令前。运行 `cli-anything-papercard repl` 可进入交互模式。

| 工作 | 命令 |
| --- | --- |
| 查看项目、配置渠道或撤销目录变动 | `project status`、`project channels SJK SJC`、`project undo`、`project redo` |
| 查看和移除目录项，保留磁盘文件 | `paper list`、`paper remove 编号` |
| 分步生成、审计和构建 | `generate --id 编号`、`audit`、`build` |
| 检查构建环境 | `doctor`、`backend install` |
| 检查桌面和手机排版 | `preview recipes`、`preview capture --width 390 --dark`、`preview latest`，需要 Chromium |

想逐条核对自己的批注，可以用 `source check` 或打开附带的[离线练习页](examples/Review.html)。[批注格式和用法](docs/review.md)

[CLI 源码](agent-harness/cli_anything/papercard/) · [模型写作要求](agent-harness/cli_anything/papercard/resources/prompt.md) · [审计器](agent-harness/cli_anything/papercard/resources/nature-paper-card/) · [MIT](LICENSE) · [第三方许可](THIRD_PARTY_NOTICES.md)
