import json
from datetime import datetime, timezone
from pathlib import Path

import osmnx as ox

def _json_safe(value):
    """将 OSMnx/NetworkX 属性转换为 JSON 可序列化的数据。"""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(v) for v in value]
    # 兼容 numpy 标量等带 item() 的数值类型
    if hasattr(value, "item"):
        try:
            return value.item()
        except (ValueError, TypeError):
            pass
    return str(value)

def export_network(graph, output_path, city: str, place_query: str):
    """
    导出标准 JSON：
    metadata：来源与建模信息
    nodes：节点坐标及邻接表
    edges：道路边属性（平行道路分别保留）
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    nodes = []
    edges = []

    # 对程序二的简单邻接表而言，同一邻居只保留最短通行时间；
    # edges 则完整保留 MultiGraph 中的平行道路。
    neighbor_times = {node_id: {} for node_id in graph.nodes}

    for edge_index, (u, v, key, data) in enumerate(
        graph.edges(keys=True, data=True), start=1
    ):
        travel_time = float(data.get("travel_time", 0.0))
        length = float(data.get("length", 0.0))

        road_type = _json_safe(data.get("highway", "unknown"))
        edge_record = {
            "id": edge_index,
            "u": int(u),
            "v": int(v),
            "length": length,
            "travel_time": travel_time,
            "speed_kph": _json_safe(data.get("speed_kph")),
            "road_type": road_type,
            "osmid": _json_safe(data.get("osmid")),
        }
        edges.append(edge_record)

        if u != v:
            old = neighbor_times[u].get(v)
            if old is None or travel_time < old:
                neighbor_times[u][v] = travel_time
            old = neighbor_times[v].get(u)
            if old is None or travel_time < old:
                neighbor_times[v][u] = travel_time

    for node_id, data in graph.nodes(data=True):
        neighbors = [
            {
                "id": int(neighbor_id),
                "travel_time": float(travel_time),
            }
            for neighbor_id, travel_time in sorted(
                neighbor_times[node_id].items(),
                key=lambda item: item[0],
            )
        ]

        nodes.append({
            "id": int(node_id),
            "x": float(data["x"]),  # 经度
            "y": float(data["y"]),  # 纬度
            "neighbors": neighbors,
        })

    payload = {
        "metadata": {
            "city": city,
            "place_query": place_query,
            "source": "OpenStreetMap",
            "license": "ODbL",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "network_type": "drive",
            "directed": False,
            "graph_type": "undirected_multigraph",
            "weight": "travel_time_seconds",
            "length_unit": "meter",
            "travel_time_unit": "second",
            "speed_unit": "km/h",
            "osmnx_version": ox.__version__,
            "notes": (
                "Parallel road edges are retained in edges. "
                "For each node-neighbor pair, nodes[].neighbors stores "
                "the minimum travel time among parallel edges."
            ),
        },
        "nodes": nodes,
        "edges": edges,
    }

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)

    print(f"JSON 导出成功：{output_path}")
    print(f"节点数量：{len(nodes)}")
    print(f"边数量：{len(edges)}")
    print(f"文件大小：{output_path.stat().st_size / 1024:.1f} KB")
