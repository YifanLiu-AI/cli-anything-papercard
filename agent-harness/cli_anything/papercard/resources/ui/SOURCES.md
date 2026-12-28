# 本次复用来源

A：plannotator/effective-html 的 html、design-artifact、documents-and-presentations 规则，结合本机 frontend-design。
B：nicobailon/visual-explainer 0.15.0 的原生 kit 和 paper/instrument register；遵循用户 SVG 禁令，只使用排版、原图和可探索的内容。
C：Anthropic web-artifacts-builder 的 React + Tailwind + shadcn/ui 单文件方案；实际复用本机 shadcn 官方 new-york-v4 组件和 Typeset。为共用 OpenUI 运行时，统一 React 19 并使用 esbuild 打包，未冒称运行官方 Parcel 脚本。
D：Open Intelligent UI 官方 Col/Row/Card/Title/Text/Caption/Select/SegmentedControl 组件，使用 @openuidev/react-lang 真正解析并执行 OpenUI Lang；未接入远程模型，没有 API 密钥。

共同：保留 T3 原生透明容器与主题变量；不改变 T3 或 Codex 设置；历史信息仅作展示。

PaperCard 的本地适配保留 shadcn 的组件结构与 Typeset 排版。表格滚动区使用键盘焦点和对应的区域名称，引文沿用主题的整块背景。
