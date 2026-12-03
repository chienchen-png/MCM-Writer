---
name: mcm-figures
description: 按数据结构与论证目标选图，生成科研数据图与示意图，编写绘图清单、编辑 SVG、原生组图或 Draw.io 组装并检查。
---

先遵循 references/协作路由.md 的统一交接合同，再按请求选择设计、制图、编辑原件、组图或导出。先读 assets/gallery.md，并检查项目资源/figures、examples 的覆盖。示意图选母版，定量数据图按变量和必要比较关系选型；空间截面使用统一坐标投影。默认白底，版式、色彩与前章一致。

逻辑图查 assets/logic/catalog.json，科学示意沿用 assets/figures。数据图先读 references/数据图选型.md，再用 scripts/plot_data.py list 或 recommend 按目标、变量类型与数量、分组和数据结构查索引。show ID 核对输入合同并查看本版参数化预览，必要时再看原配方变体。65 条索引中只有带 engine 的 35 类可执行，其他是保留的选型思路。数据的科学角色优先于 CSV 列数。

正式生成使用 plot_data.py render --spec 本场配置.json，配置 data.path 与 columns 或明确的 values，按 assets/plots/schemas/input-contract.md 接入。模式缺省 formal，示例 mode=demo 带合成水印。缺文件、缺字段或缺 SHAP/重抽样证据时交待补项，不拿演示数据补齐。结果与图形方法分开核对。来源源码和规范作为存档保留，复制到本场后修改，不在插件缓存中执行旧配方的 main。

图库中标为历史空间草图的条目用于构图参考。精确透视、切面相交和相切问题选择参数化几何源码；径向传热和收缩映射优先参考本队论文图4-1、图7-1的成图。

需求单沿用“总体约定、分组栏目、逐栏参数、数据来源、交付规格、验收要点”。需要比较主副图时参考实战图6-1和6-2。优先选择 SVG；标出单位、图例、关键端点及精度。局部编辑保留单图和原文件名。

组图先读 references/科研组图.md。机器学习组图先按该文档的选型表查 D8.7、D8.8、D6.7 与科研图5-4第二版，核对原版预览和参数化预览的差异。同型分面、共享坐标或色阶使用 plot_data.py 的 panels 原生组合；独立 SVG 或需手动微调用 scripts/compose_figure.py。九套版式位于 assets/layouts/index.md。共享元素须语义一致，不能机械删除不同物理量的单位或图例。Draw.io 面板短标题单独可改，已有组图仅更新指定面板。输入 SVG、组图、论文尺寸预览依次检查：非空、单位完整、短标题、数学符号、裁剪、遮挡与透视。仅插入时使用临时预览，不把导出件放进交付目录。无法渲染则记录待验。

scripts/inspect_svg.py 图件.svg --expect "h" 可核对指定标注、原始 TeX 命令和未变换文本的视口越界。生成新组图时自动选择输出目录所属项目的版式覆盖，也可用 --project 指定赛题根或 --template 指定已编辑的单页母版。整套模板可用 workspace.py resource PATH --key layouts 复制。

包根为本 SKILL.md 所在目录的上两级。资源与脚本路径均相对包根；比赛路径取自用户当前工作区。
