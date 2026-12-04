"""
程序三：节点连通指数空间可视化

功能：
1. 手动输入程序二输出的 JSON 文件绝对路径；
2. 读取 nodes 中的 x、y、Ci；
3. 以全部节点经纬度的平均值为原点，进行平移中心化；
4. 将经纬度视为平面坐标，不进行投影转换；
5. 绘制三维散点图：(X, Y, Ci)；
6. 三个坐标轴的显示范围均在数据极差两端各扩展 25%；
7. 将图片保存到输入 JSON 文件所在目录，并显示图像。

依赖：
    pip install matplotlib

输入 JSON 示例：
{
  "metadata": {
    "city": "Shanghai",
    "source": "OpenStreetMap",
    "time_threshold": 900,
    "time_threshold_minutes": 15,
    "metric": "Ci"
  },
  "nodes": [
    {"id": 1001, "x": 121.4737, "y": 31.2304, "Ci": 125},
    {"id": 1002, "x": 121.4745, "y": 31.2310, "Ci": 138}
  ]
}
"""

import json
import math
import re
from pathlib import Path

import matplotlib.pyplot as plt


def read_json_file():
    """让用户输入 JSON 绝对路径并读取文件。"""
    while True:
        raw_path = input("请输入程序二输出的 JSON 文件绝对路径：").strip()

        # 兼容用户从资源管理器复制路径时带上的引号
        raw_path = raw_path.strip('"').strip("'")
        file_path = Path(raw_path).expanduser()

        if not raw_path:
            print("路径不能为空，请重新输入。\n")
            continue

        if not file_path.is_absolute():
            print("请输入绝对路径，而不是相对路径。\n")
            continue

        if not file_path.exists():
            print("文件不存在，请检查路径。\n")
            continue

        if not file_path.is_file():
            print("输入路径不是一个文件，请重新输入。\n")
            continue

        try:
            with file_path.open("r", encoding="utf-8-sig") as file:
                data = json.load(file)
            return file_path, data
        except json.JSONDecodeError as error:
            print(f"JSON 格式错误：{error}\n")
        except OSError as error:
            print(f"读取文件失败：{error}\n")


def validate_and_extract(data):
    """检查 JSON 结构并提取节点坐标及连通指数。"""
    if not isinstance(data, dict):
        raise ValueError("JSON 最外层必须是一个对象。")

    metadata = data.get("metadata", {})
    nodes = data.get("nodes")

    if not isinstance(metadata, dict):
        raise ValueError("metadata 必须是一个 JSON 对象。")

    if not isinstance(nodes, list) or not nodes:
        raise ValueError("nodes 必须是非空数组。")

    x_values = []
    y_values = []
    ci_values = []
    node_ids = []

    for index, node in enumerate(nodes):
        if not isinstance(node, dict):
            raise ValueError(f"第 {index + 1} 个节点不是 JSON 对象。")

        try:
            x = float(node["x"])
            y = float(node["y"])
            ci = float(node["Ci"])
        except KeyError as error:
            raise ValueError(
                f"第 {index + 1} 个节点缺少必要字段：{error}"
            ) from error
        except (TypeError, ValueError) as error:
            raise ValueError(
                f"第 {index + 1} 个节点的 x、y 或 Ci 不是有效数值。"
            ) from error

        if not all(math.isfinite(value) for value in (x, y, ci)):
            raise ValueError(
                f"第 {index + 1} 个节点包含 NaN 或无穷大，无法绘图。"
            )

        x_values.append(x)
        y_values.append(y)
        ci_values.append(ci)
        node_ids.append(node.get("id", index + 1))

    return metadata, x_values, y_values, ci_values, node_ids


def center_coordinates(x_values, y_values,size):
    """以所有节点经纬度的平均值为原点，对坐标进行平移。"""
    x_origin = sum(x_values) / len(x_values)
    y_origin = sum(y_values) / len(y_values)

    centered_x = [(x - x_origin) * size for x in x_values]
    centered_y = [(y - y_origin) * size for y in y_values]

    return centered_x, centered_y, x_origin, y_origin


def calculate_axis_limits(values, zero_range_padding):
    """
    计算坐标轴范围：
    数据极差两端分别扩展极差的 25%。

    如果数据极差为 0，则使用 zero_range_padding 作为两侧留白，
    避免坐标轴范围退化。
    """
    value_min = min(values)
    value_max = max(values)
    data_range = value_max - value_min

    if data_range == 0:
        padding = zero_range_padding
    else:
        padding = data_range * 0.25

    return value_min - padding, value_max + padding


