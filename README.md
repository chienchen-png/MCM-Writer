# MCM Writer · 数学建模论文写作助手

> 从建模思路到论文成稿，让团队积累的写作方法、科研图件和交接规范在桌面智能体中继续复用。
>
> **1 个统一入口 · 5 个协作模块 · A/B/C 题写作范式 · 中文 LaTeX 模板 · 40 份 Draw.io 母版 · 35 类数据图入口**

<p align="center">
  <img src="codex/plugins/mcm-writer/assets/branding/cover.png" alt="MCM Writer 数学建模与论文写作插件封面" width="33%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-0.2.0-155A5A" alt="Version 0.2.0">
  <img src="https://img.shields.io/badge/platform-Codex_WorkBuddy_DeepSeek_Harness-222222" alt="Codex, WorkBuddy, DeepSeek Harness">
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/LaTeX-XeLaTeX-BB573E" alt="XeLaTeX">
</p>


## 一、项目定位

**MCM Writer 是面向数学建模团队的论文协作助手。** 建模手提供模型和符号，编程手提供程序与结果，写作手借助同一助手将这些材料组织成有推导、有证据、有图表的论文，并持续完成审阅、修订、排版和交付。用户只需描述本轮任务，助手按需衔接内部模块。

这套工作方法积累自团队参加美赛、国赛、校赛及多轮训练赛的实践，经过实际使用、赛后复盘和队内复用。原 VS Code/Copilot 工程中逐步打磨的技能、模板、图件与操作规范现按三个桌面客户端分别交付，每个目录都包含完整产品，不需要切换分支。当前预置写作流程重点面向国赛 A/B 题，并保留 C 题写作参考。

多轮实战中，团队反复处理过公式与代码不一致、章节修订超出范围、图表分析重复、空间图透视失真、SVG 标注裁剪、组图排版和附录编号等问题。这些经验已经落实到本版的任务规则、辅助脚本、可编辑资源和回归案例中。

## 二、统一协作架构

五个模块共同组成一个 MCM Writer 助手，共用写作规则、资源库、当前正稿与项目状态。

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


| 模块             | 内部模块           | 主要工作                                                                       |
| ------------------ | -------------------- | -------------------------------------------------------------------------------- |
| 初始化与项目部署 | `mcm-project`      | 检查环境与服务，部署或接管比赛目录，按清单迁移资料，续接项目与定位正稿         |
| 模型与结果审计   | `mcm-model-review` | 对照题目、模型、代码和结果，检查物理边界、目标约束、终止判据、检验与灵敏度需求 |
| 论文写作与精修   | `mcm-paper`        | 大纲与分章写作，摘要、假设及总结，范文学习，字段级修订，图表互补分析           |
| 科研图件与组图   | `mcm-figures`      | 图型选用、绘图需求、母版复用、SVG 编辑、Draw.io 组图和视觉检查                 |
| 排版与最终交付   | `mcm-delivery`     | LaTeX 转写、编译诊断、图表引用与文献核查、附录编号、提交材料索引               |

## 三、论文写作与精修

论文写作由 `mcm-paper` 负责。它读取赛题原文、建模稿和程序结果，结合题型模板与团队范文，完成大纲、分章正文、摘要和总结，并按队员意见继续修订。每一问围绕研究对象、模型建立、求解方法和结果分析展开，符号来自建模文档，数值与精度来自计算结果。

### 3.1 从团队材料到论文正文


| 写作环节           | 怎样组织内容                                                                           | 交付内容                     |
| -------------------- | ---------------------------------------------------------------------------------------- | ------------------------------ |
| 梳理全文与多问关系 | 对照题干安排各问任务，交代基础模型与后续修正的继承关系                                 | 章节大纲、各问论点与图表安排 |
| 建立与求解模型     | 首次出现的模型给出必要推导，写清变量、方程、边界或约束，后续各问引用已有公式并说明变化 | 模型建立、数值方法或算法步骤 |
| 分析结果           | 从已确认的输出提取题目要求的结果，结合图表解释趋势、差异与机制                         | 结果表、图注、引用及分析段落 |
| 检验与收尾         | 根据补充计算组织检验与灵敏度分析，再归纳适用范围、局限与结论                           | 检验章节、总结讨论、全文摘要 |
| 按审阅意见精修     | 定位原段落和允许修改的字段，核对修改前后的公式、数字、引用与手动标点                   | 指定位置的修订稿与待确认项   |

