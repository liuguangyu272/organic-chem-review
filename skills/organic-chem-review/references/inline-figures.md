# 主动配图流程

## 先确定本轮要展示的图

问题即使只有“Reformatsky 反应”也选典型底物并配图。先核对用户是否指定了底物、立体化学、介质和题目阶段。只要题干图时绝不调出含答案的预绘图。具体机理、合成题仍按 reaction-book.md 生成双视图或双排路线。比较、命名等直接调用结构脚本。下列命令从技能根目录执行，输出目录换成本轮新目录。

    python scripts/render_structures.py --smiles "Oc1ccccc1" --smiles "[O-]c1ccccc1" --columns 2 --output work/phenol
    python scripts/reaction_book.py --input assets/reaction-book.json --output work/book.html

使用实际题目的结构和规格。图后指明具体位置、电子去向和原因。追问“哪个碳”就贴回相应结构并指出位置，必要时用结构脚本的原子标注或高亮。

## 环境受限时保留图

- 先检查实际可用的 Python 环境。某解释器没有 RDKit 时，优先查可用环境与本地配图，允许时按 tool-runtime.md 在隔离环境补依赖。不要仅凭一次导入失败就结束绘图。
- assets/figures/index.json 逐条列出预绘图的底物和条件。可直接读取同名 PNG，有分步图时文件名追加 -steps。下列命令只用 Python 标准库，输出图片路径。说明这是内置示例，不声称本轮重新计算。

      python scripts/inline_figure.py --list
      python scripts/inline_figure.py --example reformatsky --output work/example

- 只有 Pillow 而没有合适化学工具时，可提供简明的反应过程示意图。每行是左式、条件、右式三个短 ASCII 字符串。将 [["CH3COOEt + OH-","H2O","CH3COO- + EtOH"]] 存入 scheme.json，运行 python scripts/inline_figure.py --scheme scheme.json --output work/example。明确这是缩写式示意，不是经校验的电子机理。不要把不明底物、错误价态或未经核实的箭头画上去。
- 无 Python 时，先查能否直接展示已有 PNG、匹配的题图局部或使用会话中的其他绘图工具。适合用示意图讲的空间关系、轨道或趋势，可用可用的图像工具生成并目检。化学键、楔线、价态和电子箭头不可靠的图不能展示为答案。不要因某个工具不支持金属步骤而省略其他可画的结构。

## 交付

用当前宿主支持的图片展示方式插入正文。普通 Chat 的 Python 环境可直接 display(Image.open(path))，在支持附件嵌图的聊天中也可使用实际生成的附件地址。Codex 使用本轮可访问的绝对图片路径。每张图片紧接解释，离线网页作为附加材料。不要把本机路径发给另一台设备，不要用代码块冒充渲染结果。无图片输出能力时明确指出具体受限环节。
