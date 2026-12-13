
import json
import math
from pathlib import Path


# ============================================================
# 1. 基础参数
# ============================================================

MAX_NODES = 2500
TRAVEL_TIME_PER_UNIT = 60.0

AXIS_COUNT = 8
MAX_RING_SPACING = 2.0

EPSILON = 1e-9


# ============================================================
# 2. 基础几何函数
# ============================================================

def distance(p1, p2):
    """计算两个二维坐标之间的欧式距离"""
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


def get_vertex(k, axis_index):
    """获取第k环、第axis_index条轴上的顶点坐标"""
    angle = axis_index * 2 * math.pi / AXIS_COUNT

    return (
        k * math.cos(angle),
        k * math.sin(angle)
    )


def interpolate(p1, p2, ratio):
    """在线段上按照比例取得坐标"""
    return (
        p1[0] + (p2[0] - p1[0]) * ratio,
        p1[1] + (p2[1] - p1[1]) * ratio
    )


# ============================================================
# 3. 节点与边管理
# ============================================================

nodes = []
edges = []

# 记录每一环的节点编号，顺序沿八边形周边排列
rings = []

# 节点编号从1开始
next_node_id = 1


def add_node(x, y):
    """添加节点并返回节点编号"""
    global next_node_id

    node_id = next_node_id
    next_node_id += 1

    nodes.append({
        "id": node_id,
        "x": x,
        "y": y,
        "neighbors": []
    })

    return node_id


def add_edge(id1, id2):
    """添加无向边，自动计算欧式距离和通行时间"""

    if id1 == id2:
        return

    node1 = nodes[id1 - 1]
    node2 = nodes[id2 - 1]

    length = distance(
        (node1["x"], node1["y"]),
        (node2["x"], node2["y"])
    )

    travel_time = length * TRAVEL_TIME_PER_UNIT

    # 双向邻接记录
    node1["neighbors"].append({
        "id": id2,
        "travel_time": travel_time
    })

    node2["neighbors"].append({
        "id": id1,
        "travel_time": travel_time
    })

    # 无向边只记录一次
    edges.append({
        "source": min(id1, id2),
        "target": max(id1, id2),
        "travel_time": travel_time
    })


# ============================================================
# 4. 创建中心节点
# ============================================================

center_id = add_node(0.0, 0.0)

used_nodes = 1

print("=" * 60)
print("蛛网状路网生成程序")
print("=" * 60)

print(f"中心节点：1")
print(f"节点总量上限：{MAX_NODES}")


# ============================================================
# 5. 逐环生成
# ============================================================

k = 1
ring_records = []

