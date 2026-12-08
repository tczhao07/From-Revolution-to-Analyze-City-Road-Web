
import json
import math
import random
from collections import deque


# ==================================================
# 1. 基本参数
# ==================================================

SIDE = 50
N = SIDE * SIDE

LON0 = 121.4300
LAT0 = 31.1900
SPACING = 0.001

SIGMA_KM = 2.0
MAX_DEPTH = 3
ITERATIONS = 3000

# B、C 使用不同随机种子，保证结果可重复
SEED_B = 42
SEED_C = 43


# ==================================================
# 2. 构造初始 50×50 正交网格
# ==================================================

def generate_base_network():

    nodes = []
    edges = []

    for j in range(SIDE):
        for i in range(SIDE):

            node_id = j * SIDE + i + 1

            nodes.append({
                "id": node_id,
                "x": round(LON0 + i * SPACING, 6),
                "y": round(LAT0 + j * SPACING, 6),
                "Ci": 0
            })

            # 向右连接
            if i + 1 < SIDE:
                edges.append((node_id, node_id + 1))

            # 向上连接
            if j + 1 < SIDE:
                edges.append((node_id, node_id + SIDE))

    return nodes, edges


# ==================================================
# 3. 计算人口分布及人口权重
# ==================================================

def haversine(lon1, lat1, lon2, lat2):

    R = 6371.0

    lon1, lat1, lon2, lat2 = map(
        math.radians,
        [lon1, lat1, lon2, lat2]
    )

    dlon = lon2 - lon1
    dlat = lat2 - lat1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * R * math.asin(math.sqrt(a))


def calculate_population(nodes):

    center_lon = LON0 + (SIDE - 1) / 2 * SPACING
    center_lat = LAT0 + (SIDE - 1) / 2 * SPACING

    density = {}

    for node in nodes:

        distance = haversine(
            node["x"],
            node["y"],
            center_lon,
            center_lat
        )

        density[node["id"]] = math.exp(
            -(distance ** 2) / (2 * SIGMA_KM ** 2)
        )

    total_density = sum(density.values())

    # 人口权重 ui = Di / sum(Dj)
    weights = {
        node_id: value / total_density
        for node_id, value in density.items()
    }

    population_function = {
        "type": "gaussian_mixture",
        "components": [
            {
                "center": [
                    round(center_lon, 6),
                    round(center_lat, 6)
                ],
                "sigma_km": SIGMA_KM,
                "amplitude": 1.0
            }
        ]
    }

    return weights, population_function


# ==================================================
# 4. 建立邻接表
# ==================================================

def build_adjacency(edges):

    adj = {
        node_id: set()
        for node_id in range(1, N + 1)
    }

    for a, b in edges:

        adj[a].add(b)
        adj[b].add(a)

    return adj


# ==================================================
# 5. 计算单个节点的 Ci
# ==================================================

def calculate_ci(adj, start):

    visited = {start}
    queue = deque([(start, 0)])

    while queue:

        current, depth = queue.popleft()

        if depth >= MAX_DEPTH:
            continue

        for neighbor in adj[current]:

            if neighbor not in visited:

                visited.add(neighbor)
                queue.append((neighbor, depth + 1))

    # 不计入节点自身
    return len(visited) - 1


# ==================================================
# 6. 计算全部节点的 Ci
# ==================================================

def calculate_all_ci(adj):

    ci = {}

    for node_id in range(1, N + 1):

        ci[node_id] = calculate_ci(adj, node_id)

    return ci


# ==================================================
# 7. 获取受边交换影响的节点
# ==================================================

def get_affected(adj, endpoints):

    affected = set()

    for start in endpoints:

        visited = {start}
        queue = deque([(start, 0)])

        while queue:

            current, depth = queue.popleft()

            affected.add(current)

            if depth >= MAX_DEPTH:
                continue

            for neighbor in adj[current]:

                if neighbor not in visited:

                    visited.add(neighbor)
                    queue.append((neighbor, depth + 1))

    return affected


# ==================================================
# 8. 检查网络是否连通
# ==================================================

def is_connected(adj):

    start = 1

    visited = {start}
    queue = deque([start])

    while queue:

        current = queue.popleft()

        for neighbor in adj[current]:

            if neighbor not in visited:

                visited.add(neighbor)
                queue.append(neighbor)

    return len(visited) == N


# ==================================================
# 9. 计算优化目标的变化量
# ==================================================

def calculate_delta(old_ci, new_ci, affected, weights, mode):

    delta = 0.0

    for node_id in affected:

        change = new_ci[node_id] - old_ci[node_id]

        if mode == "B":

            # 最大化平均 Ci
            delta += change

        elif mode == "C":

            # 最大化人口加权整体效率 E
            delta += weights[node_id] * change

    return delta


# ==================================================
# 10. 执行网络优化
# ==================================================

