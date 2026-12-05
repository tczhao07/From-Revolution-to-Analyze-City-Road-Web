
import json

# 输入 JSON 文件绝对路径
file_path = input("请输入 JSON 文件绝对路径：").strip().strip('"')

try:
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    nodes = data["nodes"]
    ci_values = [node["Ci"] for node in nodes if node.get("Ci") is not None]

    if not ci_values:
        print("错误：没有找到有效的 Ci 数据")
    else:
        average_ci = sum(ci_values) / len(ci_values)

        print(f"\n城市：{data.get('metadata', {}).get('city', '未知')}")
        print(f"节点总数：{len(nodes)}")
        print(f"有效 Ci 数量：{len(ci_values)}")
        print(f"平均 Ci：{average_ci:.4f}")

except FileNotFoundError:
    print("错误：文件不存在")
except json.JSONDecodeError:
    print("错误：JSON 文件格式不正确")
except KeyError as e:
    print(f"错误：缺少必要字段 {e}")
