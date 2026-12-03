# MCM Writer · 数学建模论文协作助手

> 从建模思路到论文成稿，让团队积累的写作方法、科研图件和交接规范在桌面智能体中继续复用。
>
> **1 个统一入口 · 5 个协作模块 · A/B/C 题写作范式 · 中文 LaTeX 模板 · 40 份 Draw.io 母版 · 35 类数据图入口**

<p align="center">
  <img src="plugins/mcm-writer/assets/branding/cover.png" alt="MCM Writer 数学建模与论文写作插件封面" width="33%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-0.2.0-155A5A" alt="Version 0.2.0">
  <img src="https://img.shields.io/badge/edition-DeepSeek_Harness_Desktop-155A5A" alt="DeepSeek Harness Desktop edition">
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/LaTeX-XeLaTeX-BB573E" alt="XeLaTeX">
</p>

[一、项目定位](#一项目定位) · [二、统一协作架构](#二统一协作架构) · [三、论文写作与精修](#三论文写作与精修) · [四、科研绘图与组图](#四科研绘图与组图) · [五、排版与最终交付](#五排版与最终交付) · [九、快速开始](#九快速开始)

## 一、项目定位

**MCM Writer 是面向数学建模团队的论文协作助手。** 建模手提供模型和符号，编程手提供程序与结果，写作手借助同一助手将这些材料组织成有推导、有证据、有图表的论文，并持续完成审阅、修订、排版和交付。用户只需描述本轮任务，助手按需衔接内部模块。

这套工作方法积累自团队参加美赛、国赛、校赛及多轮训练赛的实践，经过实际使用、赛后复盘和队内复用。原 VS Code/Copilot 工程中逐步打磨的技能、模板、图件与操作规范现按三个桌面端分别交付，每个目录都包含完整产品，无需下载其他目录。当前预置写作流程重点面向国赛 A/B 题，并保留 C 题写作参考。

**当前目录为 DeepSeek Harness 桌面版。** 将完整套件部署到所选项目的 `.agents/skills/mcm-writer`，通过 AGENTS.md 衔接同一助手和五个内部模块。它是 Skills 资源套件，不安装新的运行时插件。本产品只验收桌面客户端，不将 Codex、CodeBuddy 或 DSH CLI 作为用户安装前提。三端的桌面界面加载与会话验收状态见[适配与验收](docs/桌面端适配与验收.md)。

多轮实战中，团队反复处理过公式与代码不一致、章节修订超出范围、图表分析重复、空间图透视失真、SVG 标注裁剪、组图排版和附录编号等问题。这些经验已经落实到本版的任务规则、辅助脚本、可编辑资源和回归案例中。

### 1.1 核心特点

| 特点 | 落在什么地方 |
|---|---|
| **题目、模型、程序、论文相互对照** | 写作和审计前读取本问材料，核对目标、方程、符号、结果与结论，给出问题所在的具体文件位置 |
| **任务按需进入，团队分工衔接** | 可从审计第三问、润色摘要、修改单图等任意任务开始，向建模手和编程手交付明确的补算与绘图需求 |
| **已有论文可以精确修订** | 保留当前正稿，对指定段落和字段修改，核对范围外文字、公式、数字、引用及队员手动标点 |
| **图件有源文件、有成图、有数据接口** | 40 份 Draw.io 母版、35 类参数化数据图、九套组图版式、本队及科研论文案例随包提供，保留原配方与变体 |
| **写作规则来自章节实践** | 首次建模给出必要推导，后续引用已有公式，表格交代数值，图片解释趋势、分布和机制 |
| **插件与比赛资料分开管理** | 安装资源从插件包读取，赛题资料留在用户工作目录；已有范文、图库和 LaTeX 工程可挂接复用 |

## 二、统一协作架构

五个模块共同组成一个 MCM Writer 助手，共用写作规则、资源库、当前正稿与项目状态。统一入口先定位材料，再进入本轮需要的模块；模块间交接来源、符号、结果和待补项，不要求用户逐一调用。完整规则见[统一入口](plugins/mcm-writer/SKILL.md)和[协作路由](plugins/mcm-writer/references/协作路由.md)。

```mermaid
flowchart LR
    U[本轮任务] --> E[MCM Writer 统一入口]
    E --> P[环境与项目]
    E --> M[模型审计]
    E --> W[写作精修]
    E --> F[科研图件]
    E --> D[排版交付]
    M -. 已确认结论 .-> W
    F -. 成图与引用 .-> W
    W -. 当前正稿 .-> D
    S[(同一项目的原文、模型、结果和资源)] --- E
```

入口按本轮目标选择模块，箭头表示必要时的材料交接，不是要求每次依次执行全部步骤。

| 模块 | 内部模块 | 主要工作 | 典型交付 |
|---|---|---|---|
| **环境检查与项目部署** | [`mcm-project`](plugins/mcm-writer/modules/mcm-project/SKILL.md) | 检查环境与服务，部署或接管比赛目录，按清单迁移资料，续接项目与定位正稿 | 环境报告、中文比赛目录、资料迁移记录与正稿路径 |
| **模型与结果审计** | [`mcm-model-review`](plugins/mcm-writer/modules/mcm-model-review/SKILL.md) | 对照题目、模型、代码和结果，检查物理边界、目标约束、终止判据、检验与灵敏度需求 | 有出处的审计意见、计算与验证需求清单 |
| **论文写作与精修** | [`mcm-paper`](plugins/mcm-writer/modules/mcm-paper/SKILL.md) | 大纲与分章写作，摘要、假设及总结，范文学习，字段级修订，图表互补分析 | 指定章节正稿、精确修订与待补项 |
| **科研图件与组图** | [`mcm-figures`](plugins/mcm-writer/modules/mcm-figures/SKILL.md) | 图型选用、绘图需求、母版复用、SVG 编辑、Draw.io 组图和视觉检查 | 绘图需求单、独立图件、可编辑组图 |
| **排版与最终交付** | [`mcm-delivery`](plugins/mcm-writer/modules/mcm-delivery/SKILL.md) | LaTeX 转写、编译诊断、图表引用与文献核查、附录编号、提交材料索引 | LaTeX 正稿、PDF、诊断与提交清单 |


### 2.1 统一入口与四层工程支撑

```text
入口层   SKILL.md      同一助手的任务识别与协作入口
任务层   modules/     五个内部能力模块，按本轮交付目标读取
规则层   references/   写作规范、图形选型、审计与团队交接约定
资源层   assets/       母版、论文实图、组图版式、风格模板、LaTeX 源文件
执行层   scripts/      项目初始化、资源定位、SVG 检查、组图、修订比对、编译
```

比赛侧的 `.mcm/project.json` 保存题号、正稿与资源定位信息。公式与数值从团队的原始材料读取。队伍修改过的本场资源优先于插件预置资源，新的比赛可以继续复用团队自己的写作与绘图习惯。

## 三、论文写作与精修

论文写作由 `mcm-paper` 负责。它读取赛题原文、建模稿和程序结果，结合题型模板与团队范文，完成大纲、分章正文、摘要和总结，并按队员意见继续修订。每一问围绕研究对象、模型建立、求解方法和结果分析展开，符号来自建模文档，数值与精度来自计算结果。

### 3.1 从团队材料到论文正文

| 写作环节 | 怎样组织内容 | 交付内容 |
|---|---|---|
| 梳理全文与多问关系 | 对照题干安排各问任务，交代基础模型与后续修正的继承关系 | 章节大纲、各问论点与图表安排 |
| 建立与求解模型 | 首次出现的模型给出必要推导，写清变量、方程、边界或约束，后续各问引用已有公式并说明变化 | 模型建立、数值方法或算法步骤 |
| 分析结果 | 从已确认的输出提取题目要求的结果，结合图表解释趋势、差异与机制 | 结果表、图注、引用及分析段落 |
| 检验与收尾 | 根据补充计算组织检验与灵敏度分析，再归纳适用范围、局限与结论 | 检验章节、总结讨论、全文摘要 |
| 按审阅意见精修 | 定位原段落和允许修改的字段，核对修改前后的公式、数字、引用与手动标点 | 指定位置的修订稿与待确认项 |

材料不足时，助手会整理给建模手或编程手的补充需求。团队确认后，写作继续沿用同一份正稿。

### 3.2 按题型调用写作范式

每类题型都有简明指南和原版详细模板。简明指南帮助确定本轮写法，详细模板可按标题、摘要、问题分析、建模求解、结果分析和评价等具体章节读取。

| 题型 | 写作重点 | 随包资料 |
|---|---|---|
| A 题 | 从物理对象与建模假设进入控制方程，交代边界、初值与参数，再解释多问递进和时空变化 | [简明指南](plugins/mcm-writer/assets/writing/A题.md) · [详细模板](plugins/mcm-writer/assets/writing/styles/A题.md) |
| B 题 | 明确决策变量、可行域和目标，说明求解步骤，用统一口径比较方案与约束满足情况 | [简明指南](plugins/mcm-writer/assets/writing/B题.md) · [详细模板](plugins/mcm-writer/assets/writing/styles/B题.md) |
| C 题 | 说明样本、变量和预处理，交代模型选择与评估，结合分组、关联和预测偏差解释结果 | [简明指南](plugins/mcm-writer/assets/writing/C题.md) · [详细模板](plugins/mcm-writer/assets/writing/styles/C题.md) |

专题资料还包括[标题](plugins/mcm-writer/assets/writing/标题.md)、[摘要](plugins/mcm-writer/assets/writing/摘要.md)、[总结与讨论](plugins/mcm-writer/assets/writing/总结与讨论部分.md)、[公式编号](plugins/mcm-writer/assets/writing/公式编号规范.md)和[原创写作示例](plugins/mcm-writer/assets/writing/写作示例.md)。摘要按各问的方法、关键结果与结论组织，全文完成后再核对其中的数字和结论。

### 3.3 学习范文与延续团队风格

[范文索引](plugins/mcm-writer/assets/writing/范文索引.md)整理了 A/B/C 题各三篇本地范文的章节学习重点。公开包附带提炼后的风格模板，使用者可挂接已有的 Markdown 或 PDF 范文库。助手按题型和章节回到原文，比较开头怎样聚焦问题、推导写到什么程度、证据放在哪里、结果与评价各占多少篇幅。

团队可以保留、编辑或替换预置模板。将选定资料复制到本场的 `项目资源/writing/` 后，助手优先采用本场版本，后续比赛也可继续复用。

### 3.4 图表引用与结果分析

表格报告精确数值、单位与精度，图片解释趋势、分布和机制。写作时先确定两者各自回答的问题，再安排引用与分析，使读者能从结果数值进一步读到规律。需要组图时，为整图保留总图注，并在相应段落引用各子图。

图片尚未交付时保留图注占位。编程手回传图件后，核对坐标、图例和子图含义，再据实际图形补写分析。已有论文的润色可精确到一个段落、一个图表引用或指定字段。

```text
请读取本问的建模文档、计算结果和当前正稿，参照 A 题详细模板组织结果分析。表格保留精确值，图片解释变化规律。仅修改我指定的段落，按原材料核对公式、符号、数据与图表编号。
```

[写作模块说明](plugins/mcm-writer/modules/mcm-paper/SKILL.md) · [团队交接规则](plugins/mcm-writer/references/交接.md)

## 四、科研绘图与组图

`mcm-figures` 根据论文要表达的关系与数据结构选图，既能给编程手编写绘图需求，也能复用母版、检查 SVG、组合多面板图，并将成图信息交给写作模块回填引用。绘图需求覆盖总体约定、分组栏目、逐栏参数、数据来源、交付规格和验收要点。

配色、字体和样式可复用 [mcmplot](plugins/mcm-writer/assets/mcmplot)，空间圆柱与截面可参考[参数化几何源码](plugins/mcm-writer/assets/geometry)。下列索引和示例对应随包资源。

### 4.1 流程图与模型示意图

40 份 Draw.io 母版涵盖 16 份通用示意图、12 份彩色逻辑图和 12 份对应的灰度图。下表每类选一张代表图，点击缩略图即可打开可编辑源件。

| 分类 | 索引与源件 |
|---|---|
| **架构与技术路线**<br>[<img src="plugins/mcm-writer/assets/previews/fig1-1.png" alt="四问模型递进关系" width="180">](plugins/mcm-writer/assets/examples/图1-1_四个问题的模型扩展与递进关系.drawio) | [四问模型递进（论文实图）](plugins/mcm-writer/assets/examples/图1-1_四个问题的模型扩展与递进关系.drawio) · [技术路线](plugins/mcm-writer/assets/logic/color/L2.3_技术路线图.drawio) · [模块架构](plugins/mcm-writer/assets/figures/modular-expansion-architecture.drawio) |
| **关系与分类**<br>[<img src="plugins/mcm-writer/assets/logic/previews/color/L4.1_逻辑树.png" alt="逻辑树" width="180">](plugins/mcm-writer/assets/logic/color/L4.1_逻辑树.drawio) | [逻辑树](plugins/mcm-writer/assets/logic/color/L4.1_逻辑树.drawio) · [概念关系](plugins/mcm-writer/assets/logic/color/L3.1_概念关系图.drawio) · [矩阵分类](plugins/mcm-writer/assets/logic/color/L4.2_矩阵分类.drawio) |
| **决策与状态转移**<br>[<img src="plugins/mcm-writer/assets/previews/dynamic-programming-state-network.png" alt="动态规划状态网络" width="180">](plugins/mcm-writer/assets/figures/dynamic-programming-state-network.drawio) | [动态规划状态网络](plugins/mcm-writer/assets/figures/dynamic-programming-state-network.drawio) · [抽样决策](plugins/mcm-writer/assets/figures/sequential-sampling-decision.drawio) · [装配与拆解回流](plugins/mcm-writer/assets/figures/assembly-disassembly-recycle.drawio) |
| **物理域与边界**<br>[<img src="plugins/mcm-writer/assets/previews/fig4-1.png" alt="圆柱传热模型与径向截面" width="180">](plugins/mcm-writer/assets/examples/图4-1_轴对称径向传热模型示意图.drawio) | [轴对称传热（论文实图）](plugins/mcm-writer/assets/examples/图4-1_轴对称径向传热模型示意图.drawio) · [计算域与边界](plugins/mcm-writer/assets/figures/pde-domain-boundaries.drawio) · [变半径域映射](plugins/mcm-writer/assets/figures/moving-boundary-mapping.drawio) |
| **力学与空间几何**<br>[<img src="plugins/mcm-writer/assets/previews/layered-optical-path.png" alt="分层介质光路" width="180">](plugins/mcm-writer/assets/figures/layered-optical-path.drawio) | [分层介质光路](plugins/mcm-writer/assets/figures/layered-optical-path.drawio) · [受力与力矩](plugins/mcm-writer/assets/figures/free-body-and-moment.drawio) · [投影与角度](plugins/mcm-writer/assets/figures/geometric-projection-angles.drawio) · [覆盖带截面](plugins/mcm-writer/assets/figures/survey-coverage-section.drawio) |
| **空间构图参考**<br>[<img src="plugins/mcm-writer/assets/previews/spatial-cone-section.png" alt="锥体截面草图" width="180">](plugins/mcm-writer/assets/figures/spatial-cone-section.drawio) | [锥体截面草图](plugins/mcm-writer/assets/figures/spatial-cone-section.drawio) · [轨迹与作用域草图](plugins/mcm-writer/assets/figures/spatial-trajectory-effective-zone.drawio) · [参数化圆柱截面（TikZ）](plugins/mcm-writer/assets/geometry/cylinder-section.tex) |

[浏览通用母版与论文实图](plugins/mcm-writer/assets/gallery.md) · [对照彩色与灰度母版](plugins/mcm-writer/assets/logic/gallery.md)

### 4.2 数据分析图

35 种参数化图型可接入本场数据。点击缩略图查看示例配置，其中双三角相关图链接到原始 Python 配方。参数化预览使用合成数据。

| 分类 | 主要输入与用途 |
|---|---|
| **时空场与数值建模**<br>[<img src="plugins/mcm-writer/assets/plots/generated/N2.png" alt="时空热图与等值线" width="180">](plugins/mcm-writer/assets/plots/examples/N2.json) | **时空热图与等值线**<br>用时间、空间位置和场值定位变化集中的区域。同类模板还可比较径向剖面、网格收敛性和参数灵敏度。 |
| **时序与事件响应**<br>[<img src="plugins/mcm-writer/assets/plots/generated/N1.png" alt="时序响应与区间带" width="180">](plugins/mcm-writer/assets/plots/examples/N1.json) | **时序响应与区间带**<br>用时间、响应值及可选区间比较演化过程。有明确事件时点时，可对照事件前后的分组趋势。 |
| **分布与联合关系**<br>[<img src="plugins/mcm-writer/assets/plots/generated/D2.4.png" alt="二维密度图" width="180">](plugins/mcm-writer/assets/plots/examples/D2.4.json) | **二维密度图**<br>用两个连续变量查看观测集中的区域，可选六边形计数或核密度。比较单个变量在各组的分布时，见[雨云图](plugins/mcm-writer/assets/plots/generated/D1.6.png)。 |
| **相关结构**<br>[<img src="plugins/mcm-writer/assets/plots/previews/D3.1_相关矩阵连线图_双三角.png" alt="双三角相关矩阵连线图" width="180">](plugins/mcm-writer/assets/plots/recipes/D3.1_双三角相关图.py) | **双三角相关矩阵连线图**<br>左下和右上三角分别呈现两组样本的变量相关性，连线表示与指定对象的关联。单组数据可参考[带显著性标记的相关矩阵](plugins/mcm-writer/assets/plots/previews/D3.4_相关系数图.png)或[科研论文图 4-1](plugins/mcm-writer/assets/research-examples/图4-1/图4-1_相关矩阵连线图.svg)。 |
| **效应与区间**<br>[<img src="plugins/mcm-writer/assets/plots/generated/D4.3.png" alt="火山图" width="180">](plugins/mcm-writer/assets/plots/examples/D4.3.json) | **火山图**<br>用效应量和 p 值筛选变化显著的条目。若要比较点估计及置信区间，可选森林图。 |
| **预测与诊断**<br>[<img src="plugins/mcm-writer/assets/plots/generated/D6.15.png" alt="拟合散点图" width="180">](plugins/mcm-writer/assets/plots/examples/D6.15.json) | **拟合散点图**<br>用成对的观测值和预测值检查系统性高估、低估及异常样本。 |
| **模型归因与特征依赖**<br>[<img src="plugins/mcm-writer/assets/plots/generated/D6.2.png" alt="特征重要性排序" width="180">](plugins/mcm-writer/assets/plots/examples/D6.2.json) | **特征重要性排序**<br>用已计算的重要性得分比较特征。若要解释贡献方向和样本间差异，见[SHAP 蜜蜂图](plugins/mcm-writer/assets/plots/generated/D6.1.png)及[归因总览与依赖图组图](plugins/mcm-writer/assets/research-examples/previews/图5-4/图5-4_第一版.png)。 |
| **主效应与交互**<br>[<img src="plugins/mcm-writer/assets/plots/generated/D6.5.png" alt="交互强度矩阵" width="180">](plugins/mcm-writer/assets/plots/examples/D6.5.json) | **交互强度矩阵**<br>用已计算的交互强度矩阵定位作用较强的特征对。有效应分解结果时可分别展示主效应与交互项。 |
| **构成与占比**<br>[<img src="plugins/mcm-writer/assets/plots/generated/D6.16.png" alt="环形占比图" width="180">](plugins/mcm-writer/assets/plots/examples/D6.16.json) | **环形占比图**<br>用属于同一总体的非负分量比较各部分所占比例。 |
| **地理与空间分布**<br>[<img src="plugins/mcm-writer/assets/plots/generated/D9.1.png" alt="区域面量图" width="180">](plugins/mcm-writer/assets/plots/examples/D9.1.json) | **区域面量图**<br>用区域边界和区域指标比较空间差异。点位观测或规则格网可选空间散点图或格网图。 |

[预览全部 35 种参数化图型](plugins/mcm-writer/assets/plots/overview.png) · [浏览全部 35 种图型及配方](plugins/mcm-writer/assets/plots/gallery.md) · [核对输入字段](plugins/mcm-writer/assets/plots/schemas/input-contract.md) · [查看科研论文案例](plugins/mcm-writer/assets/research-examples/index.md)

#### 4.2.1 机器学习组图实例

下列两套原版配方展示重要性、贡献分布和特征依赖的组合，预览使用演示数据。点击图片可查看原始 Python 配方，使用本场数据时可从对应配置接入。

<table>
  <tr>
    <td width="50%" valign="top"><strong>D8.7 归因总览与依赖图网格</strong><br><a href="plugins/mcm-writer/assets/plots/recipes/D8.7_主图加网格.py"><img src="plugins/mcm-writer/assets/plots/previews/D8.7_主图加网格.png" alt="重要性与 SHAP 分布总览，右侧六幅特征依赖图" width="100%"></a><br>主图叠加重要性与贡献分布，右侧六幅依赖图展开局部关系。<br><a href="plugins/mcm-writer/assets/plots/examples/D8.7.json">本场数据配置</a></td>
    <td width="50%" valign="top"><strong>D8.8 重要性、贡献分布与构成</strong><br><a href="plugins/mcm-writer/assets/plots/recipes/D8.8_三栏带侧色条.py"><img src="plugins/mcm-writer/assets/plots/previews/D8.8_三栏带侧色条.png" alt="特征重要性、SHAP 蜜蜂图与环形占比三联图" width="100%"></a><br>三栏依次回答特征有多重要、贡献向哪个方向分布，以及重要性如何构成。<br><a href="plugins/mcm-writer/assets/plots/examples/D8.8.json">本场数据配置</a></td>
  </tr>
</table>

#### 4.2.2 科研论文实图

SHAP 高密度热图组图来自本队科研论文的图 5-4 第二版。左侧在同一批样本上对齐模型输出、SHAP 贡献矩阵和重要性排序，右侧三幅依赖图展开主要特征的变化规律。

[![SHAP 高密度热图与三幅特征依赖图的四面板组图](plugins/mcm-writer/assets/research-examples/previews/图5-4第二版/图5-4_第二版.png)](plugins/mcm-writer/assets/research-examples/图5-4第二版/图5-4_第二版.drawio)

[可编辑组图与绘图源码](plugins/mcm-writer/assets/research-examples/index.md#图5-4第二版) · [热图数据配置](plugins/mcm-writer/assets/plots/examples/D6.3.json) · [模型性能诊断组图](plugins/mcm-writer/assets/plots/previews/D6.7_模型性能诊断面板.png)

#### 4.2.3 论文组图实例

下图取自团队论文。左侧时空场给出干燥过程的全貌，右侧两幅图分别回答水分沿半径如何分布、达到阈值的截面占比如何变化。

[![水分浓度场、径向剖面与达标截面占比的论文组图](plugins/mcm-writer/assets/previews/fig6-2.png)](plugins/mcm-writer/assets/examples/图6-2_水分浓度场时空演化径向剖面及达标截面占比.drawio)

[复用左主右双辅画布](plugins/mcm-writer/assets/layouts/main-side.drawio) · [浏览全部 9 套组图版式](plugins/mcm-writer/assets/layouts/index.md) · [查看 12 张建模论文实图](plugins/mcm-writer/assets/gallery.md#本队论文实图)

## 五、排版与最终交付

`mcm-delivery` 将已确认的正文转写为 LaTeX，检查公式、图表、文献与附录引用，再编译和核对 PDF。已有工程从团队指定的主文件接续，新建比赛可部署预置中文模板。

### 5.1 LaTeX 模板结构

默认模板采用 `ctexart` 与 XeLaTeX，提供中文字体、A4 页面和页边距设置，载入数学公式、三线表、图片与交叉引用所需宏包。模板源文件位于 [assets/latex](plugins/mcm-writer/assets/latex)，部署后的唯一编译入口为 `LaTeX正文/main.tex`。

```text
LaTeX正文/
├── main.tex              文档设置、题目、摘要、正文载入与附录
└── chapter/
    └── body.tex          问题重述、假设、符号、建模求解、检验与总结骨架
```

[main.tex](plugins/mcm-writer/assets/latex/main.tex)统一控制页面、宏包、公式按节编号和中文附录编号。`\input{chapter/body}` 载入[正文骨架](plugins/mcm-writer/assets/latex/chapter/body.tex)，后续各问可按赛题增加章节。团队也可以按现有习惯拆分章节文件，通过主文件统一编译。

模板已包含 `equation`、`label` 和 `eqref` 示例，附录节标题使用“附录A”“附录B”等形式。章节内容、图件路径和文献根据本场实际材料填入。

### 5.2 从正稿到 PDF

1. 定位当前正稿和实际主文件，逐段转写文字、公式、表格与图注。
2. 核对分式结构、公式编号、图表标签和文献引用，检查附录与实际支撑材料的对应关系。
3. 调用编译脚本完成两至四轮 XeLaTeX，按文献设置调用 Biber 或 BibTeX，定位日志中的错误和未解析引用。
4. 查看最终 PDF，检查版心、页数、图表可读性及编号，整理程序入口、输入输出和提交材料索引。

提交格式与 AI 使用要求依据本场赛事说明核对。模板与排版参数可按团队要求调整。

[排版交付模块](plugins/mcm-writer/modules/mcm-delivery/SKILL.md) · [编译脚本](plugins/mcm-writer/scripts/build_tex.py) · [编译诊断](plugins/mcm-writer/references/编译诊断.md)

## 六、环境检查与项目部署

`mcm-project` 负责环境检查与项目资料安排。首次使用先检查 Python、绘图库、中文字体、XeLaTeX、Draw.io 和套件资源，并结合当前任务说明缺项，桌面端的技能加载与 MCP 连接在客户端核实。

用户可选择直接在现有项目工作、原地登记管理，或在指定目录新建比赛工程。安装工具、部署模板和迁移资料按用户已确认的范围执行。需要复制资料时先展示来源与目标，团队已有的范文库、图库和 LaTeX 工程也可按路径挂接。

[项目模块说明](plugins/mcm-writer/modules/mcm-project/SKILL.md) · [环境与部署操作](plugins/mcm-writer/references/项目部署与环境.md)

## 七、模型与结果审计

`mcm-model-review` 对照赛题原文、建模文档、求解代码和结果，检查论文采用的模型与证据。A 题重点核对量纲、守恒、边界、初值和离散方法，B 题重点核对可行性、目标和方案比较口径。

每项意见标明材料位置与受影响的结论。需要补充计算时，整理收敛、对照、扰动或灵敏度分析的需求，再将已确认的结果交给写作与绘图模块。

[审计模块说明](plugins/mcm-writer/modules/mcm-model-review/SKILL.md) · [补算与绘图交接](plugins/mcm-writer/references/交接.md)
## 八、一场比赛怎样协作

| 阶段 | 团队提供 | 插件参与的工作 |
|---|---|---|
| 读题与规划 | 原文、附件、格式要求 | 梳理各问目标与递进关系，规划章节、图表和材料分工 |
| 建模与求解 | 方程、假设、代码、结果 | 对照四类材料审计，整理待确认项与补算需求 |
| 分章写作 | 已确认的建模稿与结果 | 沿用符号和数据，组织推导、求解与结果分析，缺图处用图注占位 |
| 绘图与回填 | 编程手回传的 SVG 和数据 | 检查轴、单位、裁剪与数学标注，合并组图，更新正文中的引用和分析 |
| 检验与讨论 | 收敛、对照、扰动等补充计算 | 形成检验与灵敏度章节，区分验证证据、结果规律和模型适用范围 |
| 精修与提交 | 队员审阅意见与当前正稿 | 按范围修改，核对公式图表引用，编译 PDF，整理附录与支撑材料 |

你可以只要求设计方案，也可以直接指定执行范围。常见任务包括先出绘图需求、仅插入 SVG、只改两个字段、只更新当前 LaTeX 正稿。收到新结果或新图件后，继续处理对应位置。

## 九、快速开始

### 9.1 选择你的桌面客户端

三个目录各自包含完整产品，进入对应目录或让桌面助手读取对应提示词即可，不需要切换 Git 分支。

| 桌面客户端 | 完整目录 | 入口形式 |
|---|---|---|
| Codex | `codex/` | 一个插件中的统一 MCM Writer 入口 |
| WorkBuddy | `workbuddy/` | 一个完整技能套件，部署至 .codebuddy/skills/mcm-writer |
| DeepSeek Harness | `deepseek-harness/` | 一个完整技能套件，部署至 .agents/skills/mcm-writer |

### 9.2 将对应提示词交给桌面助手

#### 9.2.1 Codex 桌面端

```text
请读取当前仓库的 codex 目录，为我部署 MCM Writer。只使用桌面端插件流程，不要求安装 Codex CLI。先说明下载位置和操作范围，缺少前置工具时先问我，等待答复后再处理。下载后在桌面端打开该目录，按 README 和官方桌面插件源说明完成安装，需要我操作界面时指出具体步骤。核对统一 mcm-writer 入口、五个内部模块和完整资源，安装状态以当前桌面端实际显示为准。
安装完成后由 MCM Writer 接续本轮任务。先检查环境，再问我是在当前项目工作并保持结构、不建管理状态，原地登记管理，还是在指定目标新建目录。等待确认后才安装依赖、部署模板或迁移资料，不把安装插件视为同意以上操作。
```

Codex 版保留 `codex/.agents/plugins/marketplace.json`。在桌面端打开 `codex/` 目录并重启客户端后，按官方说明在插件目录选择 `mcm-tools` 来源，安装 MCM Writer，再打开比赛工作区。菜单是否可用与实际加载需在本机核对，依据见 [OpenAI 桌面插件源说明](https://developers.openai.com/plugins/build/plugins)。

#### 9.2.2 WorkBuddy 桌面端

```text
请读取当前仓库的 workbuddy 目录，为当前工作区部署完整 MCM Writer 技能套件，不使用 Code CLI。先确认下载位置、比赛工作区和 Python，缺少前置工具时先问我。读取桌面部署说明，运行 install_desktop.py --project 工作区路径只读预览，告诉我套件目标目录以及 CODEBUDDY.md 中将新增的指令。等待我确认后再加 --apply，不覆盖已有规则或用户修改。
完成后核对当前桌面会话是否发现统一的 mcm-writer，再由它按需衔接五个内部模块。安装套件后先检查环境，再问我项目使用方式、依赖安装和资料迁移的范围，不自动登记管理或新建比赛。
```

#### 9.2.3 DeepSeek Harness 桌面端

```text
请读取当前仓库的 deepseek-harness 目录，为当前桌面工作区部署完整 MCM Writer 技能套件，不安装新的运行时插件或 CLI。先确认下载位置、工作区根和 Python，缺少前置工具时先问我。读取桌面部署说明，运行 install_desktop.py --project 工作区路径只读预览，说明 .agents/skills/mcm-writer 和 AGENTS.md 的变化。若工作区位于 Git 仓库子目录，请先确认实际技能发现根。等待我确认后再加 --apply，保留已有指令和修改。
完成后在当前桌面端核对 mcm-writer 是否加载。以同一个助手使用五个内部模块、当前正稿和来源文件。先检查环境，再询问依赖、目录和资料安排，等待答复后执行，不将 .agents 目录当作自动协作或授权机制。
```

完整部署步骤、升级冲突处理与桌面验收场景见[桌面端部署](docs/桌面端部署.md)。

### 9.3 一句话开赛，或接管已有工程

```text
在这里开始一场数学建模比赛，选 A 题，使用预置论文模板。
```

已有比赛资料时，可以直接说。

```text
接管当前赛题目录，继续使用我们现有的 LaTeX 正稿，先审计第三问。
```

首次开赛先确认项目使用方式和目标路径。可以直接使用当前结构，也可以选择原地登记或新建工程。确认登记后，插件记录题号、正稿与资料位置，重复进入时续接已有工程。采用预置模板的新建工程统一使用 `数学建模/LaTeX正文/main.tex`，模板采用 ctexart、Fandol 字体与 XeLaTeX，包含分章、公式编号和中文附录编号。

### 9.4 放入材料，开始本轮任务

| 团队材料 | 默认位置 | 用途 |
|---|---|---|
| 赛题原文、附件、当年格式要求 | `数学建模/赛题原文/` | 确定每问任务、输入、输出及提交规范 |
| 建模文档 | `数学建模/建模思路/` | 确定假设、方程、符号与求解思路 |
| 程序、结果表、计算说明 | `数学建模/编程计算结果/` | 作为结果写作与图表分析的数据来源 |
| 章节草稿、队员修改意见 | `数学建模/论文草稿/分章节/` | 分章写作、审阅与定点修订 |
| 独立 SVG、组图、示意图 | `数学建模/论文草稿/图表/` | 图件检查、可编辑组版和论文回填 |

## 十、常用指令

| 你想做什么 | 可以直接这样说 |
|---|---|
| 对照模型与计算审计 | 对照题目、第二问建模文档和程序结果，列出方程、符号、边界与结论中的问题 |
| 向编程手交接补算 | 为模型检验与灵敏度分析写一份执行清单，逐项给出工况、变量、输出表列和绘图需求 |
| 规划正文 | 参照我们挂接的范文，设计第三问章节结构，先给方案 |
| 撰写章节 | 按已确认的第三问模型和计算结果写正文，沿用符号，缺图处用图注占位 |
| 精简摘要 | 阅读当前正文与摘要模板，精简各问方法和结果，补充最后一段 |
| 精确修订 | 只改这两处终止条件表述，保留原公式、结果和我手动添加的冒号 |
| 复用模型示意图 | 参考图库中的径向传热与移动边界图，设计本题示意图，保持全文配色一致 |
| 按数据选图 | 先看这份 CSV 的变量含义、数量、分组与结果口径，再从数据图库选适合支撑本段结论的图型 |
| 用真实数据出图 | 采用森林图，读取我们提供的点估计和区间，不重新估计统计量，保留本场输入配置和生成记录 |
| 原生组图 | 这三个时空场使用同一物理量、单位与色阶，请用 Python 原生组合，再在最终论文宽度下检查 |
| 制定绘图需求 | 给图 6-2 设计三幅子图，按六段式给编程手列要求，图片分析与表格分析互补 |
| 合并 SVG | 将这三份 SVG 放入左主右双辅版式，子图短标题仿照前文，仅插入，不导出 |
| 修改原图 | 只把图 6-1c 的横轴标题移近坐标轴，直接修改原 SVG，保留独立文件 |
| 接收成图后回填 | 检查编程手回传的图片，再更新本章图注、引用和分析表述 |
| 编译与提交 | 从当前 LaTeX 正稿编译 PDF，核对文献引用、中文附录编号和提交材料 |

<details>
<summary><b>脚本调用与自有资源挂接</b></summary>

日常使用直接向当前桌面助手描述任务即可。需要手动调用脚本时，将 `/安装包路径` 换成实际安装包根目录，比赛路径换成自己的目录。

```sh
python "/安装包路径/scripts/workspace.py" init "." --track A
python "/安装包路径/scripts/workspace.py" doctor "./数学建模" --tex-smoke --save
python "/安装包路径/scripts/workspace.py" import "./数学建模" --manifest "资料映射.json"
python "/安装包路径/scripts/workspace.py" import "./数学建模" --manifest "资料映射.json" --apply
python "/安装包路径/scripts/workspace.py" resource "./数学建模" --key "writing/A题.md"
python "/安装包路径/scripts/workspace.py" resource "./数学建模" --key "layouts/main-side.drawio"
python "/安装包路径/scripts/workspace.py" library "./数学建模" --kind 范文 --source "/本地路径/范文存档"
python "/安装包路径/scripts/workspace.py" library "./数学建模" --kind 风格 --source "/本地路径/范文模板"
python "/安装包路径/scripts/workspace.py" adopt "/本地路径/已有赛题"
python "/安装包路径/scripts/workspace.py" bind "/本地路径/已有赛题" Q3 --current "论文草稿/分章节/06_问题三模型的建立与求解.md"
python "/安装包路径/scripts/build_tex.py" "./数学建模/LaTeX正文/main.tex"
```

</details>

## 十一、目录结构

安装包保存通用能力，比赛目录保存本场材料。

```text
插件包 mcm-writer/
  SKILL.md                     DeepSeek 统一技能入口，安装时整体复制包根
  mcm-writer.json               当前桌面平台与套件版本
  modules/                     同一助手按需加载的能力模块
  references/                  写作、绘图、审计和交接规范
  assets/
    branding/                  原创封面与配套图标
    figures/                   16 份通用 Draw.io 母版
    logic/                     彩色与灰度配对逻辑母版
    plots/                     数据图索引、原配方、参数化预览、字段与示例
    research-examples/         科研论文成图与绘制、拼装源码
    examples/                  12 张论文实图、PDF 与 SVG
    previews/                  母版与实图预览
    layouts/                   九套可编辑组图版式
    writing/                   题型、章节写法与详细风格模板
    mcmplot/                   科研绘图样式
    geometry/                  参数化几何源码
    latex/                     唯一默认论文模板
  scripts/                     初始化、检查、组图与编译

数学建模/                      在用户工作目录创建
  .mcm/project.json            题号、正稿与资源定位
  赛题原文/
  建模思路/
  编程计算结果/
  论文草稿/
    分章节/
    图表/
  LaTeX正文/
    main.tex                   本场编译入口
    chapter/
  项目资源/                    本场采用的模板与图库副本
  提交材料/
```

## 十二、环境与可选扩展

依赖随任务检查。首次使用先询问是否补齐工具、是否部署目录与模板，也可以保持当前项目结构开展工作。

| 任务 | 所需环境 |
|---|---|
| 安装与使用 | 对应目录的桌面客户端；套件下载或本地解压，不要求智能体 CLI |
| 环境检查、项目部署和资料迁移 | Python 3.9 或更高版本，由 mcm-project 统一处理 |
| 生成数据分析图 | Matplotlib 及本场程序需要的计算库 |
| 编辑或预览 Draw.io | diagrams.net 或支持该格式的本地图形编辑器 |
| 编译中文论文或 TikZ | XeLaTeX，含 ctex、Fandol 字体与本场所用宏包的 TeX 环境 |
| 外部文献检索 | 团队配置并授权的 MCP 服务，或已有 DOI、出版页、BibTeX 和本地范文；可选实际握手用 Python 3.11+ 与[检查依赖](plugins/mcm-writer/requirements-mcp.txt) |

外部检索按需接入。当前保留知网与国际文献检索的[候选服务说明](plugins/mcm-writer/references/文献检索.md)及[版本固定的配置示例](plugins/mcm-writer/references/mcp-options.json)。旧版知网握手记录不代表本版桌面端已连接，当前客户端的授权、工具发现与真实查询分别核实。日常写作也可直接使用团队提供的资料。

数据图基础依赖见 [requirements-plot.txt](plugins/mcm-writer/requirements-plot.txt)，地图扩展见 [requirements-spatial.txt](plugins/mcm-writer/requirements-spatial.txt)。SciencePlots 是[可选样式依赖](plugins/mcm-writer/requirements-style.txt)，使用 style=science 启用，默认仍采用团队样式与实际可用的中文字体。

mcm-project 统一执行环境检查和项目部署。默认检查不安装依赖、不改配置，按本场任务解释缺项，等待用户选定工具、环境和项目使用方式后才执行相应部署。MCP 配置与实际连接分别报告，资料按原字节导入，同内容跳过、冲突停止。详细说明见[项目部署与环境](plugins/mcm-writer/references/项目部署与环境.md)。

## 十三、常见问题

<details>
<summary><b>必须先进入官方插件目录才能用吗</b></summary>

不需要。Codex 版使用自建桌面插件源；WorkBuddy 和 DeepSeek Harness 版按对应目录部署完整技能套件。五个模块由统一入口协作，不需要分别寻找和安装。

</details>

<details>
<summary><b>已经有论文、LaTeX 模板和图库，能继续用吗</b></summary>

可以。直接要求接管已有赛题目录，再明确本场正稿和资源位置。多份候选正稿并存时，插件会列出路径供选择。预置模板可作为起点，自有模板和本场修改过的资源继续保留。

</details>

<details>
<summary><b>图件是否还要手动从头拼</b></summary>

可以选母版改图元，也可以把编程手提供的 SVG 自动嵌入组图版式。双栏适合并列比较，左主右双辅适合整体场与局部指标互相解释。组图保留独立短标题，源 SVG 也继续保存。

</details>

<details>
<summary><b>怎样控制写作风格和修改范围</b></summary>

指定目标章节、参考范文与执行范围即可。可以要求先给方案、只改文字、保留公式和数值、沿用队员手动标点。字段级修订配有范围和数学内容比对脚本，完成后结合材料来源与上下文复核。

</details>

## 十四、许可

源码与版本更新见 [MCM Writer GitHub 仓库](https://github.com/chienchen-png/MCM-Writer)。

自有代码、模板与原创图件采用 [MIT 许可](LICENSE)。素材来源、原始资料范围与上游依赖见[随包说明](plugins/mcm-writer/NOTICE.md)。范文全文及原始研究数据不随公开包分发。
