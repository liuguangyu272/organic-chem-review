# 有机化学复习搭子 · Organic Chemistry Review

## 主动配图 · 1.6.1

讲解和追问默认先显示实际图片，再指图解释。内置 11 组例图可在没有 RDKit 时使用。普通 Chat 请把附件包添加到当前会话并明确要求读取包内 CHAT_START.md。[运行方法与限制](skills/organic-chem-review/references/inline-figures.md)

机理题默认显示连续电子弯箭总图，可切换带注释的分步图。合成题上排逆推、下排正向合成。支持离线放大、SVG 和 PNG 导出。[运行示例](skills/organic-chem-review/references/reaction-book.md)。安装时只选插件或独立技能其中一种，避免重复入口。

[English](README.en.md) · [下载技能包](https://github.com/liuguangyu272/organic-chem-review/releases/latest) · [技能规则](skills/organic-chem-review/SKILL.md)

面向本科生的有机化学 Agent Skill：**按 PPT 页序讲解，用代码生成结构式与分步机理，通过逐题问答和错题变式检验理解。** 默认中文，英文术语首次解释。

![代码生成的 SN2 电子转移图](examples/sn2.png)

图中结构与电子弯箭由程序生成，不是 AI 插画。机理核心复用了 [LaoZhong-Mihari/codex-organic-chem](https://github.com/LaoZhong-Mihari/codex-organic-chem) 的 MIT 许可模块；本项目增加复习流程、PPT 页序规则、结构生成脚本及可移植包装。[来源与边界](THIRD_PARTY_NOTICES.md)

## 能做什么

- **按课件复习**：标明当前页，必要前置知识就地补充，随后回到原页序；指出课件中的化学错误。
- **主动回忆**：一次一题，先作答后解析；提示逐级提供，区分结论正确与推理正确。
- **错题迁移**：围绕具体错误改变底物、溶剂、位阻或构象，检验是否真正理解。
- **结构生成**：SMILES → RDKit 校验 → SVG/PNG，保留电荷和已指定的立体信息。
- **显式分步机理**：根据已给出的中间体与原子映射，检查电子流、键级、电荷和守恒，再渲染弯箭。

## v1.5 · 总图与分步讲解

新增[离线图解工具](skills/organic-chem-review/references/study-view.md)，支持总图、分步图文、放大保存与自测。红色弯箭表示电子移动，青绿色用于条件和指定试剂。合成路线支持逐步标出副产物。

## v1.4 · 机理与合成路线

默认把分步机理图中的长说明移到每幅图下，保留电子弯箭与电荷。用 `--view teaching` 可展开图内标注。[合成路线工具](skills/organic-chem-review/references/synthesis-route.md) 按指定结构生成带条件的键线式路线。[图后讲解示例](skills/organic-chem-review/references/explain-reactions.md) 展示如何逐步解释电子流和试剂选择。

## 结构与机理标注

每轮分析新的分子或反应步骤时直接展示对应结构；机理图显示电子弯箭、短标签、相关孤对电子、形式电荷与必要的部分电荷。新增原子映射锚定的结构高亮和短标注；`--panel` 可只生成当前步骤，避免练习提前泄露后续答案。

仓库根目录的 `plugin.json` 与 `skills/` 提供原生插件源文件。插件目录能否安装、普通 Chat 能否加载配套脚本并执行，仍由具体账户与宿主能力决定；私人目录安装成功不能证明普通 Chat 已完成验收。附件入口是可选的会话方案。

![教学标注机理](examples/carbonyl-teaching.png)

## 普通 Chat：会话附件入口

从 [Release](https://github.com/liuguangyu272/organic-chem-review/releases/latest) 下载 **`CHAT_START.md` 和 `organic-chem-review-chat-v1.6.1.zip`**，与 PPT 一起上传到普通 Chat，发送：

```text
按 CHAT_START.md 开始，从我指定的 PPT 页开始。
先确认本次会话实际能否运行结构工具；讲一个知识点后只问一道题，等我回复。
```

启动文件本身包含页序、问答和纠错约定；ZIP 提供完整规则与脚本。能执行 Python 时，应读取、解压并运行启动检查，再生成结构和机理；本次会话不能执行时，会明确告知限制，保留讲解/问答能力。附件不会替你开启平台权限，也不等于安装进 ChatGPT 账户。ZIP 不受当前上传入口支持时，先使用独立启动文件并按工具实际能力处理。

这不是要求你切换 Work：**Chat 与 Work 共用教学流程，化学工具依据各自当次环境检查。** 当前发布验证了附件解压后脚本可运行、缺依赖时正确报缺项；尚未在用户的真实普通 Chat 会话中完成端到端验收。[启动文件](chat/CHAT_START.md) · [会话检查约定](skills/organic-chem-review/references/session-start.md)

## Work / 原生技能安装

通过 [Skills CLI](https://github.com/vercel-labs/skills) 安装；需要 Node.js 22.20 或更新版本：

```bash
npx skills add liuguangyu272/organic-chem-review --skill organic-chem-review
```

选择目标助手。默认安装到当前项目；加 `-g` 可安装为本机个人技能。也可下载 Release 中的 ZIP，把完整的 `organic-chem-review` 文件夹放到对应目录：

| 环境 | 常见安装目录 |
| --- | --- |
| Codex / 支持本地技能的 ChatGPT 桌面端 | `~/.agents/skills/` |
| Cursor | `~/.agents/skills/` 或 `~/.cursor/skills/` |
| Claude Code | `~/.claude/skills/` |

保留 `references`、`scripts`、`assets` 等配套文件，不要只复制 `SKILL.md`。网页和云端会话不会因此自动获得本机技能或执行环境；入口和运行权限以所在产品为准。原生点击卡片可用性取决于客户端，不支持时采用逐题对话。

## 开始复习

上传自己的 PPT 或按页导出的 PDF，调用已安装的技能：

```text
使用 organic-chem-review，从第 8 页开始，按 PPT 原顺序复习。
结构式和机理图优先通过代码生成。
每次一个知识点，再出一道题，先不要给答案。
```

也可以直接说：“比较 SN1 和 SN2，先解释我错在哪里，再出一道条件变化题。”课件与作答留在你所用助手的会话中，本项目不提供数据收集服务器。

首次在新工具环境开始时运行 `scripts/session_probe.py`，实际生成一张结构图并保存 `session-check.json`，不以“技能已安装”替代本次会话检查。默认一次只讲当前页的一个知识点，再问一道题并等待；只有用户明确要求时才改为跨页长讲或批量测验。

## 运行化学工具

教学规则不要求你会写代码；结构和机理脚本需要可执行 Python 的环境。在仓库根目录创建独立环境：

```bash
python -m venv .venv
# Windows:
.venv\Scripts\python -m pip install -r skills/organic-chem-review/scripts/requirements.txt
# macOS / Linux:
.venv/bin/python -m pip install -r skills/organic-chem-review/scripts/requirements.txt
```

下面命令中的 `python` 请替换成上面虚拟环境的 Python：

```bash
python skills/organic-chem-review/scripts/render_structures.py --smiles "CC(=O)O" --label "A" --output work/acetic-acid
python skills/organic-chem-review/scripts/session_probe.py --output work/session-check
python skills/organic-chem-review/scripts/mechanism_tools.py --example sn2 --output work/sn2
python skills/organic-chem-review/scripts/mechanism_tools.py --example carbonyl_addition --output work/addition --png
```

机理输出包含 SVG、规格、检查与逐步追踪记录，以及 CDXML 交换文件；`--png` 可选，需要本地 Edge/Chrome/Chromium。没有浏览器也能生成 SVG。编写新机理前阅读[工具工作流](skills/organic-chem-review/references/mechanism-workflow.md)。

![两步羰基加成与质子化](examples/carbonyl-addition.png)

## 验证与限制

已在 Windows、Python 3.14、RDKit 2026.09.2 下检查：

- 芳香环、电荷、R/S、E/Z、未指定构型及非法价态输入。
- 5 类教学机理示例：SN2、质子转移、羰基加成后质子化、E2、成对均裂。
- 7 类错误机理被拦截，以及规格、追踪记录与摘要的往返一致性。
- SN2 与两步羰基加成生成的 PNG 已目视检查。
- v1.1 增加真实启动检查、缺依赖报告、Chat 附件解压后的独立运行检查。脚本检查不能代替模型是否在实际聊天中遵守教学约定的验收。

运行可复现的软件检查：

```bash
python -m unittest discover -s tests -v
python scripts/build_release.py
```

这不是通用机理发现引擎。中间体与条件仍需正确提供；通过检查只代表支持范围内的电子记账与布局一致，不证明该路径在实验中真实发生。当前机理画布对部分立体/同位素表达会拒绝输出；普通二维立体结构可由独立结构脚本展示。CDXML 尚未验证在 ChemDraw 中的完整往返编辑。

PPT 按页教学和长期学习效果尚无独立用户研究；不宣称提升成绩的统计结论，也不默认跨聊天保存学习记录。

## 反馈与贡献

欢迎提交可复现的错图、错误机理判定、匿名化教学案例和安装问题。请附输入、预期结果、实际结果及 Python/RDKit 版本；先移除个人信息和无权公开的课件内容。改动机理代码时，请保留上游许可与来源。

原创部分采用 [MIT](LICENSE) 许可；上游模块的许可和提交记录见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
