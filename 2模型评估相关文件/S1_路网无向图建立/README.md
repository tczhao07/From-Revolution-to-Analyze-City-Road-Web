# S1 路网无向图建立

## 环境安装
建议在当前项目使用的 Python 环境中执行：

```powershell
python -m pip install -r requirements.txt
```

## 运行
```powershell
python main.py
```

输入以下任一名称：
- `newyork`
- `london`
- `paris`
- `tokyo`
- `shanghai`

也可以输入完整地名，例如 `Palo Alto, California, USA`。

## 输出
JSON 文件写入 `output/`，OSMnx HTTP 缓存写入项目内 `cache/`。

## 第一版速度估算约定
- 优先使用 OSM 的 `maxspeed` 标签。
- 缺少限速标签时，按 `network_builder.py` 中的 highway 道路等级速度表估算。
- 单位：速度 km/h、长度 m、通行时间 s。
- 当前属于第一阶段的统一近似模型，不代表实时交通速度。

## 图结构约定
- 获取时使用 OSMnx `network_type="drive"`。
- 最终图为无向多重图，平行道路保留在 `edges`。
- `nodes[].neighbors` 对同一邻居只保留最短通行时间，便于后续最短路与可达性计算。
- 当前城市地理边界由 Nominatim/OSMnx 地名查询决定；它不自动等同于论文最终定义的连续建成区边界。