### 3.2 按题型调用写作范式

每类题型都有简明指南和原版详细模板。简明指南帮助确定本轮写法，详细模板可按标题、摘要、问题分析、建模求解、结果分析和评价等具体章节读取。


| 题型 | 写作重点                                                                         | 随包资料                                                                                                                        |
| ------ | ---------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| A 题 | 从物理对象与建模假设进入控制方程，交代边界、初值与参数，再解释多问递进和时空变化 | [简明指南](codex/plugins/mcm-writer/assets/writing/A题.md) · [详细模板](codex/plugins/mcm-writer/assets/writing/styles/A题.md) |
| B 题 | 明确决策变量、可行域和目标，说明求解步骤，用统一口径比较方案与约束满足情况       | [简明指南](codex/plugins/mcm-writer/assets/writing/B题.md) · [详细模板](codex/plugins/mcm-writer/assets/writing/styles/B题.md) |
| C 题 | 说明样本、变量和预处理，交代模型选择与评估，结合分组、关联和预测偏差解释结果     | [简明指南](codex/plugins/mcm-writer/assets/writing/C题.md) · [详细模板](codex/plugins/mcm-writer/assets/writing/styles/C题.md) |

专题资料还包括[标题](codex/plugins/mcm-writer/assets/writing/标题.md)、[摘要](codex/plugins/mcm-writer/assets/writing/摘要.md)、[总结与讨论](codex/plugins/mcm-writer/assets/writing/总结与讨论部分.md)、[公式编号](codex/plugins/mcm-writer/assets/writing/公式编号规范.md)和[原创写作示例](codex/plugins/mcm-writer/assets/writing/写作示例.md)。摘要按各问的方法、关键结果与结论组织，全文完成后再核对其中的数字和结论。

### 3.3 范文风格提炼

[范文索引](codex/plugins/mcm-writer/assets/writing/范文索引.md)整理了 A/B/C 题各三篇本地范文的章节学习重点。公开包附带提炼后的风格模板，使用者可挂接已有的 Markdown 或 PDF 范文库。助手按题型和章节回到原文，比较开头怎样聚焦问题、推导写到什么程度、证据放在哪里、结果与评价各占多少篇幅。

团队可以保留、编辑或替换预置模板。将选定资料复制到本场的 `项目资源/writing/` 后，助手优先采用本场版本，后续比赛也可继续复用。

### 3.4 图表引用与结果分析

表格报告精确数值、单位与精度，图片解释趋势、分布和机制。写作时先确定两者各自回答的问题，再安排引用与分析，使读者能从结果数值进一步读到规律。需要组图时，为整图保留总图注，并在相应段落引用各子图。

图片尚未交付时保留图注占位。编程手回传图件后，核对坐标、图例和子图含义，再据实际图形补写分析。已有论文的润色可精确到一个段落、一个图表引用或指定字段。

```text
请读取本问的建模文档、计算结果和当前正稿，参照 A 题详细模板组织结果分析。表格保留精确值，图片解释变化规律。仅修改我指定的段落，按原材料核对公式、符号、数据与图表编号。
```


### 3.5 学术语言精修与去 AI 味

去 AI 味落实在每段文字怎样推进论证、怎样承接证据上。`mcm-paper` 结合题型模板与范文学习，精简重复说明、空泛评价和模板化表述，让方法、结果与结论更直接地对应题目。

| 写作规则 | 具体做法 |
| --- | --- |
| 范文对齐 | 按题型与章节学习开头、推导深度、证据位置和篇幅，沿用本场模型与结果组织正文 |
| 正向论述 | 直接说明建模依据、采用的方法与所得结果，删除只为防止被质疑且没有推进论证的句子 |
| 论证去重 | 首次出现的模型给出必要推导，后续引用原式并说明变化，删去重复的方法解释与小结 |
| 具体表达 | 围绕实际操作使用建立、求解、比较、表明等动词，将评价落到已有指标和结果上 |
| 图表互补 | 表格交代精确值，图片解释趋势、分布和机制，两处分析各有侧重 |
| 术语与证据保真 | 沿用建模稿的符号、方程与假设，核对计算结果的数值和精度，保持结论的适用范围 |
| 字段级精修 | 按用户指定范围修改，复核公式、数字、引用与手动标点，用修订检查脚本辅助核对边界 |

