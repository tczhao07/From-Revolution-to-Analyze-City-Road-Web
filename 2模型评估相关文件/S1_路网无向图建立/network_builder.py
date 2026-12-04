import osmnx as ox


def download_network(place, network_type="drive"):
    """
    根据地理区域获取 OSM 道路网络。

    Parameters
    ----------
    place : str
        城市名称或地理区域名称
    network_type : str
        路网类型，默认机动车道路

    Returns
    -------
    G : NetworkX MultiDiGraph
        原始有向多重图
    """

    print(f"正在获取 {place} 的道路网络...")

    G = ox.graph.graph_from_place(
        place,
        network_type=network_type,
        simplify=True,
        retain_all=True
    )

    print("路网获取成功！")
    print(f"节点数量：{len(G.nodes)}")
    print(f"道路数量：{len(G.edges)}")

    return G