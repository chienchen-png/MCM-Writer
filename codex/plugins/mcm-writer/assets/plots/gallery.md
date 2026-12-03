# 数据分析图库

35 类参数化入口，含 8 类数值建模图。来源索引的 30 个待复现条目保留为思路参考，不作为可执行模板。

先按论证目标、变量类型与数量、数据结构检索；再用下表输入合同核对字段。参数化预览由本版实际运行生成并标记合成演示，原配方与来源预览独立保留。两者不保证所有装饰与变体相同。

[选型规则](../../references/数据图选型.md) · [输入与字段](schemas/input-contract.md) · [组图](../../references/科研组图.md)

![参数化图型运行总览](overview.png)

| ID | 图型 | 目标 / 数据结构 | 数值变量数 | 参数化示例 | 原配方与变体 |
|---|---|---|---|---|---|
| D1.6 | 雨云图 | distribution / observations | 1 | [预览](generated/D1.6.png) · [配置](examples/D1.6.json) | [源码](recipes/D1.6_雨云图.py) · [来源预览1](previews/D1.6_雨云图.png) |
| D2.4 | 二维密度图 | relationship / observations | 2 | [预览](generated/D2.4.png) · [配置](examples/D2.4.json) | [源码](recipes/D2.4_二维密度图.py) · [来源预览1](previews/D2.4_二维密度图.png) |
| D3.1 | 相关矩阵连线图 | correlation / correlation | 2+ | [预览](generated/D3.1.png) · [配置](examples/D3.1.json) | [源码](recipes/D3.1_相关矩阵连线图.py) · [来源预览1](previews/D3.1_相关矩阵连线图_单三角.png) · [来源预览2](previews/D3.1_相关矩阵连线图_双三角.png) |
| D3.4 | 相关系数图带显著性标记 | correlation / correlation | 2+ | [预览](generated/D3.4.png) · [配置](examples/D3.4.json) | [源码](recipes/D3.4_相关系数图.py) · [来源预览1](previews/D3.4_相关系数图.png) |
| D3.5 | 相关系数棒棒糖图 | correlation / correlation-summary | 2+ | [预览](generated/D3.5.png) · [配置](examples/D3.5.json) | [源码](recipes/D3.5_相关系数棒棒糖图.py) · [来源预览1](previews/D3.5_相关系数棒棒糖图.png) |
| D4.1 | 森林图 | effects / intervals | 1+ | [预览](generated/D4.1.png) · [配置](examples/D4.1.json) | [源码](recipes/D4.1_森林图.py) · [来源预览1](previews/D4.1_森林图.png) |
| D4.3 | 火山图 | screening / effect-p | 2 | [预览](generated/D4.3.png) · [配置](examples/D4.3.json) | [源码](recipes/D4.3_火山图.py) · [来源预览1](previews/D4.3_火山图.png) |
| D5.4 | 处理时点趋势图 | time / time-series | 2+ | [预览](generated/D5.4.png) · [配置](examples/D5.4.json) | [源码](recipes/D5.4_处理时点趋势图.py) · [来源预览1](previews/D5.4_处理时点趋势图.png) |
| D6.1 | SHAP摘要蜜蜂图 | attribution / shap | 2+ | [预览](generated/D6.1.png) · [配置](examples/D6.1.json) | [源码](recipes/D6.1_SHAP摘要蜜蜂图.py) · [来源预览1](previews/D6.1_SHAP摘要蜜蜂图.png) |
| D6.2 | 特征重要性图 | ranking / importance | 1+ | [预览](generated/D6.2.png) · [配置](examples/D6.2.json) | [源码](recipes/D6.2_特征重要性图.py) · [来源预览1](previews/D6.2_特征重要性图.png) |
| D6.3 | SHAP矩阵热图 | attribution / shap | 2+ | [预览](generated/D6.3.png) · [配置](examples/D6.3.json) | [源码](recipes/D6.3_SHAP矩阵热图.py) · [来源预览1](previews/D6.3_SHAP矩阵热图.png) |
| D6.4 | 主效应与交互效应分解图 | composition / decomposition | 2+ | [预览](generated/D6.4.png) · [配置](examples/D6.4.json) | [源码](recipes/D6.4_主效应与交互效应分解图.py) · [来源预览1](previews/D6.4_主效应与交互效应分解图.png) |
| D6.5 | 特征交互强度矩阵 | interaction / interaction | 2+ | [预览](generated/D6.5.png) · [配置](examples/D6.5.json) | [源码](recipes/D6.5_特征交互强度矩阵.py) · [来源预览1](previews/D6.5_特征交互强度矩阵.png) |
| D6.6 | 特征交互网络图 | interaction / interaction | 2+ | [预览](generated/D6.6.png) · [配置](examples/D6.6.json) | [源码](recipes/D6.6_特征交互网络图.py) · [来源预览1](previews/D6.6_特征交互网络图.png) |
| D6.7 | 模型性能诊断面板 | prediction / prediction | 2+ | [预览](generated/D6.7.png) · [配置](examples/D6.7.json) | [源码](recipes/D6.7_模型性能诊断面板.py) · [来源预览1](previews/D6.7_模型性能诊断面板.png) |
| D6.11 | 特征依赖图 | attribution / shap | 2+ | [预览](generated/D6.11.png) · [配置](examples/D6.11.json) | [源码](recipes/D6.11_特征依赖图.py) · [来源预览1](previews/D6.11_特征依赖图.png) |
| D6.12 | 径向占比图 | composition / composition | 1+ | [预览](generated/D6.12.png) · [配置](examples/D6.12.json) | [源码](recipes/D6.12_径向占比图.py) · [来源预览1](previews/D6.12_径向占比图.png) |
| D6.13 | SHAP叠加摘要图 | attribution / shap | 2+ | [预览](generated/D6.13.png) · [配置](examples/D6.13.json) | [源码](recipes/D6.13_SHAP叠加摘要图.py) · [来源预览1](previews/D6.13_SHAP叠加摘要图.png) |
| D6.14 | 真值与预测值对照图 | prediction / prediction | 2+ | [预览](generated/D6.14.png) · [配置](examples/D6.14.json) | [源码](recipes/D6.14_真值与预测值对照图.py) · [来源预览1](previews/D6.14_真值与预测值对照图.png) |
| D6.15 | 拟合散点图 | prediction / prediction | 2+ | [预览](generated/D6.15.png) · [配置](examples/D6.15.json) | [源码](recipes/D6.15_拟合散点图.py) · [来源预览1](previews/D6.15_拟合散点图.png) |
| D6.16 | 环形占比图 | composition / composition | 1+ | [预览](generated/D6.16.png) · [配置](examples/D6.16.json) | [源码](recipes/D6.16_环形占比图.py) · [来源预览1](previews/D6.16_环形占比图.png) |
| D8.7 | 主图加网格 | attribution / shap | 2+ | [预览](generated/D8.7.png) · [配置](examples/D8.7.json) | [源码](recipes/D8.7_主图加网格.py) · [来源预览1](previews/D8.7_主图加网格.png) |
| D8.8 | 三栏带侧色条 | attribution / shap | 2+ | [预览](generated/D8.8.png) · [配置](examples/D8.8.json) | [源码](recipes/D8.8_三栏带侧色条.py) · [来源预览1](previews/D8.8_三栏带侧色条.png) |
| D8.12 | 二上一下三联图 | spatial / geographic | 2+ | [预览](generated/D8.12.png) · [配置](examples/D8.12.json) | [源码](recipes/D8.12_二上一下三联图.py) · [来源预览1](previews/D8.12_二上一下三联图.png) |
| D9.1 | 面量图 | spatial / geographic | 1+ | [预览](generated/D9.1.png) · [配置](examples/D9.1.json) | [源码](recipes/D9.1_面量图.py) · [来源预览1](previews/D9.1_面量图_全国_市级_叠省界.png) · [来源预览2](previews/D9.1_面量图_全国_省级.png) · [来源预览3](previews/D9.1_面量图_江苏省_市级.png) |
| D9.2 | 格网地图 | spatial / grid-geographic | 1+ | [预览](generated/D9.2.png) · [配置](examples/D9.2.json) | [源码](recipes/D9.2_格网地图.py) · [来源预览1](previews/D9.2_格网地图_全国_省级.png) · [来源预览2](previews/D9.2_格网地图_广东省_市级.png) · [来源预览3](previews/D9.2_格网地图_江苏省_市级.png) |
| D9.3 | 空间散点图 | spatial / coordinates | 2+ | [预览](generated/D9.3.png) · [配置](examples/D9.3.json) | [源码](recipes/D9.3_空间散点图.py) · [来源预览1](previews/D9.3_空间散点图.png) |
| N1 | 时序响应与区间带 | time / time-series | 2+ | [预览](generated/N1.png) · [配置](examples/N1.json) |  |
| N2 | 时空热图与等值线 | spatiotemporal / field | 3 | [预览](generated/N2.png) · [配置](examples/N2.json) |  |
| N3 | 多时刻剖面对比 | profiles / profiles | 2+ | [预览](generated/N3.png) · [配置](examples/N3.json) |  |
| N4 | 网格收敛与误差阶 | convergence / convergence | 2+ | [预览](generated/N4.png) · [配置](examples/N4.json) |  |
| N5 | 参数扰动响应 | sensitivity / perturbation | 2+ | [预览](generated/N5.png) · [配置](examples/N5.json) |  |
| N6 | 灵敏度排序 | sensitivity / sensitivity | 1+ | [预览](generated/N6.png) · [配置](examples/N6.json) |  |
| N7 | 算法性能对比 | performance / performance | 1+ | [预览](generated/N7.png) · [配置](examples/N7.json) |  |
| N8 | 多目标权衡与已知 Pareto 前沿 | optimization / objectives | 2 | [预览](generated/N8.png) · [配置](examples/N8.json) |  |

