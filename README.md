# MCM Writer · 数学建模论文协作助手

> 从建模思路到论文成稿，让团队积累的写作方法、科研图件和交接规范在桌面智能体中继续复用。
>
> **1 个统一入口 · 5 个协作模块 · 40 份 Draw.io 母版 · 35 类数据图入口 · 9 套组图版式**

![MCM Writer 数学建模与论文写作插件封面](plugins/mcm-writer/assets/branding/cover.png)

<p align="center">
  <img src="https://img.shields.io/badge/version-0.2.0-155A5A" alt="Version 0.2.0">
  <img src="https://img.shields.io/badge/edition-DeepSeek_Harness_Desktop-155A5A" alt="DeepSeek Harness Desktop edition">
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/LaTeX-XeLaTeX-BB573E" alt="XeLaTeX">
</p>

[项目定位](#项目定位) · [统一协作架构](#统一协作架构) · [图库索引与示例](#图库索引与示例) · [预置资源](#预置资源) · [快速开始](#快速开始)

## 项目定位

**MCM Writer 是面向数学建模团队的论文协作助手。** 建模手提供模型和符号，编程手提供程序与结果，写作手借助同一助手将这些材料组织成有推导、有证据、有图表的论文，并持续完成审阅、修订、排版和交付。用户只需描述本轮任务，助手按需衔接内部模块。

这套工作方法积累自团队参加美赛、国赛、校赛及多轮训练赛的实践，经过实际使用、赛后复盘和队内复用。原 VS Code/Copilot 工程中逐步打磨的技能、模板、图件与操作规范现按三个桌面端分别交付，每个分支都包含完整产品，无需下载其他分支。当前预置写作流程重点面向国赛 A/B 题，并保留 C 题写作参考。

**当前分支为 DeepSeek Harness 桌面版。** 将完整套件部署到所选项目的 `.agents/skills/mcm-writer`，通过 AGENTS.md 衔接同一助手和五个内部模块。它是 Skills 资源套件，不安装新的运行时插件。本产品只验收桌面客户端，不将 Codex、CodeBuddy 或 DSH CLI 作为用户安装前提。三端的桌面界面加载与会话验收状态见[适配与验收](docs/桌面端适配与验收.md)。

多轮实战中，团队反复处理过公式与代码不一致、章节修订超出范围、图表分析重复、空间图透视失真、SVG 标注裁剪、组图排版和附录编号等问题。这些经验已经落实到本版的任务规则、辅助脚本、可编辑资源和回归案例中。

### 核心特点

| 特点 | 落在什么地方 |
|---|---|
| **题目、模型、程序、论文相互对照** | 写作和审计前读取本问材料，核对目标、方程、符号、结果与结论，给出问题所在的具体文件位置 |
| **任务按需进入，团队分工衔接** | 可从审计第三问、润色摘要、修改单图等任意任务开始，向建模手和编程手交付明确的补算与绘图需求 |
| **已有论文可以精确修订** | 保留当前正稿，对指定段落和字段修改，核对范围外文字、公式、数字、引用及队员手动标点 |
| **图件有源文件、有成图、有数据接口** | 40 份 Draw.io 母版、35 类参数化数据图、九套组图版式、本队及科研论文案例随包提供，保留原配方与变体 |
| **写作规则来自章节实践** | 首次建模给出必要推导，后续引用已有公式，表格交代数值，图片解释趋势、分布和机制 |
| **插件与比赛资料分开管理** | 安装资源从插件包读取，赛题资料留在用户工作目录；已有范文、图库和 LaTeX 工程可挂接复用 |

## 统一协作架构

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

### mcm-project 的两项任务

| 任务 | 具体内容 | 执行入口 |
|---|---|---|
| **检查环境** | Python、pip、Git、绘图库、中文字体、XeLaTeX 与宏包、Draw.io 和套件完整性；当前桌面端加载与 MCP 在客户端核实 | workspace.py doctor |
| **部署项目与迁移资料** | 创建或接管比赛目录，部署论文模板，挂接资源，预览并复制资料，登记当前正稿 | workspace.py init / adopt / import / library / bind |

首次使用先只读检查，再询问是否补齐工具，以及直接在当前项目工作、原地登记管理还是新建规范目录。用户确认后才执行所选项，未答复就保持现状。迁移资料另行确认来源与目标。具体命令与交互见[项目部署与环境](plugins/mcm-writer/references/项目部署与环境.md)。

### 统一入口与四层工程支撑

```text
入口层   SKILL.md      同一助手的任务识别与协作入口
任务层   modules/     五个内部能力模块，按本轮交付目标读取
规则层   references/   写作规范、图形选型、审计与团队交接约定
资源层   assets/       母版、论文实图、组图版式、风格模板、LaTeX 源文件
执行层   scripts/      项目初始化、资源定位、SVG 检查、组图、修订比对、编译
```

比赛侧的 `.mcm/project.json` 保存题号、正稿与资源定位信息。公式与数值从团队的原始材料读取。队伍修改过的本场资源优先于插件预置资源，新的比赛可以继续复用团队自己的写作与绘图习惯。

## 图库索引与示例

**图库分为两类。流程图表达模型、关系与步骤，数据分析图表达数值、分布与规律。** 组图版式是图件共用的排版工具。每类先列已纳入的图型，再展示对应示例。

### 一、流程图与模型示意图

包含 **16 份通用 Draw.io 母版**，以及 **10 类逻辑骨架的 12 份彩色、12 份灰度母版**，共 40 份母版文件。另保留本队与科研论文的实际成图。

| 分类 | 已纳入的图型 | 索引与源件 |
|---|---|---|
| 算法与回环 | 算法步骤、循环与判断、嵌套求解与优化 | L1.1、L1.2，见[逻辑索引](plugins/mcm-writer/assets/logic/gallery.md)；[嵌套求解](plugins/mcm-writer/assets/figures/nested-optimization-flow.drawio) |
| 架构与技术路线 | 分层、模块、中心辐射、技术路线、模块扩展与递进 | L2.1、L2.2、L2.3，见[逻辑索引](plugins/mcm-writer/assets/logic/gallery.md)；[递进架构](plugins/mcm-writer/assets/figures/modular-expansion-architecture.drawio) |
| 关系与分类 | 概念关系、逻辑树、二乘二与三乘三矩阵分类 | L3.1、L4.1、L4.2，见[逻辑索引](plugins/mcm-writer/assets/logic/gallery.md) |
| 协作与时序 | 泳道、时间线对照、多主体任务时序 | L5.1、L5.2，见[逻辑索引](plugins/mcm-writer/assets/logic/gallery.md)；[多主体时序](plugins/mcm-writer/assets/figures/multi-agent-schedule-swimlane.drawio) |
| 决策与状态转移 | 序贯抽样接收决策、生产装配与拆解回流、动态规划状态网络 | [抽样决策](plugins/mcm-writer/assets/figures/sequential-sampling-decision.drawio)、[装配回流](plugins/mcm-writer/assets/figures/assembly-disassembly-recycle.drawio)、[状态转移](plugins/mcm-writer/assets/figures/dynamic-programming-state-network.drawio) |
| 物理域与边界 | PDE 计算域、轴对称径向分层、变半径域与材料域映射 | [计算域](plugins/mcm-writer/assets/figures/pde-domain-boundaries.drawio)、[径向分层](plugins/mcm-writer/assets/figures/radial-domain-rings.drawio)、[移动边界](plugins/mcm-writer/assets/figures/moving-boundary-mapping.drawio) |
| 力学与空间几何 | 受力与力矩、投影与角度、分层介质光路、覆盖带与扫描截面 | [受力](plugins/mcm-writer/assets/figures/free-body-and-moment.drawio)、[投影](plugins/mcm-writer/assets/figures/geometric-projection-angles.drawio)、[光路](plugins/mcm-writer/assets/figures/layered-optical-path.drawio)、[覆盖带](plugins/mcm-writer/assets/figures/survey-coverage-section.drawio) |
| 不确定性与检验 | 不确定性传播、模型验证闭环 | [验证闭环](plugins/mcm-writer/assets/figures/uncertainty-validation-loop.drawio) |
| 空间构图参考 | 锥体与截面、三维轨迹与作用域，两份历史空间草图 | [锥体截面](plugins/mcm-writer/assets/figures/spatial-cone-section.drawio)、[轨迹作用域](plugins/mcm-writer/assets/figures/spatial-trajectory-effective-zone.drawio)；精确几何主体使用[参数化源码](plugins/mcm-writer/assets/geometry/cylinder-section.tex) |

**示例一　问题递进与技术路线**

<table>
  <tr>
    <td width="50%" valign="top"><strong>四问模型递进 · 本队论文案例</strong><br><img src="plugins/mcm-writer/assets/previews/fig1-1.png" alt="四问模型扩展与递进关系" width="100%"><br>以分支与承接关系组织基础模型、物性耦合和收缩修正。</td>
    <td width="50%" valign="top"><strong>L2.3 技术路线图 · 逻辑母版</strong><br><img src="plugins/mcm-writer/assets/logic/previews/color/L2.3_技术路线图.png" alt="L2.3 技术路线母版" width="100%"><br>分阶段组织问题、方法与结果，保留反馈关系。</td>
  </tr>
</table>

**示例二　物理模型与坐标映射**

<table>
  <tr>
    <td width="50%" valign="top"><strong>轴对称径向模型 · 本队论文案例</strong><br><img src="plugins/mcm-writer/assets/previews/fig4-1.png" alt="圆柱物理域与径向截面" width="100%"><br>圆柱主体、截面放大与径向边界组合表达。</td>
    <td width="50%" valign="top"><strong>变半径域与材料域 · 本队论文案例</strong><br><img src="plugins/mcm-writer/assets/previews/fig7-1.png" alt="圆柱径向收缩与固定材料域映射" width="100%"><br>外部收缩、横截面和固定坐标相互对应。</td>
  </tr>
</table>

[通用母版逐件预览](plugins/mcm-writer/assets/gallery.md) · [逻辑图彩色与灰度版本](plugins/mcm-writer/assets/logic/gallery.md) · [结构选型与替换要素](plugins/mcm-writer/references/图形选型.md)

### 二、数据分析图

当前有 **35 类可接入本场数据的生成入口**，下表列出全部入口。原科研库的 28 份 Python 配方、32 份 SVG 和 32 张预览独立保留，包含部分图型的不同变体。另有 30 条待扩展思路，可在[完整索引](plugins/mcm-writer/assets/plots/gallery.md)查看。

| 分类 | 已纳入的图型与 ID | 主要输入与用途 |
|---|---|---|
| 分布与联合关系 | D1.6 雨云图，D2.4 二维密度与六边形计数 | 一个数值量及分组，或两个连续量，展示分布与集中区域 |
| 相关结构 | D3.1 相关矩阵连线，D3.4 相关矩阵，D3.5 相关棒棒糖 | 相关矩阵或相关汇总，外部关联连线由已有结果提供 |
| 效应与区间 | D4.1 森林图，D4.3 火山图 | 点估计及区间，或效应量及 p 值，比较效应与筛查结果 |
| 时序与事件响应 | D5.4 处理时点趋势，N1 时序响应与区间带 | 时间、响应、分组与可选区间，事件图另需明确事件时点 |
| 模型归因与特征依赖 | D6.1 SHAP 蜜蜂，D6.2 特征重要性，D6.3 SHAP 热图，D6.11 特征依赖，D6.13 叠加摘要，D8.7 主图加网格，D8.8 归因三联图 | 已计算的贡献值、重要性或特征矩阵，联系全局排序与局部响应 |
| 主效应与交互 | D6.4 主效应与交互分解，D6.5 交互强度矩阵，D6.6 交互网络 | 已计算的分解结果或交互矩阵，展示组成与关联结构 |
| 预测与诊断 | D6.7 性能诊断面板，D6.14 真值预测对照，D6.15 拟合散点 | 真实值、预测值及可选分组，展示拟合、残差与组间误差 |
| 构成与占比 | D6.12 径向占比，D6.16 环形占比 | 有整体含义的非负量，展示组成比例 |
| 时空场与数值建模 | N2 时空热图与等值线，N3 多时刻剖面，N4 网格收敛，N5 参数扰动，N6 灵敏度，N7 算法性能，N8 多目标权衡与已知 Pareto 前沿 | 时空矩阵、剖面、误差、扰动或目标值，按计算结果表达模型规律 |
| 地理与空间分布 | D8.12 双区域图配散点，D9.1 面量图，D9.2 地理格网，D9.3 空间散点 | 授权边界与区域值、已确定的格网位置或经纬度 |

每个 ID 都能在[数据图库](plugins/mcm-writer/assets/plots/gallery.md)找到生成预览、输入要求、示例配置及原配方。Skill 按**论证目标、变量类型与数量、分组结构、统计口径**检索，确定候选后再核对字段。正式入口读取 CSV、JSON 或 NPZ，演示配置使用 mode=demo。

**示例一　分布、效应、拟合与归因**

以下四图由本版参数化入口生成，均为带水印的合成演示。

<table>
  <tr>
    <td width="50%" valign="top"><strong>D1.6 雨云图</strong><br><img src="plugins/mcm-writer/assets/plots/generated/D1.6.png" alt="D1.6 参数化雨云图合成演示" width="100%"><br>原始观测、箱线与半幅密度组合。</td>
    <td width="50%" valign="top"><strong>D4.3 火山图</strong><br><img src="plugins/mcm-writer/assets/plots/generated/D4.3.png" alt="D4.3 参数化火山图合成演示" width="100%"><br>效应量、显著性与预设阈值对应。</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><strong>D6.15 拟合散点</strong><br><img src="plugins/mcm-writer/assets/plots/generated/D6.15.png" alt="D6.15 参数化拟合散点图合成演示" width="100%"><br>真实值与预测值对照，结合误差与拟合指标。</td>
    <td width="50%" valign="top"><strong>D8.7 归因总览与依赖图</strong><br><img src="plugins/mcm-writer/assets/plots/generated/D8.7.png" alt="D8.7 参数化归因主图加网格合成演示" width="100%"><br>全局贡献与多个局部特征响应同页呈现。</td>
  </tr>
</table>

**示例二　数学建模中的论文组图**

以下为本队论文案例，展示独立数据图如何组合为一张论文图。

<table>
  <tr>
    <td width="50%" valign="top"><strong>时空场与局部过程</strong><br><img src="plugins/mcm-writer/assets/previews/fig6-2.png" alt="水分时空场、剖面与达标过程组图" width="100%"><br>主图展示整体分布，副图联系剖面与达标进程。</td>
    <td width="50%" valign="top"><strong>参数响应与灵敏度</strong><br><img src="plugins/mcm-writer/assets/previews/fig8-2.png" alt="参数扰动响应与灵敏度排序组图" width="100%"><br>曲线表达影响方向，排序比较相对强弱。</td>
  </tr>
</table>

[数据图完整索引与变体](plugins/mcm-writer/assets/plots/gallery.md) · [变量与图型适配](plugins/mcm-writer/references/数据图选型.md) · [真实输入要求](plugins/mcm-writer/assets/plots/schemas/input-contract.md) · [科研论文案例](plugins/mcm-writer/assets/research-examples/index.md)

**组图怎样组织**

九套版式包括双栏、三栏、左主右双辅、二乘二、二上一下、左主右三辅、上下、二乘三和主图加六格。共享坐标或色阶用 Python 原生组合，独立 SVG 用 Draw.io 组装，短标题单独编辑。按主图比例选择槽位，纵向归因与横向物理场分别匹配合适布局。

<details>
<summary><b>查看九套版式的插图效果</b></summary>

![九套组图版式实际插图预览](plugins/mcm-writer/assets/layouts/overview.png)

</details>

[九套可编辑画布](plugins/mcm-writer/assets/layouts/index.md) · [原生组合与 SVG 组装规则](plugins/mcm-writer/references/科研组图.md)

## 预置资源

| 资源 | 包内内容 | 复用方式 |
|---|---|---|
| [科研绘图样式](plugins/mcm-writer/assets/mcmplot) | `mcmplot` 的字体、配色、样式与辅助函数 | 在本场绘图脚本中复用，再按论文版心与物理量调整 |
| [参数化几何](plugins/mcm-writer/assets/geometry) | TikZ 圆柱与截面源码 | 在统一坐标投影下调整参数，生成几何主体 |
| [写作风格模板](plugins/mcm-writer/assets/writing) | A/B/C 简明参考、三份原版详细模板，标题、摘要、总结讨论、公式编号及原创写作片段 | 按题型和目标章节加载，沿用论述方法，再依据本场模型和结果写作 |
| [中文 LaTeX 模板](plugins/mcm-writer/assets/latex) | 唯一 `main.tex` 入口与分章文件，公式编号、中文附录编号 | 确认新建并采用预置模板后部署，按本场需要填写正文和格式 |
| [范文索引](plugins/mcm-writer/assets/writing/范文索引.md) | 原知识库 A/B/C 各 3 篇的阅读索引与学习重点 | 挂接本地范文库，按章节学习开头、推导、结果分析和总结的写法 |

**预置资源都可以保留、编辑或替换。** 对助手说“将 A 题写作模板复制到本场，按我们队的风格修改”，它会将副本放入 `数学建模/项目资源/writing/`。后续优先使用该副本。整套团队图库、范文库和现有 LaTeX 工程也可以登记现有路径。

### 原工程资源怎样保留

本地交付目录的 `local-resources/` 集中保存原知识库、9 篇范文全文、原定制类、旧技能资料与 `doc` 教程。公开插件包提供上表资源及范文索引。`local-resources/` 作为本地迁移资料由 Git 忽略，队伍可自行挂接或导入自己的资料库。逐项来源与保留范围见[迁移清单](docs/迁移资产清单.md)。

科研来源的地理边界数据、案例绘图输入与调试探针在本地迁移资料中保留。地图入口使用用户授权的 GeoJSON，随包演示只使用合成地块。新迁移的 166 个来源文件逐件登记，158 个进入插件，8 个进入本地归档，哈希见[科研资源清单](docs/research-resource-inventory.json)。

## 一场比赛怎样协作

| 阶段 | 团队提供 | 插件参与的工作 |
|---|---|---|
| 读题与规划 | 原文、附件、格式要求 | 梳理各问目标与递进关系，规划章节、图表和材料分工 |
| 建模与求解 | 方程、假设、代码、结果 | 对照四类材料审计，整理待确认项与补算需求 |
| 分章写作 | 已确认的建模稿与结果 | 沿用符号和数据，组织推导、求解与结果分析，缺图处用图注占位 |
| 绘图与回填 | 编程手回传的 SVG 和数据 | 检查轴、单位、裁剪与数学标注，合并组图，更新正文中的引用和分析 |
| 检验与讨论 | 收敛、对照、扰动等补充计算 | 形成检验与灵敏度章节，区分验证证据、结果规律和模型适用范围 |
| 精修与提交 | 队员审阅意见与当前正稿 | 按范围修改，核对公式图表引用，编译 PDF，整理附录与支撑材料 |

你可以只要求设计方案，也可以直接指定执行范围。常见任务包括先出绘图需求、仅插入 SVG、只改两个字段、只更新当前 LaTeX 正稿。收到新结果或新图件后，继续处理对应位置。

## 快速开始

### 1. 选择你的桌面客户端

三个分支各自包含完整产品，下载其中一个即可，不需要拼接文件。

| 桌面客户端 | 完整分支 | 下载 | 入口形式 |
|---|---|---|---|
| Codex | [codex](https://github.com/chienchen-png/MCM-Writer/tree/codex) | [分支 ZIP](https://github.com/chienchen-png/MCM-Writer/archive/refs/heads/codex.zip) | 一个插件中的统一 MCM Writer 入口 |
| WorkBuddy | [workbuddy](https://github.com/chienchen-png/MCM-Writer/tree/workbuddy) | [分支 ZIP](https://github.com/chienchen-png/MCM-Writer/archive/refs/heads/workbuddy.zip) | 一个完整技能套件，部署至 .codebuddy/skills/mcm-writer |
| DeepSeek Harness | [deepseek-harness](https://github.com/chienchen-png/MCM-Writer/tree/deepseek-harness) | [分支 ZIP](https://github.com/chienchen-png/MCM-Writer/archive/refs/heads/deepseek-harness.zip) | 一个完整技能套件，部署至 .agents/skills/mcm-writer |

### 2. 将对应提示词交给桌面助手

**Codex 桌面端**

```text
请读取 https://github.com/chienchen-png/MCM-Writer 的 codex 分支，为我部署 MCM Writer。只使用桌面端插件流程，不要求安装 Codex CLI。先说明下载位置和操作范围，缺少前置工具时先问我，等待答复后再处理。下载后在桌面端打开该仓库，按 README 和官方桌面插件源说明完成安装，需要我操作界面时指出具体步骤。核对统一 mcm-writer 入口、五个内部模块和完整资源，安装状态以当前桌面端实际显示为准。
安装完成后由 MCM Writer 接续本轮任务。先检查环境，再问我是在当前项目工作并保持结构、不建管理状态，原地登记管理，还是在指定目标新建目录。等待确认后才安装依赖、部署模板或迁移资料，不把安装插件视为同意以上操作。
```

Codex 版保留仓库级 `.agents/plugins/marketplace.json`。在桌面端打开下载的 `codex` 分支仓库并重启客户端后，按官方说明在插件目录选择 `mcm-tools` 来源，安装 MCM Writer，再打开比赛工作区。菜单是否可用与实际加载需在本机核对，依据见 [OpenAI 桌面插件源说明](https://developers.openai.com/plugins/build/plugins)。

**WorkBuddy 桌面端**

```text
请读取 https://github.com/chienchen-png/MCM-Writer 的 workbuddy 分支，为当前工作区部署完整 MCM Writer 技能套件，不使用 Code CLI。先确认下载位置、比赛工作区和 Python，缺少前置工具时先问我。读取桌面部署说明，运行 install_desktop.py --project 工作区路径只读预览，告诉我套件目标目录以及 CODEBUDDY.md 中将新增的指令。等待我确认后再加 --apply，不覆盖已有规则或用户修改。
完成后核对当前桌面会话是否发现统一的 mcm-writer，再由它按需衔接五个内部模块。安装套件后先检查环境，再问我项目使用方式、依赖安装和资料迁移的范围，不自动登记管理或新建比赛。
```

**DeepSeek Harness 桌面端**

```text
请读取 https://github.com/chienchen-png/MCM-Writer 的 deepseek-harness 分支，为当前桌面工作区部署完整 MCM Writer 技能套件，不安装新的运行时插件或 CLI。先确认下载位置、工作区根和 Python，缺少前置工具时先问我。读取桌面部署说明，运行 install_desktop.py --project 工作区路径只读预览，说明 .agents/skills/mcm-writer 和 AGENTS.md 的变化。若工作区位于 Git 仓库子目录，请先确认实际技能发现根。等待我确认后再加 --apply，保留已有指令和修改。
完成后在当前桌面端核对 mcm-writer 是否加载。以同一个助手使用五个内部模块、当前正稿和来源文件。先检查环境，再询问依赖、目录和资料安排，等待答复后执行，不将 .agents 目录当作自动协作或授权机制。
```

完整部署步骤、升级冲突处理与桌面验收场景见[桌面端部署](docs/桌面端部署.md)。

### 3. 一句话开赛，或接管已有工程

```text
在这里开始一场数学建模比赛，选 A 题，使用预置论文模板。
```

已有比赛资料时，可以直接说。

```text
接管当前赛题目录，继续使用我们现有的 LaTeX 正稿，先审计第三问。
```

首次开赛先确认项目使用方式和目标路径。可以直接使用当前结构，也可以选择原地登记或新建工程。确认登记后，插件记录题号、正稿与资料位置，重复进入时续接已有工程。采用预置模板的新建工程统一使用 `数学建模/LaTeX正文/main.tex`，模板采用 ctexart、Fandol 字体与 XeLaTeX，包含分章、公式编号和中文附录编号。

### 4. 放入材料，开始本轮任务

| 团队材料 | 默认位置 | 用途 |
|---|---|---|
| 赛题原文、附件、当年格式要求 | `数学建模/赛题原文/` | 确定每问任务、输入、输出及提交规范 |
| 建模文档 | `数学建模/建模思路/` | 确定假设、方程、符号与求解思路 |
| 程序、结果表、计算说明 | `数学建模/编程计算结果/` | 作为结果写作与图表分析的数据来源 |
| 章节草稿、队员修改意见 | `数学建模/论文草稿/分章节/` | 分章写作、审阅与定点修订 |
| 独立 SVG、组图、示意图 | `数学建模/论文草稿/图表/` | 图件检查、可编辑组版和论文回填 |

## 常用指令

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

## 目录结构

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

## 环境与可选扩展

依赖随任务检查。首次使用先询问是否补齐工具、是否部署目录与模板，也可以保持当前项目结构开展工作。

| 任务 | 所需环境 |
|---|---|
| 安装与使用 | 对应分支的桌面客户端；套件下载或本地解压，不要求智能体 CLI |
| 环境检查、项目部署和资料迁移 | Python 3.9 或更高版本，由 mcm-project 统一处理 |
| 生成数据分析图 | Matplotlib 及本场程序需要的计算库 |
| 编辑或预览 Draw.io | diagrams.net 或支持该格式的本地图形编辑器 |
| 编译中文论文或 TikZ | XeLaTeX，含 ctex、Fandol 字体与本场所用宏包的 TeX 环境 |
| 外部文献检索 | 团队配置并授权的 MCP 服务，或已有 DOI、出版页、BibTeX 和本地范文；可选实际握手用 Python 3.11+ 与[检查依赖](plugins/mcm-writer/requirements-mcp.txt) |

外部检索按需接入。当前保留知网与国际文献检索的[候选服务说明](plugins/mcm-writer/references/文献检索.md)及[版本固定的配置示例](plugins/mcm-writer/references/mcp-options.json)。旧版知网握手记录不代表本版桌面端已连接，当前客户端的授权、工具发现与真实查询分别核实。日常写作也可直接使用团队提供的资料。

数据图基础依赖见 [requirements-plot.txt](plugins/mcm-writer/requirements-plot.txt)，地图扩展见 [requirements-spatial.txt](plugins/mcm-writer/requirements-spatial.txt)。SciencePlots 是[可选样式依赖](plugins/mcm-writer/requirements-style.txt)，使用 style=science 启用，默认仍采用团队样式与实际可用的中文字体。

mcm-project 统一执行环境检查和项目部署。默认检查不安装依赖、不改配置，按本场任务解释缺项，等待用户选定工具、环境和项目使用方式后才执行相应部署。MCP 配置与实际连接分别报告，资料按原字节导入，同内容跳过、冲突停止。详细说明见[项目部署与环境](plugins/mcm-writer/references/项目部署与环境.md)。

## 常见问题

<details>
<summary><b>必须先进入官方插件目录才能用吗</b></summary>

不需要。Codex 版使用自建桌面插件源；WorkBuddy 和 DeepSeek Harness 版按对应分支部署完整技能套件。五个模块由统一入口协作，不需要分别寻找和安装。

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

## 许可

自有代码、模板与原创图件采用 [MIT 许可](LICENSE)。素材来源、原始资料范围与上游依赖见[随包说明](plugins/mcm-writer/NOTICE.md)。范文全文及原始研究数据不随公开包分发。
