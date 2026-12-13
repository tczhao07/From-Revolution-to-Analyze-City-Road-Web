
import json
from pathlib import Path


# ============================================================
# 1. 模型参数
# ============================================================

ROWS = 60
COLUMNS = 60

SPACING = 1.0
TRAVEL_TIME = 60.0

TIME_THRESHOLD = 300


# ============================================================
# 2. 节点编号函数
# ============================================================

def get_node_id(row, col):
    """根据行列坐标获取节点编号，从 1 开始。"""
    return row * COLUMNS + col + 1


# ============================================================
# 3. 建立节点与边
# ============================================================

def generate_grid():

    nodes = []
    edges = []

    for row in range(ROWS):
        for col in range(COLUMNS):

            node_id = get_node_id(row, col)

            # 以原点为中心建立坐标
            x = (col - (COLUMNS - 1) / 2) * SPACING
            y = (row - (ROWS - 1) / 2) * SPACING

            neighbors = []

            # 左侧节点
            if col > 0:
                neighbors.append({
                    "id": get_node_id(row, col - 1),
                    "travel_time": TRAVEL_TIME
                })

            # 右侧节点
            if col < COLUMNS - 1:
                neighbors.append({
                    "id": get_node_id(row, col + 1),
                    "travel_time": TRAVEL_TIME
                })

            # 下方节点
            if row > 0:
                neighbors.append({
                    "id": get_node_id(row - 1, col),
                    "travel_time": TRAVEL_TIME
                })

            # 上方节点
            if row < ROWS - 1:
                neighbors.append({
                    "id": get_node_id(row + 1, col),
                    "travel_time": TRAVEL_TIME
                })

            nodes.append({
                "id": node_id,
                "x": x,
                "y": y,
                "neighbors": neighbors
            })

            # edges 中每条无向边只记录一次
            # 仅记录右侧和上方连接

            if col < COLUMNS - 1:
                edges.append({
                    "source": node_id,
                    "target": get_node_id(row, col + 1),
                    "travel_time": TRAVEL_TIME
                })

            if row < ROWS - 1:
                edges.append({
                    "source": node_id,
                    "target": get_node_id(row + 1, col),
                    "travel_time": TRAVEL_TIME
                })

    return nodes, edges


# ============================================================
# 4. 构建 JSON 数据
# ============================================================

def build_json(nodes, edges):

    return {
        "metadata": {
            "city": "Expanded_Grid_60x60",
            "source": "Synthetic_Model",
            "model": "node_count_expansion",

            "description": (
                "60x60 orthogonal grid; horizontal and vertical "
                "adjacent nodes are connected; "
                "no diagonal or long-range edges."
            ),

            "node_count": len(nodes),
            "edge_count": len(edges),

            "grid_rows": ROWS,
            "grid_columns": COLUMNS,

            "coordinate_system": (
                "Cartesian; center at (0, 0); unit spacing"
            ),

            "coordinate_range": {
                "x": [-29.5, 29.5],
                "y": [-29.5, 29.5]
            },

            "directed": False,
            "graph_type": "undirected_simple_graph",

            "weight": "travel_time_seconds",
            "edge_length_unit": "grid_unit",
            "travel_time_unit": "second",

            "assumed_travel_time_per_unit_edge": TRAVEL_TIME,

            "time_threshold": TIME_THRESHOLD,
            "time_threshold_minutes": 5,

            "population_distribution": {
                "type": "uniform",
                "description": (
                    "Uniform population weights; population "
                    "weights are not included in this S1-compatible "
                    "input and will be assigned in the later "
                    "efficiency stage."
                )
            },

            "notes": (
                "Input format is compatible with S2 connectivity "
                "calculation: nodes[].neighbors[].travel_time "
                "is in seconds. Every undirected edge is represented "
                "symmetrically in the neighbor lists and once in edges."
            )
        },

        "nodes": nodes,
        "edges": edges
    }


# ============================================================
# 5. 保存 JSON
# ============================================================

def save_json(data, output_path):

    path = Path(output_path).expanduser()

    if not path.is_absolute():
        raise ValueError("输出路径必须为绝对路径")

    if path.suffix.lower() != ".json":
        raise ValueError("输出文件必须使用 .json 后缀")

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as f:
        json.dump(
            data,
            f,
            ensure_ascii=False,
            indent=2
        )

    return path


# ============================================================
# 6. 主程序
# ============================================================

def main():

    print("=" * 50)
    print("60×60 城市路网生成程序")
    print("=" * 50)

    output_path = input(
        "请输入 JSON 输出文件的绝对路径："
    ).strip().strip('"')

    nodes, edges = generate_grid()

    data = build_json(nodes, edges)

    path = save_json(data, output_path)

    print("\n生成完成！")
    print(f"节点数量：{len(nodes)}")
    print(f"边数量：{len(edges)}")
    print(f"网格规模：{ROWS} × {COLUMNS}")
    print(f"坐标范围：-29.5 ~ 29.5")
    print(f"边通行时间：{TRAVEL_TIME} 秒")
    print(f"时间阈值：{TIME_THRESHOLD} 秒")
    print(f"\n保存位置：{path}")


if __name__ == "__main__":
    main()