while True:

    # --------------------------------------------------------
    # 5.1 计算当前八边形边长与周长
    # --------------------------------------------------------

    vertices = [
        get_vertex(k, i)
        for i in range(AXIS_COUNT)
    ]

    side_length = distance(vertices[0], vertices[1])
    perimeter = side_length * AXIS_COUNT

    # 每条边需要的分段数量
    # 取满足间距不超过2的最少分段数
    segments_per_side = max(
        1,
        math.ceil(side_length / MAX_RING_SPACING - EPSILON)
    )

    required_nodes = AXIS_COUNT * segments_per_side

    remaining_nodes = MAX_NODES - used_nodes

    # --------------------------------------------------------
    # 5.2 判断是否需要生成最终环
    # --------------------------------------------------------

    if required_nodes > remaining_nodes:

        print("\n达到节点数量上限，开始生成最终环。")

        if remaining_nodes <= 0:
            break

        final_ring_count = remaining_nodes
        final_spacing = perimeter / final_ring_count

        ring_node_ids = []

        # 沿整个八边形周长均匀布点
        for i in range(final_ring_count):

            target_distance = i * final_spacing

            # 确定目标点位于哪一条边
            edge_index = int(target_distance // side_length)

            edge_index = min(
                edge_index,
                AXIS_COUNT - 1
            )

            distance_on_edge = (
                target_distance - edge_index * side_length
            )

            ratio = distance_on_edge / side_length

            p1 = vertices[edge_index]
            p2 = vertices[(edge_index + 1) % AXIS_COUNT]

            x, y = interpolate(p1, p2, ratio)

            node_id = add_node(x, y)
            ring_node_ids.append(node_id)

        # 最终环只连接自身的前后相邻节点
        for i in range(final_ring_count):
            next_index = (i + 1) % final_ring_count

            add_edge(
                ring_node_ids[i],
                ring_node_ids[next_index]
            )

        rings.append(ring_node_ids)

        used_nodes += final_ring_count

        ring_records.append({
            "ring": k,
            "type": "final",
            "perimeter": perimeter,
            "node_count": final_ring_count,
            "spacing": final_spacing,
            "used_nodes": used_nodes
        })

        print(f"最终环：第{k}环")
        print(f"八边形周长：{perimeter:.6f}")
        print(f"剩余节点数：{final_ring_count}")
        print(f"实际节点间距：{final_spacing:.6f}")

        break

    # --------------------------------------------------------
    # 5.3 正常生成当前环
    # --------------------------------------------------------

    ring_node_ids = []

    actual_spacing = side_length / segments_per_side

    for axis_index in range(AXIS_COUNT):

        p1 = vertices[axis_index]
        p2 = vertices[(axis_index + 1) % AXIS_COUNT]

        # 每条边生成 segments_per_side 个节点
        # 不重复添加下一条边的起点
        for j in range(segments_per_side):

            ratio = j / segments_per_side

            x, y = interpolate(p1, p2, ratio)

            node_id = add_node(x, y)
            ring_node_ids.append(node_id)

    # --------------------------------------------------------
    # 5.4 连接当前环的周边节点
    # --------------------------------------------------------

    ring_count = len(ring_node_ids)

    for i in range(ring_count):
        next_index = (i + 1) % ring_count

        add_edge(
            ring_node_ids[i],
            ring_node_ids[next_index]
        )

    # --------------------------------------------------------
    # 5.5 连接径向轴
    # --------------------------------------------------------

    if k == 1:

        # 第一环的八个顶点分别连接中心节点
        for axis_index in range(AXIS_COUNT):

            vertex_node_id = ring_node_ids[
                axis_index * segments_per_side
            ]

            add_edge(center_id, vertex_node_id)

    else:

        # 当前环的八个顶点连接上一环对应顶点
        previous_ring = rings[-1]

        for axis_index in range(AXIS_COUNT):

            current_id = ring_node_ids[
                axis_index * segments_per_side
            ]

            previous_id = previous_ring[
                axis_index * (
                    len(previous_ring) // AXIS_COUNT
                )
            ]

            add_edge(previous_id, current_id)

    # --------------------------------------------------------
    # 5.6 记录当前环数据
    # --------------------------------------------------------

    rings.append(ring_node_ids)

    used_nodes += required_nodes

    record = {
        "ring": k,
        "type": "normal",
        "vertex_radius": k,
        "side_length": side_length,
        "perimeter": perimeter,
        "segments_per_side": segments_per_side,
        "node_count": required_nodes,
        "spacing": actual_spacing,
        "used_nodes": used_nodes
    }

    ring_records.append(record)

    print(
        f"\n第{k}环 | "
        f"边长={side_length:.4f} | "
        f"每边分段={segments_per_side} | "
        f"节点数={required_nodes} | "
        f"间距={actual_spacing:.4f} | "
        f"累计={used_nodes}"
    )

    k += 1


# ============================================================
# 6. 生成最终JSON
# ============================================================

data = {
    "metadata": {
        "city": "Spider_Web_Network",
        "source": "Synthetic_Model",
        "model": "eight_axis_concentric_octagonal_rings",
        "description": (
            "Eight-axis radial network with concentric regular "
            "octagonal rings. Nodes are uniformly distributed "
            "along each ring."
        ),
        "node_count": len(nodes),
        "edge_count": len(edges),
        "axis_count": AXIS_COUNT,
        "ring_count": len(rings),
        "max_node_count": MAX_NODES,
        "coordinate_system": (
            "Cartesian; center at (0, 0); "
            "axis vertices have integer radial distances."
        ),
        "directed": False,
        "graph_type": "undirected_simple_graph",
        "weight": "travel_time_seconds",
        "edge_length_unit": "coordinate_unit",
        "travel_time_unit": "second",
        "travel_time_per_unit": TRAVEL_TIME_PER_UNIT,
        "time_threshold": 300,
        "time_threshold_minutes": 5,
        "population_distribution": {
            "type": "uniform",
            "description": (
                "Uniform population weights; population weights "
                "will be assigned in the later efficiency stage."
            )
        },
        "ring_records": ring_records,
        "notes": (
            "Normal ring nodes are uniformly distributed along "
            "each octagonal side. Radial connections exist only "
            "at the eight axis vertices. The final ring uses all "
            "remaining nodes uniformly along its perimeter."
        )
    },
    "nodes": nodes,
    "edges": edges
}


# ============================================================
# 7. 保存文件
# ============================================================

print("\n" + "=" * 60)
print("全部环计算完成")
print("=" * 60)

print(f"最终节点数：{len(nodes)}")
print(f"最终边数：{len(edges)}")
print(f"环数量：{len(rings)}")
print(f"剩余节点预算：{MAX_NODES - len(nodes)}")

output_path = input(
    "\n请输入JSON输出文件的绝对路径："
).strip().strip('"')

path = Path(output_path)

if not path.is_absolute():
    raise ValueError("请输入绝对路径！")

if path.suffix.lower() != ".json":
    raise ValueError("输出文件必须使用.json后缀！")

path.parent.mkdir(parents=True, exist_ok=True)

with path.open("w", encoding="utf-8") as f:
    json.dump(
        data,
        f,
        ensure_ascii=False,
        indent=2
    )

print("\nJSON生成成功！")
print(f"保存位置：{path}")
