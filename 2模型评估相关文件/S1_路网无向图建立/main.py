from pathlib import Path
import logging
import re

import osmnx as ox

from network_builder import download_network
from network_export import export_network

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
CACHE_DIR = BASE_DIR / "cache"

CITY_PRESETS = {
    "newyork": "New York City, New York, USA",
    "new york": "New York City, New York, USA",
    "london": "London, England, United Kingdom",
    "paris": "Paris, France",
    "tokyo": "Tokyo, Japan",
    "shanghai": "Shanghai, China",
}

def make_slug(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return value.strip("_") or "network"

def main():
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 使用 OSMnx 自带缓存；不在这里覆盖 Overpass URL。
    ox.settings.cache_folder = str(CACHE_DIR)
    ox.settings.use_cache = True
    ox.settings.log_console = True
    ox.settings.log_level = logging.INFO

    raw_place = input(
        "请输入城市（newyork / london / paris / tokyo / shanghai），"
        "也可以输入完整地名："
    ).strip()

    if not raw_place:
        print("未输入城市，程序结束。")
        return

    place = CITY_PRESETS.get(raw_place.lower(), raw_place)
    city_name = raw_place.lower() if raw_place.lower() in CITY_PRESETS else raw_place
    output_path = OUTPUT_DIR / f"{make_slug(city_name)}.json"

    try:
        graph = download_network(place)
        export_network(
            graph=graph,
            output_path=output_path,
            city=city_name,
            place_query=place,
        )
    except Exception as exc:
        logging.exception("路网构建失败")
        print(f"\n程序未能完成：{type(exc).__name__}: {exc}")
        return

    print("\n程序一执行完成。")
    print(f"JSON 文件：{output_path}")
    print("请检查节点数、边数和 JSON 文件后，再批量处理其他城市。")

if __name__ == "__main__":
    main()