例如，A 题指南将下面的解释性铺垫改为直接交代操作与评价指标。

> **修改前**　需要注意，采用较密网格能够避免网格过粗导致误差。
>
> **修改后**　逐次加密径向网格，以中心温度的变化衡量空间离散误差。

**方法参考与项目积累**

相关表达检查方法可对照 [Humanizer](https://github.com/blader/humanizer) 的模板化表达识别与作者风格匹配，以及 [Humanizer-zh](https://github.com/op7418/Humanizer-zh) 对中文空话、重复和事实保留的处理。团队本地使用的 `Codex Academic Humanizer` 在来源说明中列出了这两个项目，并进一步面向中英文学术写作组织事实保真、修订强度和逐段对照流程。

MCM Writer 当前通过 `mcm-paper`、A/B/C 题风格资料和修订检查脚本执行上述竞赛写作规范。项目的积累体现在将范文学习、模型与结果溯源、多问推导去重、图表互补分析和队内精确修订组织为一套可复用的协作流程。

## 四、绘图与组图

`mcm-figures` 根据论文要表达的关系与数据结构选图，既能给编程手编写绘图需求，也能复用母版、检查 SVG、组合多面板图，并将成图信息交给写作模块回填引用。绘图需求覆盖总体约定、分组栏目、逐栏参数、数据来源、交付规格和验收要点。

配色、字体和样式可复用 mcmplot，空间圆柱与截面可参考参数化几何源码。下列索引和示例对应随包资源。

### 4.1 流程图与模型示意图

40 份 Draw.io 母版涵盖 16 份通用示意图、12 份彩色逻辑图和 12 份对应的灰度图。每类附一张代表图，右栏列出可复用的图型。

<table>
  <tr>
    <th width="210">分类与预览</th>
    <th>典型图型</th>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>架构与技术路线</strong><br>
      <img src="codex/plugins/mcm-writer/assets/previews/fig1-1.png" alt="四问模型递进关系" width="180">
    </td>
    <td valign="middle">四问模型递进（论文实图） · 技术路线 · 模块架构</td>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>关系与分类</strong><br>
      <img src="codex/plugins/mcm-writer/assets/logic/previews/color/L4.1_逻辑树.png" alt="逻辑树" width="180">
    </td>
    <td valign="middle">逻辑树 · 概念关系 · 矩阵分类</td>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>决策与状态转移</strong><br>
      <img src="codex/plugins/mcm-writer/assets/previews/dynamic-programming-state-network.png" alt="动态规划状态转移网络" width="180">
    </td>
    <td valign="middle">动态规划状态网络 · 抽样决策 · 装配与拆解回流</td>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>物理域与边界</strong><br>
      <img src="codex/plugins/mcm-writer/assets/previews/fig4-1.png" alt="轴对称径向传热模型" width="180">
    </td>
    <td valign="middle">轴对称传热（论文实图） · 计算域与边界 · 变半径域映射</td>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>力学与空间几何</strong><br>
      <img src="codex/plugins/mcm-writer/assets/previews/layered-optical-path.png" alt="分层介质光路" width="180">
    </td>
    <td valign="middle">分层介质光路 · 受力与力矩 · 投影与角度 · 覆盖带截面</td>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>空间构图参考</strong><br>
      <img src="codex/plugins/mcm-writer/assets/previews/spatial-cone-section.png" alt="锥体与截面构图" width="180">
    </td>
    <td valign="middle">锥体截面草图 · 轨迹与作用域草图 · 参数化圆柱截面（TikZ）</td>
  </tr>
</table>

### 4.2 数据分析图

35 种参数化图型按数据结构与论证用途归类，涵盖分布、相关、归因和数值建模等场景。以下预览使用演示数据。

<table>
  <tr>
    <th width="210">分类与预览</th>
    <th>主要输入与用途</th>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>时空场与数值建模</strong><br>
      <img src="codex/plugins/mcm-writer/assets/plots/generated/N2.png" alt="时空热图与等值线" width="180">
    </td>
    <td valign="middle"><strong>时空热图与等值线</strong><br>用时间、空间位置和场值定位变化集中的区域。同类模板还可比较径向剖面、网格收敛性和参数灵敏度。</td>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>时序与事件响应</strong><br>
      <img src="codex/plugins/mcm-writer/assets/plots/generated/N1.png" alt="时序响应与区间带" width="180">
    </td>
    <td valign="middle"><strong>时序响应与区间带</strong><br>用时间、响应值及可选区间比较演化过程。有明确事件时点时，可对照事件前后的分组趋势。</td>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>分布与联合关系</strong><br>
      <img src="codex/plugins/mcm-writer/assets/plots/generated/D2.4.png" alt="二维密度图" width="180">
    </td>
    <td valign="middle"><strong>二维密度图</strong><br>用两个连续变量查看观测集中的区域，可选六边形计数或核密度。单个变量的组间分布可用雨云图比较。</td>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>相关结构</strong><br>
      <img src="codex/plugins/mcm-writer/assets/plots/previews/D3.1_相关矩阵连线图_双三角.png" alt="双三角相关矩阵连线图" width="180">
    </td>
    <td valign="middle"><strong>双三角相关矩阵连线图</strong><br>左下和右上三角分别呈现两组样本的变量相关性，连线表示与指定对象的关联。单组数据可选带显著性标记的相关矩阵。</td>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>效应与区间</strong><br>
      <img src="codex/plugins/mcm-writer/assets/plots/generated/D4.3.png" alt="火山图" width="180">
    </td>
    <td valign="middle"><strong>火山图</strong><br>用效应量和 p 值筛选变化显著的条目。若要比较点估计及置信区间，可选森林图。</td>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>预测与诊断</strong><br>
      <img src="codex/plugins/mcm-writer/assets/plots/generated/D6.15.png" alt="拟合散点图" width="180">
    </td>
    <td valign="middle"><strong>拟合散点图</strong><br>用成对的观测值和预测值检查系统性高估、低估及异常样本。</td>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>模型归因与特征依赖</strong><br>
      <img src="codex/plugins/mcm-writer/assets/plots/generated/D6.2.png" alt="特征重要性排序" width="180">
    </td>
    <td valign="middle"><strong>特征重要性排序</strong><br>用已计算的重要性得分比较特征。贡献方向和样本间差异可结合 SHAP 蜜蜂图与特征依赖组图解释。</td>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>主效应与交互</strong><br>
      <img src="codex/plugins/mcm-writer/assets/plots/generated/D6.5.png" alt="特征交互强度矩阵" width="180">
    </td>
    <td valign="middle"><strong>交互强度矩阵</strong><br>用已计算的交互强度矩阵定位作用较强的特征对。有效应分解结果时可分别展示主效应与交互项。</td>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>构成与占比</strong><br>
      <img src="codex/plugins/mcm-writer/assets/plots/generated/D6.16.png" alt="环形占比" width="180">
    </td>
    <td valign="middle"><strong>环形占比图</strong><br>用属于同一总体的非负分量比较各部分所占比例。</td>
  </tr>
  <tr>
    <td width="210" align="center" valign="middle">
      <strong>地理与空间分布</strong><br>
      <img src="codex/plugins/mcm-writer/assets/plots/generated/D9.1.png" alt="区域面量图" width="180">
    </td>
    <td valign="middle"><strong>区域面量图</strong><br>用区域边界和区域指标比较空间差异。点位观测或规则格网可选空间散点图或格网图。</td>
  </tr>
</table>

#### 4.2.1 机器学习组图实例

两套原版配方分别展示全局归因与局部响应、特征重要性与贡献分布。以下预览使用演示数据。

<p align="center">
  <img src="codex/plugins/mcm-writer/assets/plots/previews/D8.7_主图加网格.png" alt="SHAP 归因总览与六幅特征依赖图" width="760">
</p>

<p align="center"><strong>D8.7 归因总览与依赖图网格</strong><br>左侧叠加重要性与贡献分布，右侧六幅依赖图展开主要特征的局部响应。</p>

<p align="center">
  <img src="codex/plugins/mcm-writer/assets/plots/previews/D8.8_三栏带侧色条.png" alt="特征重要性、SHAP 蜜蜂图与构成占比三联图" width="760">
</p>

<p align="center"><strong>D8.8 重要性、贡献分布与构成</strong><br>三栏依次呈现特征的重要程度、贡献方向与重要性构成。</p>

#### 4.2.2 科研论文实图

<p align="center">
  <img src="codex/plugins/mcm-writer/assets/research-examples/previews/图5-4第二版/图5-4_第二版.png" alt="SHAP 高密度热图与三幅特征依赖图的四面板组图" width="760">
</p>

<p align="center"><strong>SHAP 高密度热图与特征依赖组图</strong><br>取自团队科研论文。左侧对齐模型输出、SHAP 贡献矩阵与重要性排序，右侧三幅依赖图展开主要特征的变化规律。</p>

#### 4.2.3 论文组图实例

<p align="center">
  <img src="codex/plugins/mcm-writer/assets/previews/fig6-2.png" alt="水分浓度场、径向剖面与达标截面占比的论文组图" width="760">
</p>

<p align="center"><strong>时空场、径向剖面与达标过程</strong><br>取自团队建模论文。左侧主图展示干燥过程，右侧两幅副图分别解释径向水分分布与达标截面占比的变化。</p>


## 五、排版交付

`mcm-delivery` 将已确认的正文转写为 LaTeX，检查公式、图表、文献与附录引用，再编译和核对 PDF。已有工程从团队指定的主文件接续，新建比赛可部署预置中文模板。

### 5.1 LaTeX 模板结构

默认模板采用 `ctexart` 与 XeLaTeX，提供中文字体、A4 页面和页边距设置，载入数学公式、三线表、图片与交叉引用所需宏包。模板源文件位于 [assets/latex](codex/plugins/mcm-writer/assets/latex)，部署后的唯一编译入口为 `LaTeX正文/main.tex`。

```text
LaTeX正文/
├── main.tex              文档设置、题目、摘要、正文载入与附录
└── chapter/
    └── body.tex          问题重述、假设、符号、建模求解、检验与总结骨架
```

[main.tex](codex/plugins/mcm-writer/assets/latex/main.tex)统一控制页面、宏包、公式按节编号和中文附录编号。`\input{chapter/body}` 载入[正文骨架](codex/plugins/mcm-writer/assets/latex/chapter/body.tex)，后续各问可按赛题增加章节。团队也可以按现有习惯拆分章节文件，通过主文件统一编译。

模板已包含 `equation`、`label` 和 `eqref` 示例，附录节标题使用“附录A”“附录B”等形式。章节内容、图件路径和文献根据本场实际材料填入。

### 5.2 从正稿到 PDF

1. 定位当前正稿和实际主文件，逐段转写文字、公式、表格与图注。
2. 核对分式结构、公式编号、图表标签和文献引用，检查附录与实际支撑材料的对应关系。
3. 调用编译脚本完成两至四轮 XeLaTeX，按文献设置调用 Biber 或 BibTeX，定位日志中的错误和未解析引用。
4. 查看最终 PDF，检查版心、页数、图表可读性及编号，整理程序入口、输入输出和提交材料索引。

提交格式与 AI 使用要求依据本场赛事说明核对。模板与排版参数可按团队要求调整。

## 六、初始化与项目部署

`mcm-project` 负责环境检查与项目资料安排。首次使用先检查 Python、绘图库、中文字体、XeLaTeX、Draw.io 和套件资源，并结合当前任务说明缺项，桌面端的技能加载与 MCP 连接在客户端核实。

用户可选择直接在现有项目工作、原地登记管理，或在指定目录新建比赛工程。安装工具、部署模板和迁移资料按用户已确认的范围执行。需要复制资料时先展示来源与目标，团队已有的范文库、图库和 LaTeX 工程也可按路径挂接。

## 七、模型与结果审计

`mcm-model-review` 对照赛题原文、建模文档、求解代码和结果，检查论文采用的模型与证据。A 题重点核对量纲、守恒、边界、初值和离散方法，B 题重点核对可行性、目标和方案比较口径。

每项意见标明材料位置与受影响的结论。需要补充计算时，整理收敛、对照、扰动或灵敏度分析的需求，再将已确认的结果交给写作与绘图模块。

## 八、快速开始

### 8.1 Codex 桌面端

```text
请读取当前仓库的 codex 目录，为我部署 MCM Writer。只使用桌面端插件流程，不要求安装 Codex CLI。先说明下载位置和操作范围，缺少前置工具时先问我，等待答复后再处理。下载后在桌面端打开该目录，按 codex/README.md 和官方桌面插件源说明完成安装，需要我操作界面时指出具体步骤。核对统一 mcm-writer 入口、五个内部模块和完整资源，安装状态以当前桌面端实际显示为准。
安装完成后由 MCM Writer 接续本轮任务。先检查环境，再问我是在当前项目工作并保持结构、不建管理状态，原地登记管理，还是在指定目标新建目录。等待确认后才安装依赖、部署模板或迁移资料，不把安装插件视为同意以上操作。
```

Codex 版保留 `codex/.agents/plugins/marketplace.json`。在桌面端打开 `codex/` 目录并重启客户端后，按官方说明在插件目录选择 `mcm-tools` 来源，安装 MCM Writer，再打开比赛工作区。

### 8.2 WorkBuddy 桌面端

```text
请读取当前仓库的 workbuddy 目录，为当前工作区部署完整 MCM Writer 技能套件，不使用 Code CLI。先确认下载位置、比赛工作区和 Python，缺少前置工具时先问我。读取桌面部署说明，运行 install_desktop.py --project 工作区路径只读预览，告诉我套件目标目录以及 CODEBUDDY.md 中将新增的指令。等待我确认后再加 --apply，不覆盖已有规则或用户修改。
完成后核对当前桌面会话是否发现统一的 mcm-writer，再由它按需衔接五个内部模块。安装套件后先检查环境，再问我项目使用方式、依赖安装和资料迁移的范围，不自动登记管理或新建比赛。
```

### 8.3 DeepSeek Harness 桌面端

```text
请读取当前仓库的 deepseek-harness 目录，为当前桌面工作区部署完整 MCM Writer 技能套件，不安装新的运行时插件或 CLI。先确认下载位置、工作区根和 Python，缺少前置工具时先问我。读取桌面部署说明，运行 install_desktop.py --project 工作区路径只读预览，说明 .agents/skills/mcm-writer 和 AGENTS.md 的变化。若工作区位于 Git 仓库子目录，请先确认实际技能发现根。等待我确认后再加 --apply，保留已有指令和修改。
完成后在当前桌面端核对 mcm-writer 是否加载。以同一个助手使用五个内部模块、当前正稿和来源文件。先检查环境，再询问依赖、目录和资料安排，等待答复后执行，不将 .agents 目录当作自动协作或授权机制。
```

完整部署步骤、升级冲突处理与桌面验收场景见对应目录的 `docs/桌面端部署.md` 和 `docs/桌面端适配与验收.md`。

## 九、目录结构

安装包保存通用能力，比赛目录保存本场材料。

```text
MCM-Writer/
├── codex/                       Codex 桌面版完整产品
├── workbuddy/                   WorkBuddy 桌面版完整产品
├── deepseek-harness/            DeepSeek Harness 桌面版完整产品
├── AGENTS.md                    仓库级任务入口说明
├── LICENSE                      开源许可
└── README.md                    本文件

codex/ 或 workbuddy/ 或 deepseek-harness/
├── plugins/mcm-writer/          插件包或技能套件
├── docs/                        部署、验收、迁移与发布资料
├── tests/                       回归与检查脚本
├── tools/                       打包、资源迁移和渲染工具
└── README.md                    对应平台的使用说明
```

比赛侧目录仍由 MCM Writer 在用户工作目录中创建，例如 `数学建模/赛题原文/`、`数学建模/建模思路/`、`数学建模/编程计算结果/`、`数学建模/论文草稿/` 和 `数学建模/LaTeX正文/`。

## 十、环境与可选扩展

依赖随任务检查。首次使用先询问是否补齐工具、是否部署目录与模板，也可以保持当前项目结构开展工作。


| 任务                         | 所需环境                                                         |
| ------------------------------ | ------------------------------------------------------------------ |
| 安装与使用                   | 对应目录的桌面客户端；套件下载或本地解压，不要求智能体 CLI       |
| 环境检查、项目部署和资料迁移 | Python 3.9 或更高版本，由`mcm-project` 统一处理                  |
| 生成数据分析图               | Matplotlib 及本场程序需要的计算库                                |
| 编辑或预览 Draw.io           | diagrams.net 或支持该格式的本地图形编辑器                        |
| 编译中文论文或 TikZ          | XeLaTeX，含 ctex、Fandol 字体与本场所用宏包的 TeX 环境           |
| 外部文献检索                 | 团队配置并授权的 MCP 服务，或已有 DOI、出版页、BibTeX 和本地范文 |

## 十一、许可

自有代码、模板与原创图件采用 [MIT 许可](LICENSE)。素材来源、原始资料范围与上游依赖见各目录内 `plugins/mcm-writer/NOTICE.md`。范文全文及原始研究数据不随公开包分发。
