# 数据输入与输出合同

## 基础配置

type 为图型 ID，data.path 引用 CSV、JSON 或 NPZ，columns 将本场字段映射为标准字段。也可直接提供 values 对象。路径相对配置文件，NPZ 禁止 pickle。demo 配置显式使用 mode=demo，正式配置缺省为 formal。示例目录中的所有配置均为合成演示。

```json
{
  "type": "N1",
  "data": {"path": "response.csv", "columns": {"x": "time_h", "y": "temperature_K", "group": "method"}},
  "options": {"width_mm": 180, "height_mm": 100, "xlabel": "t / h", "ylabel": "T / K", "preview": true},
  "output": "response.svg"
}
```

CSV 的首行须为唯一列名。JSON 为列或数组的对象，NPZ 为同名数组。data.path 与 values 二选一。不得把训练测试标签、效应量、贡献值或区间仅因都是数字而混用。

每个图型的完整字段见 plot_data.py show ID 的 input_contract，examples/ID.json 给出可解析的数组形状。n 为观测数，p 为特征或比较对象数。

| 输入族 | 标准字段 |
|---|---|
| 原始分布 | value[n]，可选 group[n] |
| 联合分布 | x[n]、y[n] |
| 相关矩阵 | matrix[p,p]、labels[p]，须对称并位于负一至一；连线可附 links 的 source/target/weight |
| 点估计与区间 | estimate[p]、lower[p]、upper[p]、labels[p]，options.interval_kind 必填，说明区间口径 |
| 效应筛查 | effect[n]、p[n]，p 须大于零且不大于一；options.effect_threshold、p_threshold、p_kind 必填，p_kind 为 raw 或 adjusted，后者还须 adjustment_method |
| 时序或剖面 | x[n]、y[n]，可选 group、lower、upper；D5.4 还须 options.event |
| 排序、构成、性能 | value[p]、labels[p]；构成必须非负且总和为正 |
| SHAP | shap_values[n,p]、feature_values[n,p]、labels[p]；D6.3 加 model_output[n] |
| 分解 | main[p]、interaction[p]、labels[p] |
| 交互矩阵与网络 | 对称 matrix[p,p]、labels[p]，网络阈值由 options.edge_threshold 声明 |
| 预测 | actual[n]、predicted[n]，可选 x[n]、group[n] |
| 时空场 | x[nx]、y[ny]、z[ny,nx]，两个坐标均严格单调 |
| 多目标 | x[n]、y[n]，可选编程手已确定的布尔 is_pareto[n] |
| 区域地图 | geo_id[p]、value[p]，顶层 geojson 指向授权 GeoJSON；D8.12 加 value_b[p] |
| 地理格网 | x[p]、y[p]、value[p]、labels[p]，格网位置由输入提供 |
| 空间散点 | longitude[n]、latitude[n]，可选 value[n] |

所有数值须有限。时序 y、lower、upper 可用空值表示缺测，折线保留断点。点估计与区间上下界分别保留，绘图不把输入区间替换成正态近似。显著性、重抽样与 SHAP 估计由分析程序提供。正步长与正误差才能进入收敛图的对数坐标。

## options

width_mm、height_mm 控制物理尺寸；font_size 默认九磅；xlabel、ylabel、color_label 说明变量和单位。cmap、vmin、vmax、center、color_scale 按具体图型使用。variant=kde 为二维密度启用 SciPy KDE，缺省为六边形计数。SHAP 依赖图的 smooth=true 才启用 Statsmodels LOWESS，smooth_fraction 指定窗口比例。

style=team 使用项目配色和字体，style=science 先加载可选 SciencePlots 的 science 与 no-latex 样式，再统一团队字体及输出设置。安装 requirements-style.txt 后启用，默认绘图不依赖 SciencePlots。

preview 默认生成 PNG，pdf=true 另存 PDF。svg_fonts=none 保留文本，svg_fonts=path 保持字形外观；前者依赖接收端字体。输出含 SVG、可选预览和 metadata.json，记录输入哈希、参数、变换、方法、库版本、实际字体与警告。重复更新指定原文件时使用 --replace。源输入与插件安装目录受输出保护。

地图依赖 GeoPandas、Shapely、PyProj。GeoJSON 区域 ID 与数据 ID 须一一匹配。原 CRS 用 geo_crs 声明，projection 为目标投影；地理格网须提供已经确认的位置，不自动假装地理邻接。示例只使用合成矩形地块，不是现实行政区地图。来源项目的边界资料在本地迁移档案中保留，使用时核实来源和分发范围后指定路径。

## 原配方与参数化实现

recipes 保留来源项目的全部 28 份 Python 原件，reference-svg 和 previews 保存其实际成图，含单三角、双三角等变体。它们供参考或复制后修改，部分默认 main 会生成模拟数据或依赖旧目录。plot_data.py 是独立的参数化实现，以 generated 中的实际预览为准，不宣称复现原配方的全部附加图形。source-guides 是原规范存档，本版执行规则以当前 Skill 与 references 为准。
