# Paper Card backend and CLI

目标源：outputs/robot-paper-cards-20261119 已获认可的 Sonnet 文案与 React/shadcn 紧凑模板。

后端：纯 Anthropic Messages 协议调用 SJK/SJC；nature-paper-card 原装审计器；既有 React/shadcn、Typeset、esbuild、Tailwind 的真实构建；Playwright/Chromium 真正渲染检查与截图。CLI 不代写论文文案，不模拟模型或渲染。

项目状态：project.json 保存纸张身份与相对语料路径、渠道名、Sonnet模型与Node依赖根；sources 保存原始HTML/文本/原图/结构清单；responses 保存原样模型JSON和脱敏meta；output 保存HTML/Markdown/报告。文件锁串行化项目操作，状态写入原子替换，修订历史只用于撤销目录/配置选择，不删除已生成文件、不撤销已发生模型费用。

命令：project init/status/undo/redo；paper add/list/remove；response import；generate；audit；build；run；doctor；backend install；preview recipes/capture/latest；repl。init --from 导入旧六篇，复制成独立项目，原件保持固定。generate 默认跳过仍匹配输入和提示词的成功响应；force才重发。dry-run 不写入、不请求。失败只按显式SJK/SJC列表各一次，不换其他模型或代理。

包装冻结模板与nature-paper-card规则、原装审计脚本及许可，Node依赖通过已锁package-lock安装，现有依赖目录可复用。首次联网收集需明确 paper add；HTML主图必须人工显式选择路径/图编号，禁止自动猜测科研图。没有输入图则阻止生成和构建。
