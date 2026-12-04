"""程序四：城市路网整体效率计算。"""
from __future__ import annotations

import json
from pathlib import Path

from config import WORLDPOP_YEAR
from efficiency import calculate_efficiency
from population import (
    download_population_raster,
    extract_node_population,
    get_bounds,
    identify_city,
    normalize_population_weights,
)


def load_table2(path_text: str) -> dict:
    path = Path(path_text).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"找不到表二 JSON 文件：{path}")
    try:
        with path.open("r", encoding="utf-8-sig") as file:
            data = json.load(file)
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON 文件格式错误：{exc}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("nodes"), list):
        raise ValueError("表二 JSON 顶层必须包含 nodes 数组。")
    if not data["nodes"]:
        raise ValueError("表二 nodes 数组为空。")
    return data


def main() -> None:
    print("=" * 58)
    print("程序四：城市路网整体效率计算")
    print(f"WorldPop Global2 R2025A v1 | 数据年份：{WORLDPOP_YEAR} | 约100m")
    print("=" * 58)

    table2_path = input("请输入表二 JSON 文件路径：").strip().strip('"').strip("'")
    if not table2_path:
        raise ValueError("未输入表二 JSON 文件路径。")

    table2 = load_table2(table2_path)
    nodes = table2["nodes"]
    metadata = table2.get("metadata", {})
    metadata_city = metadata.get("city") if isinstance(metadata, dict) else None

    bounds = get_bounds(nodes)
    west, south, east, north = bounds
    print("\n研究范围（经纬度）：")
    print(f"经度：{west:.8f} ~ {east:.8f}")
    print(f"纬度：{south:.8f} ~ {north:.8f}")

    print("\n正在根据研究范围中心点识别城市……")
    detected_city, detected_country = identify_city(bounds)
    city = detected_city or metadata_city or "unknown_area"
    if detected_city:
        print(f"自动识别结果：{detected_city}" + (f"，{detected_country}" if detected_country else ""))
    elif metadata_city:
        print(f"反向地理编码不可用，使用表二 metadata.city：{metadata_city}")
    else:
        print("城市名称识别失败；仍将按经纬度范围下载人口数据。")

    raster_path = download_population_raster(bounds, city)

    # 提取节点人口；没有有效人口像元的节点会被跳过
    node_populations = extract_node_population(nodes, raster_path)

    # 仅保留成功提取人口的节点
    valid_node_ids = {item["id"] for item in node_populations}
    valid_nodes = [
        node for node in nodes
        if node.get("id") in valid_node_ids
    ]

    # 基于有效节点重新归一化人口权重
    weighted_population = normalize_population_weights(node_populations)

    # 使用有效节点计算整体效率
    efficiency, relative_efficiency = calculate_efficiency(
        valid_nodes,
        weighted_population
    )

    print("\n" + "=" * 42)
    print("计算结果")
    print("=" * 42)
    print(f"节点总数 n：{len(nodes)}")
    print(f"有效节点数：{len(valid_nodes)}")
    print(f"忽略节点数：{len(nodes) - len(valid_nodes)}")
    print(f"整体效率 E：{efficiency:.8f}")
    print(f"相对效率 Ē：{relative_efficiency:.6f}%")
    print("\n计算完成。未生成中间结果文件。")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, RuntimeError, OSError) as error:
        print(f"\n程序终止：{error}")
        raise SystemExit(1)
