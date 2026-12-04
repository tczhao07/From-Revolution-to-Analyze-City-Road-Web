import osmnx as ox

# 固定的默认速度假设，单位 km/h。
# OSM 中存在 maxspeed 标签时，OSMnx 会优先使用其信息；
# 没有 maxspeed 时，按 highway 道路等级估算。
DEFAULT_SPEEDS_KPH = {
    "motorway": 100,
    "motorway_link": 60,
    "trunk": 80,
    "trunk_link": 50,
    "primary": 60,
    "primary_link": 40,
    "secondary": 50,
    "secondary_link": 35,
    "tertiary": 40,
    "tertiary_link": 30,
    "unclassified": 30,
    "residential": 30,
    "living_street": 10,
    "road": 30,
}

def download_network(place: str, network_type: str = "drive"):
    """
    在线获取机动车路网，估算边通行时间，并转换为无向多重图。

    返回：NetworkX MultiGraph
    """
    print(f"正在获取 {place} 的机动车道路网络……", flush=True)

    directed_graph = ox.graph_from_place(
        place,
        network_type=network_type,
        simplify=True,
        retain_all=True,
    )

    if directed_graph.number_of_nodes() == 0:
        raise RuntimeError("获取到的路网没有节点，请检查地名或数据源。")

    print(
        f"原始有向图：{directed_graph.number_of_nodes()} 个节点，"
        f"{directed_graph.number_of_edges()} 条有向边",
        flush=True,
    )

    # 添加速度（km/h）与通行时间（秒）。
    directed_graph = ox.routing.add_edge_speeds(
        directed_graph,
        hwy_speeds=DEFAULT_SPEEDS_KPH,
        fallback=30,
    )
    directed_graph = ox.routing.add_edge_travel_times(directed_graph)

    # 转为无向多重图，保留同一节点对之间可能存在的平行道路。
    undirected_graph = ox.convert.to_undirected(directed_graph)

    print(
        f"无向图构建成功：{undirected_graph.number_of_nodes()} 个节点，"
        f"{undirected_graph.number_of_edges()} 条边",
        flush=True,
    )
    return undirected_graph
