
import json
from pathlib import Path

import requests
import rasterio

# 1. 输入表二路径
table2_path = input("请输入表二 JSON 文件路径：").strip().strip('"')

with open(table2_path, "r", encoding="utf-8") as f:
    table2 = json.load(f)

nodes = table2["nodes"]

if not nodes:
    raise ValueError("表二中没有节点")

# 2. 提取研究范围
xmin = min(node["x"] for node in nodes)
xmax = max(node["x"] for node in nodes)
ymin = min(node["y"] for node in nodes)
ymax = max(node["y"] for node in nodes)

print(f"研究范围：{xmin}, {ymin}, {xmax}, {ymax}")

# 3. 构造 GeoJSON
polygon = {
    "type": "Polygon",
    "coordinates": [[
        [xmin, ymin],
        [xmax, ymin],
        [xmax, ymax],
        [xmin, ymax],
        [xmin, ymin]
    ]]
}

payload = {
    "geojson": polygon,
    "year": 2020,
    "resolution": "100m"
}

# 4. 请求 WorldPop
url = "https://api.worldpop.org/v3/raster"

response = requests.post(
    url,
    json=payload,
    timeout=120
)

if not response.ok:
    raise RuntimeError(response.text)

if "image/tiff" not in response.headers.get("Content-Type", ""):
    raise RuntimeError(
        f"返回内容不是 GeoTIFF：{response.text[:1000]}"
    )

# 5. 保存数据
output_dir = Path("data/population")
output_dir.mkdir(parents=True, exist_ok=True)

output_path = output_dir / "Shanghai_2020.tif"
output_path.write_bytes(response.content)

# 6. 检查栅格
with rasterio.open(output_path) as src:
    print("\n===== WorldPop 数据验证 =====")
    print("CRS:", src.crs)
    print("分辨率:", src.res)
    print("宽度:", src.width)
    print("高度:", src.height)
    print("波段数:", src.count)
    print("数据类型:", src.dtypes)
    print("NoData:", src.nodata)
    print("地理范围:", src.bounds)
    print("文件大小:", output_path.stat().st_size, "bytes")

print("\n下载与初步验证完成！")