def optimize(mode, base_nodes, base_edges, weights, seed):

    rng = random.Random(seed)

    # 每组都独立从原始网格开始
    edges = set(base_edges)
    edge_list = list(edges)

    adj = build_adjacency(edges)

    # 初始 Ci
    ci = calculate_all_ci(adj)

    accepted = 0

    for iteration in range(ITERATIONS):

        # 随机选取两条边
        (a, b), (c, d) = rng.sample(edge_list, 2)

        # 两条边不能共享端点
        if len({a, b, c, d}) != 4:
            continue

        # 随机选择一种双边交换方式
        if rng.random() < 0.5:

            new1 = tuple(sorted((a, c)))
            new2 = tuple(sorted((b, d)))

        else:

            new1 = tuple(sorted((a, d)))
            new2 = tuple(sorted((b, c)))

        old1 = tuple(sorted((a, b)))
        old2 = tuple(sorted((c, d)))

        # 防止产生重复边
        if new1 in edges or new2 in edges:
            continue

        endpoints = {a, b, c, d}

        # 记录交换前的影响范围
        old_affected = get_affected(adj, endpoints)

        # 临时删除旧边
        adj[a].remove(b)
        adj[b].remove(a)

        adj[c].remove(d)
        adj[d].remove(c)

        # 临时加入新边
        x, y = new1
        p, q = new2

        adj[x].add(y)
        adj[y].add(x)

        adj[p].add(q)
        adj[q].add(p)

        # 记录交换后的影响范围
        new_affected = get_affected(adj, endpoints)

        affected = old_affected | new_affected

        # 重新计算受影响节点的 Ci
        new_ci = {
            node_id: calculate_ci(adj, node_id)
            for node_id in affected
        }

        # 计算优化目标变化
        delta = calculate_delta(
            ci,
            new_ci,
            affected,
            weights,
            mode
        )

        # 目标改善且网络仍然连通时接受交换
        if delta > 1e-12 and is_connected(adj):

            edges.remove(old1)
            edges.remove(old2)

            edges.add(new1)
            edges.add(new2)

            edge_list.remove(old1)
            edge_list.remove(old2)

            edge_list.append(new1)
            edge_list.append(new2)

            ci.update(new_ci)

            accepted += 1

        else:

            # 不满足条件，撤销交换
            adj[x].remove(y)
            adj[y].remove(x)

            adj[p].remove(q)
            adj[q].remove(p)

            adj[a].add(b)
            adj[b].add(a)

            adj[c].add(d)
            adj[d].add(c)

    # 最终重新计算所有节点 Ci
    ci = calculate_all_ci(adj)

    # ==================================================
    # 11. 验证网络
    # ==================================================

    assert len(edges) == 4900
    assert len(nodes := base_nodes) == N
    assert is_connected(adj)

    # ==================================================
    # 12. 计算实验指标
    # ==================================================

    mean_ci = sum(ci.values()) / N

    E = sum(
        weights[node_id] * ci[node_id]
        for node_id in range(1, N + 1)
    )

    E_relative = E / N * 100

    # ==================================================
    # 13. 更新节点数据
    # ==================================================

    final_nodes = []

    for node in base_nodes:

        new_node = node.copy()
        new_node["Ci"] = ci[node["id"]]

        final_nodes.append(new_node)

    # ==================================================
    # 14. 构造 JSON
    # ==================================================

    if mode == "B":

        filename = "mode_B_local_optimization.json"

        network_type = "Locally optimized network"

        strategy = (
            "Degree-preserving 2-edge switch; "
            "greedy maximization of mean Ci"
        )

    else:

        filename = "mode_C_global_optimization.json"

        network_type = "Globally optimized network"

        strategy = (
            "Degree-preserving 2-edge switch; "
            "greedy maximization of population-weighted E"
        )

    metadata = {
        "city": f"Mode {mode} - 50x50 Optimized Grid",
        "source": "Synthetic experimental network",
        "time_threshold": 300,
        "time_threshold_minutes": 5.0,
        "metric": "Ci",
        "directed": False,
        "node_count": N,
        "edge_count": len(edges),
        "network_type": network_type,
        "Ci_definition": (
            "Number of distinct other nodes "
            "reachable within at most 3 graph edges"
        ),
        "optimization_strategy": strategy
    }

    result = {
        "metadata": metadata,

        "population_function": population_function,

        "nodes": final_nodes,

        "edges": [
            list(edge)
            for edge in sorted(edges)
        ]
    }

    # ==================================================
    # 15. 输出 JSON
    # ==================================================

    with open(filename, "w", encoding="utf-8") as f:

        json.dump(
            result,
            f,
            ensure_ascii=False,
            indent=2
        )

    # ==================================================
    # 16. 输出验证信息
    # ==================================================

    print("\n" + "=" * 40)

    print(f"模式 {mode} 生成完成")

    print(f"文件名：{filename}")

    print(f"节点数量：{len(final_nodes)}")

    print(f"边数量：{len(edges)}")

    print(f"接受交换次数：{accepted}")

    print(f"平均 Ci：{mean_ci:.6f}")

    print(f"整体效率 E：{E:.8f}")

    print(f"相对整体效率：{E_relative:.8f}%")

    print(f"Ci 最小值：{min(ci.values())}")

    print(f"Ci 最大值：{max(ci.values())}")

    print(f"网络连通：{is_connected(adj)}")

    print("=" * 40)


# ==================================================
# 17. 主程序
# ==================================================

if __name__ == "__main__":

    print("开始构造初始网络……")

    base_nodes, base_edges = generate_base_network()

    print(f"节点数量：{len(base_nodes)}")
    print(f"边数量：{len(base_edges)}")

    # 人口分布和权重只计算一次，两组共用
    weights, population_function = calculate_population(
        base_nodes
    )

    # B、C 分别从同一个初始网络出发
    print("\n开始生成 B 组……")

    optimize(
        "B",
        base_nodes,
        base_edges,
        weights,
        SEED_B
    )

    print("\n开始生成 C 组……")

    optimize(
        "C",
        base_nodes,
        base_edges,
        weights,
        SEED_C
    )

    print("\n两组网络均已生成。")
