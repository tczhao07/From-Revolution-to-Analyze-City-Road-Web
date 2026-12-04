"""按论文 v1 计算城市路网整体效率和相对效率。"""
from __future__ import annotations

import math
from typing import Any

from config import RELATIVE_EFFICIENCY_SCALE


def calculate_efficiency(
    nodes: list[dict[str, Any]],
    weighted_population: list[dict[str, Any]],
) -> tuple[float, float]:
    """返回 (整体效率 E, 相对效率 E_bar)。

    论文 v1：
        u_i = D(x_i, y_i) / sum_j D(x_j, y_j)
        E = sum_i (C_i * u_i)
        E_bar = E / n * 100%
    """
    if not nodes:
        raise ValueError("表二没有节点，无法计算整体效率。")
    if len(nodes) != len(weighted_population):
        raise ValueError("节点数量与人口权重数量不一致。")

    weighted_by_id = {str(item["id"]): item for item in weighted_population}
    total_weight = 0.0
    efficiency = 0.0

    for node in nodes:
        node_id = str(node.get("id", "未提供"))
        if "Ci" not in node:
            raise ValueError(f"节点 {node_id} 缺少 Ci 字段。")
        try:
            ci = float(node["Ci"])
            item = weighted_by_id[node_id]
            weight = float(item["weight"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"节点 {node_id} 的 Ci 或人口权重无效。") from exc

        if not math.isfinite(ci) or ci < 0:
            raise ValueError(f"节点 {node_id} 的 Ci 必须是非负有限数。")
        if not math.isfinite(weight) or weight < 0:
            raise ValueError(f"节点 {node_id} 的人口权重无效。")

        efficiency += ci * weight
        total_weight += weight

    if not math.isclose(total_weight, 1.0, rel_tol=1e-7, abs_tol=1e-7):
        raise ValueError(f"人口权重之和不为 1（当前为 {total_weight}）。")

    n = len(nodes)
    relative_efficiency = efficiency / n * RELATIVE_EFFICIENCY_SCALE
    return efficiency, relative_efficiency
