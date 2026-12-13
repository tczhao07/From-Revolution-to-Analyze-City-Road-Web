
"""
程序四：城市路网人口加权效率计算

输入：
1. 表2 JSON文件绝对路径
2. 结果输出文件夹绝对路径

人口分布函数：
在 population_distribution(x, y) 中自行实现。

输出：
efficiency_result.json
    node_count
    E
    E_relative
    C_mean
"""

import json
import math
from pathlib import Path


# ============================================================
# 1. 人口分布函数
# ============================================================

def population_distribution(x, y):
    """
    输入：节点经纬度 x、y
    输出：该位置的人口分布值

    注意：
    1. 返回值必须为非负有限数值
    2. 不需要在这里进行归一化
    3. 归一化由 calculate_population_weights() 完成
    """

    sigma = 0.8

    return math.exp(-(x**2 + y**2)/(2 * sigma**2))

    raise NotImplementedError(
        "请在 population_distribution() 中填入人口分布函数"
    )


# ============================================================
# 2. 读取 JSON 数据
# ============================================================

def load_nodes(json_path):
    """
    读取 JSON 文件，提取节点的 x、y、Ci。

    支持两种结构：
    1. {"nodes": [...]}
    2. [...]
    """

    path = Path(json_path).expanduser()

    if not path.is_absolute():
        raise ValueError("JSON 文件路径必须是绝对路径")

    if not path.is_file():
        raise FileNotFoundError(f"文件不存在：{path}")

    with path.open("r", encoding="utf-8-sig") as f:
        data = json.load(f)

    if isinstance(data, dict):
        if "nodes" not in data:
            raise KeyError("JSON 中不存在 nodes 字段")
        raw_nodes = data["nodes"]

    elif isinstance(data, list):
        raw_nodes = data

    else:
        raise TypeError("JSON 数据格式不正确")

    if not isinstance(raw_nodes, list) or len(raw_nodes) == 0:
        raise ValueError("节点列表为空或格式错误")

    nodes = []

    for i, item in enumerate(raw_nodes):

        if not isinstance(item, dict):
            raise TypeError(f"第 {i} 个节点格式错误")

        for key in ("x", "y", "Ci"):
            if key not in item:
                raise KeyError(f"第 {i} 个节点缺少字段：{key}")

        try:
            x = float(item["x"])
            y = float(item["y"])
            ci = float(item["Ci"])

        except (TypeError, ValueError):
            raise ValueError(f"第 {i} 个节点存在无效数据")

        if not all(math.isfinite(v) for v in (x, y, ci)):
            raise ValueError(f"第 {i} 个节点存在非有限数值")

        if ci < 0:
            raise ValueError(f"第 {i} 个节点 Ci 为负数")

        nodes.append({
            "x": x,
            "y": y,
            "Ci": ci
        })

    return nodes


# ============================================================
# 3. 人口权重计算与归一化
# ============================================================

def calculate_population_weights(nodes, func, n):
    """
    计算每个节点的人口分布值，并进行归一化。

    w_i = f(x_i,y_i) / sum(f(x_j,y_j))

    参数：
        nodes：节点列表
        func：人口分布函数
        n：节点总数

    返回：
        归一化权重列表
    """

    if n <= 0 or n != len(nodes):
        raise ValueError("节点总数不正确")

    population_values = []

    for i, node in enumerate(nodes):

        value = float(func(node["x"], node["y"]))

        if not math.isfinite(value) or value < 0:
            raise ValueError(
                f"第 {i} 个节点的人口分布值无效"
            )

        population_values.append(value)

    population_sum = math.fsum(population_values)

    if population_sum <= 0:
        raise ValueError("人口分布值总和为零，无法归一化")

    weights = [
        value / population_sum
        for value in population_values
    ]

    return weights


# ============================================================
# 4. 效率指标计算
# ============================================================

def calculate_efficiency(nodes, weights, n):
    """
    计算：
        E：人口加权整体效率
        E_relative：相对效率（百分数）
        C_mean：平均连通指数
        node_count：节点总数
    """

    if n <= 0 or len(nodes) != n or len(weights) != n:
        raise ValueError("节点数量与权重数量不一致")

    # 人口加权整体效率
    E = math.fsum(
        node["Ci"] * weight
        for node, weight in zip(nodes, weights)
    )

    # 相对效率（百分数）
    E_relative = E / n * 100

    # 平均连通指数
    C_mean = math.fsum(
        node["Ci"] for node in nodes
    ) / n

    return {
        "node_count": n,
        "E": E,
        "E_relative": E_relative,
        "C_mean": C_mean
    }


# ============================================================
# 5. 保存计算结果
# ============================================================

def save_result(result, output_folder):

    folder = Path(output_folder).expanduser()

    if not folder.is_absolute():
        raise ValueError("输出文件夹路径必须是绝对路径")

    # 文件夹不存在时自动创建
    folder.mkdir(parents=True, exist_ok=True)

    output_file = folder / "efficiency_result.json"

    with output_file.open("w", encoding="utf-8") as f:

        json.dump(
            result,
            f,
            ensure_ascii=False,
            indent=4,
            allow_nan=False
        )

    return output_file


# ============================================================
# 6. 主程序
# ============================================================

def main():

    print("=" * 55)
    print("城市路网人口加权效率计算程序")
    print("=" * 55)

    # 输入文件路径
    json_path = input(
        "请输入表2 JSON文件的绝对路径："
    ).strip().strip('"')

    # 输入输出文件夹
    output_folder = input(
        "请输入结果输出文件夹的绝对路径："
    ).strip().strip('"')

    # 读取节点
    nodes = load_nodes(json_path)

    n = len(nodes)

    print(f"\n成功读取节点：{n}")

    # 计算人口权重
    weights = calculate_population_weights(
        nodes,
        population_distribution,
        n
    )

    # 计算效率指标
    result = calculate_efficiency(
        nodes,
        weights,
        n
    )

    # 保存结果
    output_file = save_result(
        result,
        output_folder
    )

    # 输出计算结果
    print("\n计算完成！")
    print("-" * 40)

    print(f"节点总数：{result['node_count']}")
    print(f"E：{result['E']:.6f}")
    print(f"E_relative：{result['E_relative']:.6f}%")
    print(f"C_mean：{result['C_mean']:.6f}")

    print("-" * 40)
    print(f"结果保存位置：\n{output_file}")


# ============================================================
# 程序入口
# ============================================================

if __name__ == "__main__":

    try:
        main()

    except Exception as error:
        print(f"\n程序运行失败：{error}")
        raise
