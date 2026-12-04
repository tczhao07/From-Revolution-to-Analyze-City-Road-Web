# Program4：城市路网整体效率计算

## 功能

读取程序二输出的表二 JSON，依据节点经纬度下载/复用 WorldPop 人口数量栅格，对每个节点周围的有效人口像元进行局部高斯加权平均，估计节点位置的人口函数值，计算归一化人口权重、整体效率和相对效率指数。

- 人口数据：WorldPop Global2 R2025A v1，2020 年，约 100m，Constrained population count。
- 栅格单位：每个像元的人口数量（people per pixel）。
- 坐标系：EPSG:4326。
- 研究范围：表二所有节点经纬度的最小外接矩形；为保证边缘节点也有完整平滑邻域，实际下载范围会在四周额外扩展 200m。
- 输入：运行时在终端手动输入表二 JSON 路径。
- 输出：终端；不生成中间计算结果文件。下载的人口 GeoTIFF 会缓存在 `data/population/`，以便重复运行时复用。

## 目录结构

```text
Program4/
├── main.py
├── config.py
├── population.py
├── efficiency.py
├── requirements.txt
├── README.md
└── data/
    └── population/       # 程序自动下载并缓存 GeoTIFF
```

## 安装

建议使用 Python 3.10 或更新版本。在 Program4 目录打开 PowerShell：

```powershell
python -m pip install -r requirements.txt
```

## 运行

```powershell
python main.py
```

随后粘贴表二 JSON 的完整路径，例如：

```text
C:\Users\用户名\...\output\city_connectivity.json
```

程序会根据节点坐标中心点尝试通过 OpenStreetMap Nominatim 反向地理编码识别城市名称。若地理编码服务不可用，会优先使用表二 `metadata.city`；城市识别不参与人口值提取，人口栅格始终由表二经纬度范围决定。

## 计算公式（与论文 v1 一致）

令节点 i 的人口函数值为 `D(x_i, y_i)`。程序以节点为中心，在搜索半径内对有效像元人口数进行高斯加权平均：

```text
K(d) = exp(-d² / (2σ²))
D(x_i, y_i) = sum(K(d_ij) * P_j) / sum(K(d_ij))
```

默认搜索半径为 200m，高斯标准差 σ 为 100m。随后按论文 v1 计算：

```text
u_i = D(x_i, y_i) / sum(D(x_j, y_j))
E   = sum(C_i * u_i)
Ē   = E / n * 100%
```

其中 `n` 为表二节点总数。相对效率公式已从论文 v1 的 Word 公式对象中核对，不是临时假设。

## 数据处理注意事项

1. 不再要求节点所在的单个像元必须有数据。程序会在节点周围 200m 内搜索有效像元，并进行高斯加权平均；下载范围会相应外扩 200m，避免边缘节点的搜索邻域被裁掉。
2. `NoData` 不参与平滑计算，不会被当作 0 人；真实人口值为 0 的有效像元仍参与计算。
3. 如果节点周围 200m 内完全没有有效像元，程序会报错提示；可在 `config.py` 调整搜索半径和高斯标准差。
4. 若所有节点估计人口值之和为 0，则无法归一化，程序会停止并提示。
5. 城市名称自动识别是反向地理编码结果，不等于严格的行政区边界识别。若研究范围跨越城市边界，应另行提供行政边界进行判定。
6. WorldPop 2020 数据适用于四个城市统一年份的横向比较，但它是模型估计栅格，不是逐栋建筑的实测人口。
7. 数据源：WorldPop Global2 R2025A v1，DOI: 10.5258/SOTON/WP00839，CC BY 4.0。正式论文中请按 WorldPop 推荐格式引用。

## 城市自动识别能做什么

程序使用表二经纬度范围的中心点请求 Nominatim，尝试识别城市/行政区及国家。这个结果仅用于显示和缓存文件命名。真正的栅格请求不依赖城市名称，因此即使识别失败，只要 WorldPop API 可用，计算仍可继续。
