
import json
import os
import networkx as nx


# ==================== 1. 参数设置 ====================

# 时间阈值，单位：秒
TIME_THRESHOLD = 5 * 60

# 输入文件路径：手动输入绝对路径
INPUT_PATH = input("请输入程序一生成的 JSON 文件绝对路径：").strip().strip('"')

# 输出文件路径：默认与输入文件位于同一目录
OUTPUT_PATH = os.path.join(
    os.path.dirname(INPUT_PATH),
    os.path.splitext(os.path.basename(INPUT_PATH))[0] + "_connectivity.json"
)


# ==================== 2. 读取 JSON ====================

try:
    with open(INPUT_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

except FileNotFoundError:
    raise SystemExit("错误：找不到输入文件，请检查路径。")

except json.JSONDecodeError:
    raise SystemExit("错误：JSON 文件格式不正确。")


# 获取城市信息
metadata = data.get("metadata", {})
nodes = data.get("nodes", [])

if not nodes:
    raise SystemExit("错误：输入文件中没有节点数据。")


# ==================== 3. 建立带权无向图 ====================

G = nx.Graph()

# 第一遍：添加所有节点及其地理坐标
for node in nodes:
    node_id = node["id"]

    G.add_node(
        node_id,
        x=node["x"],
        y=node["y"]
    )

# 第二遍：根据 neighbors 添加边
for node in nodes:
    source_id = node["id"]

    for neighbor in node.get("neighbors", []):
        target_id = neighbor["id"]
        travel_time = float(neighbor["travel_time"])

        if travel_time < 0:
            raise SystemExit(
                f"错误：节点 {source_id} 存在负通行时间边。"
            )

        if target_id not in G:
            raise SystemExit(
                f"错误：节点 {source_id} 的邻居 "
                f"{target_id} 不存在于节点列表中。"
            )

        # 无向图自动处理双向连接
        # 如果重复出现同一条边，保留较小的通行时间
        if G.has_edge(source_id, target_id):
            old_time = G[source_id][target_id]["weight"]
            travel_time = min(old_time, travel_time)

        G.add_edge(
            source_id,
            target_id,
            weight=travel_time
        )


# ==================== 4. 计算节点连通指数 Ci ====================

result_nodes = []

for node_id in G.nodes:

    # Dijkstra：计算当前节点到其他节点的最短通行时间
    shortest_times = nx.single_source_dijkstra_path_length(
        G,
        source=node_id,
        cutoff=TIME_THRESHOLD,
        weight="weight"
    )

    # 统计阈值内能够到达的其他节点数量
    # 排除节点自身
    Ci = sum(
        1
        for target_id, travel_time in shortest_times.items()
        if target_id != node_id
    )

    # 保留节点编号、坐标和连通指数
    result_nodes.append({
        "id": node_id,
        "x": G.nodes[node_id]["x"],
        "y": G.nodes[node_id]["y"],
        "Ci": Ci
    })


# ==================== 5. 生成输出 JSON ====================

# 获取当前程序所在目录（S2）
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))

# 输出到 S2/output
OUTPUT_DIR = os.path.join(CURRENT_DIR, "output")

# 如果目录不存在则自动创建
os.makedirs(OUTPUT_DIR, exist_ok=True)

OUTPUT_PATH = os.path.join(
    OUTPUT_DIR,
    os.path.splitext(os.path.basename(INPUT_PATH))[0] + "_connectivity.json"
)

output_data = {
    "metadata": {
        "city": metadata.get("city", "Unknown"),
        "source": metadata.get("source", "Unknown"),
        "time_threshold": TIME_THRESHOLD,
        "time_threshold_minutes": TIME_THRESHOLD / 60,
        "metric": "Ci",
        "directed": False
    },
    "nodes": result_nodes
}


# ==================== 6. 保存文件 ====================

with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    json.dump(
        output_data,
        f,
        ensure_ascii=False,
        indent=4
    )


# ==================== 7. 输出运行信息 ====================

print("\n========== 计算完成 ==========")
print(f"城市：{metadata.get('city', 'Unknown')}")
print(f"节点数量：{G.number_of_nodes()}")
print(f"边数量：{G.number_of_edges()}")
print(f"时间阈值：{TIME_THRESHOLD / 60:g} 分钟")
print(f"输出文件：{OUTPUT_PATH}")

if result_nodes:
    ci_values = [node["Ci"] for node in result_nodes]

    print(f"最大 Ci：{max(ci_values)}")
    print(f"最小 Ci：{min(ci_values)}")
    print(f"平均 Ci：{sum(ci_values) / len(ci_values):.2f}")

print("==============================")