## 保留的待扩展图型

以下仅为选型思路。它们尚无本版生成入口。

| ID | 图型 | 所需数据 |
|---|---|---|
| D1.1 | 直方图加核密度 | 单变量数值列 |
| D1.2 | 箱线图或小提琴图 | 分组标签与数值列 |
| D1.3 | 点云分布 | 个体效应与分组标签 |
| D1.4 | 山脊图 | 多组数值列 |
| D1.5 | 残差诊断图 | 拟合值与残差 |
| D2.1 | 散点加边缘分布 | 实际值、预测值、分组 |
| D2.2 | 散点矩阵 | 多变量数值列 |
| D2.3 | 气泡图 | 三个数值列 |
| D3.2 | 聚类热图 | 相关矩阵 |
| D3.3 | 分组热图 | 相关矩阵与分组 |
| D4.2 | 系数点阵图 | 多模型系数与区间 |
| D4.4 | 贡献分解图 | 各成分数值 |
| D5.1 | 趋势线图 | 时间列与分组列 |
| D5.2 | 事件研究图 | 相对期与系数 |
| D5.3 | 分年系数图 | 年份与系数 |
| D6.8 | 雷达图 | 多维度标准化值 |
| D6.9 | 平行坐标图 | 多变量数值列 |
| D6.10 | 降维投影图 | 高维特征矩阵 |
| D7.1 | 网络图 | 节点表与边表 |
| D7.2 | 桑基图 | 来源、去向、数量 |
| D7.3 | 弦图 | 组间流量矩阵 |
| D8.1 | 三图并列 | 三张子图 |
| D8.2 | 主图加双小图 | 一主两辅子图 |
| D8.3 | 二乘二网格 | 四张子图 |
| D8.4 | 上下分区 | 两张子图 |
| D8.5 | 嵌套放大 | 主图与局部范围 |
| D8.6 | 双轴图 | 两组不同量纲数据 |
| D8.9 | 双图并列 | 两张子图 |
| D8.10 | 等权网格 | 四至八张子图 |
| D8.11 | 分面网格 | 分组标签与多变量数值列 |
