# 复现论文导入、审计和导出

[返回首页](../README.md) · [命令入口](../agent-harness/cli_anything/papercard/papercard_cli.py) · [自动检查](../.github/workflows/review.yml)

## 建立测试环境

在 macOS 或 Linux 的仓库根目录执行。Python 包版本取自 [requirements.lock](../requirements.lock)，构建用的 Node 依赖另有 [package-lock.json](../agent-harness/cli_anything/papercard/resources/package-lock.json)。首次安装需要网络。

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.lock
uv pip install --python .venv/bin/python --no-deps -e ./agent-harness
export PATH="$PWD/.venv/bin:$PATH"
cli-anything-papercard --help
```

## 检查核心流程

以下命令不调用模型，不启动浏览器。输入为测试临时目录内生成的合成材料。

```bash
CLI_ANYTHING_FORCE_INSTALLED=1 python -m pytest -q agent-harness/cli_anything/papercard/tests -k 'not actual_backend'
```

[来源和导出测试](../agent-harness/cli_anything/papercard/tests/test_sources.py)会读取仓库中的真实提示词和审计器。只运行这一组时，可用 `python -m pytest -v agent-harness/cli_anything/papercard/tests/test_sources.py`。

1. 预演带版本的论文链接，检查下载地址保留原始版本号。用模拟的下载结果验证最终地址、正文和未知版本的处理，全程无需联网。
2. 在两个目录放同名图片，检查按序号和路径导入时都能选中 `<base href>` 指定的原图并保留图注。对照 `inventory.json` 与模型请求中的章节、图注、表格和公式。表格保留原始单元格顺序，合并单元格仍需对照原表。
3. 导入一份合成的 16 节回复，观察生成计划由 `call` 变为 `reuse`。执行原装审计器并组装 Markdown，核对方法图位置与文件路径。修改正文后，旧回复应停止复用。

## 检查实际渲染和预览

导出卡片需要 Node.js 和 npm。截图预览另需 Chromium。使用空目录创建测试项目，安装锁定的构建依赖。若已有兼容的 Node 依赖目录，直接把 `PAPERCARD_TEST_NODE_ROOT` 指向该目录即可。

```bash
work="$(mktemp -d)"
export PAPERCARD_TEST_NODE_ROOT="$work/node"
cli-anything-papercard project init "$work/cards" --node-root "$PAPERCARD_TEST_NODE_ROOT"
cli-anything-papercard -p "$work/cards" backend install
cli-anything-papercard -p "$work/cards" doctor
```

仅检查离线 HTML、内联图片和 Markdown 输出时，运行 `python -m pytest -q agent-harness/cli_anything/papercard/tests/test_core.py::test_actual_backend_render`。CI 会用同一份合成文案执行这条命令。

设置 `PAPERCARD_BROWSER_EXECUTABLE` 指向现有 Chromium 可执行文件，或用当前虚拟环境的 `python -m playwright install chromium` 安装浏览器。然后运行集成测试。

```bash
CLI_ANYTHING_FORCE_INSTALLED=1 python -m pytest -v agent-harness/cli_anything/papercard/tests -k actual_backend
```

[集成测试](../agent-harness/cli_anything/papercard/tests/test_core.py) 导入合成文案，执行 `run`，检查离线 HTML 内的 PNG、局部强调、表格角色、728px 浅色与 390px 深色预览。需要模型生成真实文案时，请另按[首页](../README.md)配置模型渠道和授权材料。

## 检查离线链接和批注工具

```bash
python -B -m unittest discover -s tests -v
node --test tests/review.test.cjs tests/paper-links.test.mjs
```

这些测试核对批注规则、样例页面、论文版本链接和离线原图的 PNG 字节。更新样例的步骤见[批注说明](review.md)。
