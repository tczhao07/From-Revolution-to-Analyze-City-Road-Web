
import json
import math
import re
from pathlib import Path

import matplotlib.pyplot as plt


def read_json_file():
    """输入 JSON 绝对路径并读取文件。"""
    while True:
        raw_path = input("请输入程序二输出的 JSON 文件绝对路径：").strip()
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
            print("输入路径不是文件。\n")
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
    """检查 JSON 结构并提取 x、y、Ci。"""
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

    for index, node in enumerate(nodes):
        if not isinstance(node, dict):
            raise ValueError(f"第 {index + 1} 个节点不是 JSON 对象。")

        try:
            x = float(node["x"])
            y = float(node["y"])
            ci = float(node["Ci"])

        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(
                f"第 {index + 1} 个节点缺少有效的 x、y 或 Ci 数据。"
            ) from error

        if not all(math.isfinite(v) for v in (x, y, ci)):
            raise ValueError(
                f"第 {index + 1} 个节点包含 NaN 或无穷大。"
            )

        x_values.append(x)
        y_values.append(y)
        ci_values.append(ci)

    return metadata, x_values, y_values, ci_values


def calculate_axis_limits(values, zero_padding):
    """数据极差两端分别扩展 25%。"""
    value_min = min(values)
    value_max = max(values)

    data_range = value_max - value_min

    if data_range == 0:
        padding = zero_padding
    else:
        padding = data_range * 0.25

    return value_min - padding, value_max + padding


def safe_filename(text):
    """清理文件名中的非法字符。"""
    text = str(text).strip()
    text = re.sub(r'[\\/:*?"<>|]+', "_", text)
    return text or "city"


def plot_3d(file_path, metadata, x_values, y_values, ci_values):
    """绘制并保存三维节点连通指数散点图。"""

    city = metadata.get("city", "Unknown City")
    time_threshold = metadata.get("time_threshold_minutes")

    if time_threshold is None:
        time_threshold = metadata.get("time_threshold")

    # 直接使用输入的标准网格坐标，不进行任何转换
    x_limits = calculate_axis_limits(x_values, 1.0)
    y_limits = calculate_axis_limits(y_values, 1.0)
    z_limits = calculate_axis_limits(ci_values, 1.0)

    fig = plt.figure(figsize=(10, 10))
    ax = fig.add_subplot(111, projection="3d")

    scatter = ax.scatter(
        x_values,
        y_values,
        ci_values,
        c=ci_values,
        cmap="viridis",
        s=22,
        alpha=0.85,
        edgecolors="none"
    )

    colorbar = fig.colorbar(
        scatter, ax=ax, shrink=0.68, pad=0.10
    )
    colorbar.set_label("Node Connectivity Index (Ci)")

    ax.set_xlabel("X")
    ax.set_ylabel("Y")
    ax.set_zlabel("Node Connectivity Index (Ci)")

    # 图标题
    if time_threshold is not None:
        title = (
            f"{city} - 3D Spatial Distribution of Ci\n"
            f"Time Threshold: {time_threshold}"
        )
    else:
        title = f"{city} - 3D Spatial Distribution of Ci"

    ax.set_title(title, pad=20)

    # 坐标轴范围
    ax.set_xlim(x_limits)
    ax.set_ylim(y_limits)
    ax.set_zlim(z_limits)

    # 三个方向显示比例相同，整体呈立方体
    ax.set_box_aspect((1, 1, 1))

    # 观察角度
    ax.view_init(elev=28, azim=-58)

    ax.grid(True, alpha=0.35)

    # 保存至输入 JSON 文件所在目录
    city_name = safe_filename(city)

    output_path = (
        Path(__file__).resolve().parent /
        f"{file_path.stem}_{city_name}_Ci_3D.png"
    )

    fig.tight_layout()
    fig.savefig(output_path, dpi=300, bbox_inches="tight")

    print("\n========== 数据处理完成 ==========")
    print(f"城市：{city}")
    print(f"节点数量：{len(ci_values)}")
    print(f"X 范围：{min(x_values):.4f} ~ {max(x_values):.4f}")
    print(f"Y 范围：{min(y_values):.4f} ~ {max(y_values):.4f}")
    print(f"Ci 最小值：{min(ci_values):.4f}")
    print(f"Ci 最大值：{max(ci_values):.4f}")
    print(f"图片保存位置：{output_path}")
    print("==================================\n")

    plt.show()
    plt.close(fig)


def main():
    print("======================================")
    print("程序三：节点连通指数空间可视化")
    print("======================================\n")

    try:
        file_path, data = read_json_file()

        metadata, x_values, y_values, ci_values = (
            validate_and_extract(data)
        )

        plot_3d(
            file_path,
            metadata,
            x_values,
            y_values,
            ci_values
        )

    except (ValueError, TypeError) as error:
        print(f"\n数据处理失败：{error}")

    except Exception as error:
        print(f"\n程序运行时发生错误：{error}")


if __name__ == "__main__":
    main()
