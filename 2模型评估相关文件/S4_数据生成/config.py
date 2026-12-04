"""程序四配置。通常只需要在这里修改数据年份。"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
POPULATION_DIR = BASE_DIR / "data" / "population"

# 四个城市统一使用同一年份、同一套 WorldPop Global2 R2025A v1 数据。
WORLDPOP_YEAR = 2020
WORLDPOP_RESOLUTION = "100m"
WORLDPOP_RASTER_API = "https://api.worldpop.org/v3/raster"

# Nominatim 仅用于根据研究区域中心点反向识别城市名称；失败时程序仍可运行。
NOMINATIM_REVERSE_API = "https://nominatim.openstreetmap.org/reverse"
GEOCODER_USER_AGENT = "Program4-UrbanRoadNetworkResearch/1.0 (academic use)"

HTTP_TIMEOUT = 120
GEOCODER_TIMEOUT = 12

# 节点人口函数的局部高斯平滑参数，单位均为米。
# 搜索半径内只使用有效像元；NoData 排除，真实的 0 人像元保留。
POPULATION_SEARCH_RADIUS_M = 200.0
POPULATION_GAUSSIAN_SIGMA_M = 100.0

# 相对效率公式来自论文 v1：E_bar = E / n * 100%
RELATIVE_EFFICIENCY_SCALE = 100.0
