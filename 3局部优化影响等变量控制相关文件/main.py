
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
城市路网简化模型分析程序

功能：
1. 运行后手动输入统一 JSON 文件的绝对路径；
2. 读取节点坐标、Ci 和人口分布函数；
3. 根据人口分布函数计算各节点人口权重；
4. 计算整体效率 E、相对效率、节点总数、边总数和平均 Ci；
5. 绘制三维节点连通指数空间分布图；
6. 将计算结果和图片统一保存到 main.py 同级的 output 文件夹。

输入 JSON 结构：
{
    "metadata": {
        "city": "Shanghai",
        "time_threshold": 300,
        "directed": false,
        "edge_count": 100
    },
    "population_function": {
        "type": "gaussian_mixture",
        "components": [
            {
                "center": [121.43, 31.19],
                "sigma_km": 2.0,
                "amplitude": 1.0
            }
        ]
    },
    "nodes": [
        {"id": 1, "x": 121.431, "y": 31.179, "Ci": 100},
        {"id": 2, "x": 121.440, "y": 31.185, "Ci": 200}
    ]
}

依赖：
    pip install matplotlib
"""

import json
import math
import re
from pathlib import Path

import matplotlib.pyplot as plt


EARTH_RADIUS_KM = 6371.0088


# ============================================================
# 1. 文件读取
# ============================================================

def read_json_file():
    """让用户输入 JSON 绝对路径并读取文件。"""

    while True:
        raw_path = input(
            "请输入统一 JSON 文件的绝对路径："
        ).strip()

        raw_path = raw_path.strip('"').strip("'")

        if not raw_path:
            print("路径不能为空，请重新输入。\n")
            continue

        file_path = Path(raw_path).expanduser()

        if not file_path.is_absolute():
            print("请输入绝对路径。\n")
            continue

        if not file_path.exists():
            print("文件不存在，请检查路径。\n")
            continue

        if not file_path.is_file():
            print("输入路径不是一个文件。\n")
            continue

        try:
            with file_path.open(
                "r", encoding="utf-8-sig"
            ) as file:
                data = json.load(file)

            return file_path.resolve(), data

        except json.JSONDecodeError as error:
            print(f"JSON 格式错误：{error}\n")

        except OSError as error:
            print(f"文件读取失败：{error}\n")


# ============================================================
# 2. 数据验证
# ============================================================

def validate_data(data):
    """检查 JSON 数据结构及必要字段。"""

    if not isinstance(data, dict):
        raise ValueError("JSON 最外层必须是一个对象。")

    if not isinstance(data.get("metadata"), dict):
        raise ValueError("metadata 必须是一个 JSON 对象。")

    if not isinstance(data.get("population_function"), dict):
        raise ValueError("缺少有效的 population_function。")

    nodes = data.get("nodes")

    if not isinstance(nodes, list) or not nodes:
        raise ValueError("nodes 必须是非空数组。")

    seen_ids = set()

    for index, node in enumerate(nodes):

        if not isinstance(node, dict):
            raise ValueError(
                f"第 {index + 1} 个节点不是 JSON 对象。"
            )

        for key in ("id", "x", "y", "Ci"):
            if key not in node:
                raise ValueError(
                    f"第 {index + 1} 个节点缺少字段 {key}。"
                )

        if node["id"] in seen_ids:
            raise ValueError(
                f"节点 id 重复：{node['id']}"
            )

        seen_ids.add(node["id"])

        try:
            x = float(node["x"])
            y = float(node["y"])
            ci = float(node["Ci"])
        except (TypeError, ValueError):
            raise ValueError(
                f"节点 {node['id']} 的 x、y 或 Ci 不是有效数值。"
            )

        if not all(math.isfinite(v) for v in (x, y, ci)):
            raise ValueError(
                f"节点 {node['id']} 包含 NaN 或无穷大。"
            )

        if ci < 0:
            raise ValueError(
                f"节点 {node['id']} 的 Ci 不能小于 0。"
            )

    node_count = len(nodes)

    for node in nodes:
        if float(node["Ci"]) > node_count:
            raise ValueError(
                f"节点 {node['id']} 的 Ci={node['Ci']} "
                f"超过节点总数 n={node_count}，数据不符合模型定义。"
            )
    
    return True


# ============================================================
# 3. 人口分布函数
# ============================================================

def haversine_km(lon1, lat1, lon2, lat2):
    """计算两个经纬度坐标之间的球面距离，单位 km。"""

    lon1, lat1, lon2, lat2 = map(
        math.radians,
        (lon1, lat1, lon2, lat2)
    )

    dlon = lon2 - lon1
    dlat = lat2 - lat1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * EARTH_RADIUS_KM * math.asin(
        math.sqrt(a)
    )


def population_density(lon, lat, population_function):
    """计算指定位置的人口分布函数值。"""

    function_type = population_function.get("type")

    if function_type != "gaussian_mixture":
        raise ValueError(
            f"暂不支持人口函数类型：{function_type}"
        )

    components = population_function.get("components")

    if not isinstance(components, list) or not components:
        raise ValueError(
            "population_function.components 不能为空。"
        )

    density = 0.0

    for component in components:

        center = component.get("center")

        if not isinstance(center, list) or len(center) != 2:
            raise ValueError(
                "每个 component 的 center 必须为 [经度, 纬度]。"
            )

        center_lon = float(center[0])
        center_lat = float(center[1])
        sigma = float(component.get("sigma_km", 0))
        amplitude = float(component.get("amplitude", 1))

        if not all(math.isfinite(v) for v in (
            center_lon, center_lat, sigma, amplitude
        )):
            raise ValueError("人口函数参数必须为有限数值。")

        if sigma <= 0:
            raise ValueError("sigma_km 必须大于 0。")

        if amplitude < 0:
            raise ValueError("amplitude 不能小于 0。")

        distance = haversine_km(
            lon, lat, center_lon, center_lat
        )

        density += amplitude * math.exp(
            -(distance ** 2) / (2 * sigma ** 2)
        )

    return density


# ============================================================
# 4. 模型指标计算
# ============================================================

def calculate(data):
    """计算人口权重、整体效率及相关统计指标。"""

    nodes = data["nodes"]
    population_function = data["population_function"]

    density_values = [
        population_density(
            float(node["x"]),
            float(node["y"]),
            population_function
        )
        for node in nodes
    ]

    density_sum = sum(density_values)

    if density_sum <= 0:
        raise ValueError(
            "所有节点的人口函数值之和为 0，无法归一化。"
        )

    # 人口权重归一化
    weights = [
        value / density_sum
        for value in density_values
    ]

    ci_values = [
        float(node["Ci"])
        for node in nodes
    ]

    # 整体效率 E：人口权重加权平均
    efficiency_e = sum(
        weight * ci
        for weight, ci in zip(weights, ci_values)
    )

    node_count = len(nodes)

    average_ci = sum(ci_values) / node_count
    max_ci = max(ci_values)

    # 相对效率：以当前模型最大 Ci 为基准归一化
    if max_ci > 0:
        relative_efficiency = (
            efficiency_e / node_count * 100
        )
    else:
        relative_efficiency = 0.0

    # 保留原来的 E/n 计算值，供后续核对
    old_relative_value = (
        efficiency_e / node_count * 100
    )

    metadata = data["metadata"]

    if "edges" in data:
        if not isinstance(data["edges"], list):
            raise ValueError("edges 必须是数组。")

        edge_count = len(data["edges"])
        edge_count_source = "edges"

    elif "edge_count" in metadata:
        edge_count = int(metadata["edge_count"])

        if edge_count < 0:
            raise ValueError("edge_count 不能小于 0。")

        edge_count_source = "metadata.edge_count"

    else:
        edge_count = None
        edge_count_source = "not_provided"

    return {
        "city": metadata.get("city", "Unknown"),
        "node_count": node_count,
        "edge_count": edge_count,
        "edge_count_source": edge_count_source,
        "average_Ci": average_ci,
        "max_Ci": max_ci,
        "E": efficiency_e,
        "E_relative_percent": relative_efficiency,
        "old_E_div_n_percent": old_relative_value,
        "population_weight_sum": sum(weights),

        "nodes_detail": [
            {
                "id": node["id"],
                "population_density": density,
                "population_weight": weight,
                "Ci": float(node["Ci"])
            }
            for node, density, weight in zip(
                nodes, density_values, weights
            )
        ]
    }


# ============================================================
# 5. 三维坐标处理
# ============================================================

def center_coordinates(x_values, y_values, size):
    """以全部节点经纬度平均值为原点，平移并放大坐标。"""

    x_origin = sum(x_values) / len(x_values)
    y_origin = sum(y_values) / len(y_values)

    centered_x = [
        (x - x_origin) * size
        for x in x_values
    ]

    centered_y = [
        (y - y_origin) * size
        for y in y_values
    ]

    return centered_x, centered_y, x_origin, y_origin


def calculate_axis_limits(values, zero_range_padding):
    """坐标轴两端各扩展数据极差的 25%。"""

    value_min = min(values)
    value_max = max(values)

    data_range = value_max - value_min

    if data_range == 0:
        padding = zero_range_padding
    else:
        padding = data_range * 0.25

    return (
        value_min - padding,
        value_max + padding
    )


# ============================================================
# 6. 三维可视化
# ============================================================

def safe_filename(text):
    """将城市名称转换为适合文件名的字符串。"""

    text = str(text).strip()

    text = re.sub(
        r'[\\/:*?"<>|]+',
        "_",
        text
    )

    return text or "city"


def make_visualization(
    output_path,
    metadata,
    centered_x,
    centered_y,
    ci_values,
    x_origin,
    y_origin,
    size
):
    """绘制三维节点连通指数空间分布图。"""

    city = metadata.get("city", "Unknown City")

    time_threshold = metadata.get(
        "time_threshold_minutes"
    )

    if time_threshold is None:
        time_threshold = metadata.get(
            "time_threshold"
        )

    # 坐标轴范围
    x_limits = calculate_axis_limits(
        centered_x, 0.01
    )

    y_limits = calculate_axis_limits(
        centered_y, 0.01
    )

    z_limits = calculate_axis_limits(
        ci_values, 1.0
    )

    fig = plt.figure(figsize=(11, 8))

    ax = fig.add_subplot(
        111,
        projection="3d"
    )

    scatter = ax.scatter(
        centered_x,
        centered_y,
        ci_values,
        c=ci_values,
        cmap="viridis",
        s=22,
        alpha=0.85,
        edgecolors="none"
    )

    colorbar = fig.colorbar(
        scatter,
        ax=ax,
        shrink=0.68,
        pad=0.10
    )

    colorbar.set_label(
        "Node Connectivity Index (Ci)",
        fontsize=10
    )

    ax.set_xlabel(
        "X (Longitude Difference)",
        labelpad=10
    )

    ax.set_ylabel(
        "Y (Latitude Difference)",
        labelpad=10
    )

    ax.set_zlabel(
        "Node Connectivity Index (Ci)",
        labelpad=10
    )

    title = (
        f"{city} - 3D Spatial Distribution of Ci"
    )

    if time_threshold is not None:
        title += f"\nTime Threshold: {time_threshold}"

    ax.set_title(title, pad=20)

    ax.set_xlim(x_limits)
    ax.set_ylim(y_limits)
    ax.set_zlim(z_limits)

    # 根据三个坐标轴的实际跨度调整显示比例
    axis_spans = (
        max(x_limits[1] - x_limits[0], 1e-12),
        max(y_limits[1] - y_limits[0], 1e-12),
        max(z_limits[1] - z_limits[0], 1e-12)
    )

    ax.set_box_aspect(axis_spans)

    ax.view_init(
        elev=28,
        azim=-58
    )

    ax.grid(True, alpha=0.35)

    fig.tight_layout()

    fig.savefig(
        output_path,
        dpi=300,
        bbox_inches="tight"
    )

    plt.show()

    plt.close(fig)

    print("\n========== 三维可视化完成 ==========")
    print(f"城市：{city}")
    print(f"节点数量：{len(ci_values)}")
    print(
        f"中心原点（经度，纬度）："
        f"({x_origin:.8f}, {y_origin:.8f})"
    )
    print(f"放大比例：{size}")
    print(f"Ci 最小值：{min(ci_values):.4f}")
    print(f"Ci 最大值：{max(ci_values):.4f}")
    print(f"图片保存位置：{output_path}")
    print("====================================\n")


# ============================================================
# 7. 主程序
# ============================================================

def main():

    print("=" * 45)
    print("城市路网简化模型分析程序")
    print("=" * 45)

    try:
        # 读取输入文件
        file_path, data = read_json_file()

        # 输入放大比例
        while True:
            try:
                size = float(
                    input("\n请输入坐标放大比例（例如 10000）：")
                )

                if not math.isfinite(size) or size <= 0:
                    print("放大比例必须是大于 0 的有限数值。\n")
                    continue

                break

            except ValueError:
                print("请输入有效数字。\n")

        # 数据验证
        validate_data(data)

        # 指标计算
        result = calculate(data)

        # 创建输出目录
        base_dir = Path(__file__).resolve().parent

        output_dir = base_dir / "output"

        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        # 使用输入文件名区分不同模型的结果
        prefix = file_path.stem

        result_path = (
            output_dir / f"{prefix}_results.json"
        )

        image_path = (
            output_dir / f"{prefix}_Ci_3D.png"
        )

        # 保存 JSON 结果
        with result_path.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                result,
                file,
                ensure_ascii=False,
                indent=4
            )

        # 提取绘图数据
        x_values = [
            float(node["x"])
            for node in data["nodes"]
        ]

        y_values = [
            float(node["y"])
            for node in data["nodes"]
        ]

        ci_values = [
            float(node["Ci"])
            for node in data["nodes"]
        ]

        # 坐标中心化
        centered_x, centered_y, x_origin, y_origin = (
            center_coordinates(
                x_values,
                y_values,
                size
            )
        )

        # 绘制三维图片
        make_visualization(
            output_path=image_path,
            metadata=data["metadata"],
            centered_x=centered_x,
            centered_y=centered_y,
            ci_values=ci_values,
            x_origin=x_origin,
            y_origin=y_origin,
            size=size
        )

        # 控制台输出
        print("\n========== 模型计算结果 ==========")

        print(f"研究区域：{result['city']}")
        print(f"节点总数：{result['node_count']}")

        if result["edge_count"] is None:
            print("边总数：未提供")
        else:
            print(f"边总数：{result['edge_count']}")

        print(f"Ci 平均值：{result['average_Ci']:.4f}")
        print(f"Ci 最大值：{result['max_Ci']:.4f}")

        print(f"整体效率 E：{result['E']:.6f}")

        print(
            "相对效率（E / Ci最大值）："
            f"{result['E_relative_percent']:.6f}%"
        )

        print(
            "原公式计算值（E / n × 100）："
            f"{result['old_E_div_n_percent']:.6f}"
        )

        print(
            "人口权重之和："
            f"{result['population_weight_sum']:.10f}"
        )

        print("\n输出文件：")
        print(f"计算结果：{result_path}")
        print(f"三维可视化：{image_path}")

        print("\n========== 程序运行完成 ==========")

    except (ValueError, TypeError, KeyError) as error:
        print(f"\n数据处理失败：{error}")

    except OSError as error:
        print(f"\n文件操作失败：{error}")

    except Exception as error:
        print(f"\n程序运行时发生错误：{error}")


if __name__ == "__main__":
    main()