def safe_filename(text):
    """将城市名称转换为适合文件名的字符串。"""
    text = str(text).strip()
    text = re.sub(r'[\\/:*?"<>|]+', "_", text)
    return text or "city"


def plot_3d(
    file_path,
    metadata,
    centered_x,
    centered_y,
    ci_values,
    node_ids,
    x_origin,
    y_origin,
):
    """绘制并保存三维节点连通指数散点图。"""
    city = metadata.get("city", "Unknown City")
    time_threshold = metadata.get("time_threshold_minutes")

    if time_threshold is None:
        time_threshold = metadata.get("time_threshold")

    # X、Y 使用经纬度差值；Ci 使用节点连通指数
    x_limits = calculate_axis_limits(centered_x, 0.01)
    y_limits = calculate_axis_limits(centered_y, 0.01)
    z_limits = calculate_axis_limits(ci_values, 1.0)

    fig = plt.figure(figsize=(11, 8))
    ax = fig.add_subplot(111, projection="3d")

    scatter = ax.scatter(
        centered_x,
        centered_y,
        ci_values,
        c=ci_values,
        cmap="viridis",
        s=22,
        alpha=0.85,
        edgecolors="none",
    )

    colorbar = fig.colorbar(scatter, ax=ax, shrink=0.68, pad=0.10)
    colorbar.set_label("Node Connectivity Index (Ci)", fontsize=10)

    ax.set_xlabel("X (Longitude Difference)", labelpad=10)
    ax.set_ylabel("Y (Latitude Difference)", labelpad=10)
    ax.set_zlabel("Node Connectivity Index (Ci)", labelpad=10)

    if time_threshold is not None:
        title = f"{city} - 3D Spatial Distribution of Ci\n"
        title += f"Time Threshold: {time_threshold}"
    else:
        title = f"{city} - 3D Spatial Distribution of Ci"

    ax.set_title(title, pad=20)

    ax.set_xlim(x_limits)
    ax.set_ylim(y_limits)
    ax.set_zlim(z_limits)

    # 让三个方向的显示比例大致对应各自数据范围，避免图形被过度压扁
    axis_spans = (
        max(x_limits[1] - x_limits[0], 1e-12),
        max(y_limits[1] - y_limits[0], 1e-12),
        max(z_limits[1] - z_limits[0], 1e-12),
    )
    ax.set_box_aspect(axis_spans)

    ax.view_init(elev=28, azim=-58)
    ax.grid(True, alpha=0.35)

    # 保存到输入 JSON 文件所在目录
    city_name = safe_filename(city)
    output_path = Path(__file__).resolve().parent / f"{file_path.stem}_{city_name}_Ci_3D.png"

    fig.tight_layout()
    fig.savefig(output_path, dpi=300, bbox_inches="tight")

    print("\n========== 数据处理完成 ==========")
    print(f"城市：{city}")
    print(f"节点数量：{len(ci_values)}")
    print(f"中心原点（经度，纬度）：({x_origin:.8f}, {y_origin:.8f})")
    print(f"Ci 最小值：{min(ci_values):.4f}")
    print(f"Ci 最大值：{max(ci_values):.4f}")
    print(f"图片保存位置：{output_path}")
    print("==================================\n")

    plt.show()


def main():
    print("======================================")
    print("程序三：节点连通指数空间可视化")
    print("======================================\n")

    size = int(input("请输入放大比例："))

    try:
        file_path, data = read_json_file()

        metadata, x_values, y_values, ci_values, node_ids = (
            validate_and_extract(data)
        )

        centered_x, centered_y, x_origin, y_origin = center_coordinates(
            x_values, y_values, size
        )

        plot_3d(
            file_path=file_path,
            metadata=metadata,
            centered_x=centered_x,
            centered_y=centered_y,
            ci_values=ci_values,
            node_ids=node_ids,
            x_origin=x_origin,
            y_origin=y_origin,
        )

    except (ValueError, TypeError) as error:
        print(f"\n数据处理失败：{error}")
    except Exception as error:
        print(f"\n程序运行时发生错误：{error}")


if __name__ == "__main__":
    main()
