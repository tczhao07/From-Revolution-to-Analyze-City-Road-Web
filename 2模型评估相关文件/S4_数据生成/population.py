
"""WorldPop 人口栅格下载、城市名称识别及节点人口提取。"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
import requests

from config import (
    GEOCODER_TIMEOUT,
    GEOCODER_USER_AGENT,
    NOMINATIM_REVERSE_API,
    POPULATION_DIR,
    POPULATION_GAUSSIAN_SIGMA_M,
    POPULATION_SEARCH_RADIUS_M,
    WORLDPOP_RASTER_API,
    WORLDPOP_RESOLUTION,
    WORLDPOP_YEAR,
    HTTP_TIMEOUT,
)


def get_bounds(nodes: list[dict[str, Any]]) -> tuple[float, float, float, float]:
    """从表二节点经纬度取得 (west, south, east, north)。"""
    if not nodes:
        raise ValueError("表二 nodes 为空，无法确定研究范围。")

    try:
        xs = [float(node["x"]) for node in nodes]
        ys = [float(node["y"]) for node in nodes]
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("节点必须包含有效的数值型 x（经度）和 y（纬度）。") from exc

    if not all(np.isfinite(v) for v in xs + ys):
        raise ValueError("节点经纬度包含 NaN 或无穷值。")
    if any(not -180 <= x <= 180 for x in xs):
        raise ValueError("经度超出 [-180, 180] 范围。")
    if any(not -90 <= y <= 90 for y in ys):
        raise ValueError("纬度超出 [-90, 90] 范围。")

    bounds = (min(xs), min(ys), max(xs), max(ys))
    if bounds[0] == bounds[2] or bounds[1] == bounds[3]:
        raise ValueError("节点坐标的经度或纬度极差为 0，无法构造有面积的栅格请求范围。")
    return bounds


def identify_city(bounds: tuple[float, float, float, float]) -> tuple[str | None, str | None]:
    """使用研究范围中心点反向地理编码，返回 (城市或行政区名称, 国家名称)。

    这是名称识别，不是行政边界判定；网络不可用时返回 (None, None)。
    """
    west, south, east, north = bounds
    lat = (south + north) / 2
    lon = (west + east) / 2
    params = {
        "lat": lat,
        "lon": lon,
        "format": "jsonv2",
        "addressdetails": 1,
        "zoom": 10,
    }
    headers = {"User-Agent": GEOCODER_USER_AGENT}

    try:
        response = requests.get(
            NOMINATIM_REVERSE_API,
            params=params,
            headers=headers,
            timeout=GEOCODER_TIMEOUT,
        )
        response.raise_for_status()
        result = response.json()
        address = result.get("address", {})
        city = (
            address.get("city")
            or address.get("town")
            or address.get("municipality")
            or address.get("borough")
            or address.get("city_district")
            or address.get("village")
            or address.get("county")
            or address.get("state_district")
        )
        country = address.get("country")
        return city, country
    except (requests.RequestException, ValueError, json.JSONDecodeError):
        return None, None


def _safe_name(name: str) -> str:
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", name.strip())
    return name.strip("_") or "unknown_area"


def _cache_path(bounds: tuple[float, float, float, float], city: str | None) -> Path:
    # 将边界写入缓存键，避免同一城市不同研究范围误用旧栅格。
    key = "|".join(f"{value:.8f}" for value in bounds)
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:10]
    label = _safe_name(city or "area")
    return POPULATION_DIR / f"{label}_{WORLDPOP_YEAR}_{digest}.tif"


def _expand_bounds_for_smoothing(
    bounds: tuple[float, float, float, float]
) -> tuple[float, float, float, float]:
    """为节点周围的平滑搜索范围增加缓冲，避免边缘节点的邻域被截断。"""
    west, south, east, north = bounds
    center_lat = (south + north) / 2
    radius = float(POPULATION_SEARCH_RADIUS_M)
    delta_lat = radius / 110_574.0
    meters_per_degree_lon = 111_320.0 * max(abs(np.cos(np.deg2rad(center_lat))), 1e-6)
    delta_lon = radius / meters_per_degree_lon
    return (
        float(max(-180.0, west - delta_lon)),
        float(max(-90.0, south - delta_lat)),
        float(min(180.0, east + delta_lon)),
        float(min(90.0, north + delta_lat)),
    )


def _validate_raster(path: Path, bounds: tuple[float, float, float, float]) -> None:
    west, south, east, north = bounds
    try:
        with rasterio.open(path) as src:
            if src.crs is None:
                raise ValueError("人口栅格没有 CRS 信息。")
            if src.crs.to_epsg() != 4326:
                raise ValueError(f"人口栅格坐标系不是 EPSG:4326，而是 {src.crs}。")
            raster_bounds = src.bounds
            tolerance = max(abs(src.res[0]), abs(src.res[1])) * 1.1
            if (
                raster_bounds.left > west + tolerance
                or raster_bounds.right < east - tolerance
                or raster_bounds.bottom > south + tolerance
                or raster_bounds.top < north - tolerance
            ):
                raise ValueError("人口栅格没有覆盖表二的完整节点坐标范围。")
            if src.count < 1:
                raise ValueError("人口栅格没有可读取的波段。")
    except rasterio.errors.RasterioError as exc:
        raise ValueError(f"文件不是可读取的 GeoTIFF：{path}") from exc


def download_population_raster(
    bounds: tuple[float, float, float, float], city: str | None
) -> Path:
    """按表二经纬度矩形请求 WorldPop 2020 约100m人口数量 GeoTIFF。"""
    POPULATION_DIR.mkdir(parents=True, exist_ok=True)

    download_bounds = _expand_bounds_for_smoothing(bounds)
    output_path = _cache_path(download_bounds, city)

    if output_path.exists():
        try:
            _validate_raster(output_path, download_bounds)
            print(f"复用已下载的人口栅格：{output_path.name}")
            return output_path
        except (ValueError, rasterio.errors.RasterioError):
            output_path.unlink(missing_ok=True)

    west, south, east, north = download_bounds
    polygon = {
        "type": "Polygon",
        "coordinates": [[
            [west, south],
            [east, south],
            [east, north],
            [west, north],
            [west, south],
        ]],
    }
    payload = {
        "geojson": polygon,
        "year": WORLDPOP_YEAR,
        "resolution": WORLDPOP_RESOLUTION,
    }

    print("正在向 WorldPop 请求人口栅格，请稍候……")
    try:
        response = requests.post(
            WORLDPOP_RASTER_API,
            json=payload,
            timeout=HTTP_TIMEOUT,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(f"WorldPop 请求失败：{exc}") from exc

    content_type = response.headers.get("Content-Type", "").lower()
    content = response.content

    if not (content[:4] in (b"II*\x00", b"MM\x00*")):
        preview = content[:500].decode("utf-8", errors="replace")
        raise RuntimeError(
            "WorldPop 返回内容不是有效 GeoTIFF。"
            f" Content-Type={content_type!r}; 返回内容片段：{preview}"
        )

    temporary_path = output_path.with_suffix(".part.tif")
    try:
        temporary_path.write_bytes(content)
        _validate_raster(temporary_path, download_bounds)
        temporary_path.replace(output_path)
    finally:
        temporary_path.unlink(missing_ok=True)

    print(f"人口栅格下载完成：{output_path.name}")
    return output_path


def extract_node_population(
    nodes: list[dict[str, Any]], raster_path: str | Path
) -> list[dict[str, float | int | str]]:
    """用节点周围有效人口像元的高斯加权平均估计 D(x_i, y_i)。

    不是读取节点所在的单个像元。对搜索半径内每个像元中心计算其与
    节点的局部平面距离，并使用 K(d)=exp(-d²/(2σ²)) 加权。
    NoData 不参与计算；数值为 0 的有效像元仍参与计算。

    如果节点周围没有有效人口像元，则跳过该节点，不中断整个程序。
    """
    radius = float(POPULATION_SEARCH_RADIUS_M)
    sigma = float(POPULATION_GAUSSIAN_SIGMA_M)

    if not np.isfinite(radius) or radius <= 0:
        raise ValueError("人口搜索半径必须是正数。")
    if not np.isfinite(sigma) or sigma <= 0:
        raise ValueError("高斯标准差必须是正数。")

    results: list[dict[str, float | int | str]] = []
    skipped_count = 0

    with rasterio.open(raster_path) as src:
        if src.crs is None or src.crs.to_epsg() != 4326:
            raise ValueError("当前程序要求 WorldPop 栅格采用 EPSG:4326。")
        if src.transform.b != 0 or src.transform.d != 0:
            raise ValueError("当前人口提取函数要求北向上的经纬度栅格。")

        for node in nodes:
            node_id = node.get("id", "未提供")

            try:
                lon = float(node["x"])
                lat = float(node["y"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"节点 {node_id} 缺少有效经纬度。") from exc

            if not np.isfinite(lon) or not np.isfinite(lat):
                raise ValueError(f"节点 {node_id} 的经纬度不是有限数值。")
            if not -180 <= lon <= 180 or not -90 <= lat <= 90:
                raise ValueError(f"节点 {node_id} 的经纬度超出合法范围。")

            meters_per_degree_lat = 110_574.0
            meters_per_degree_lon = (
                111_320.0 * max(abs(np.cos(np.deg2rad(lat))), 1e-6)
            )
            delta_lat = radius / meters_per_degree_lat
            delta_lon = radius / meters_per_degree_lon

            west = lon - delta_lon
            east = lon + delta_lon
            south = lat - delta_lat
            north = lat + delta_lat

            row_top, col_left = src.index(west, north)
            row_bottom, col_right = src.index(east, south)

            row_start = max(0, min(row_top, row_bottom))
            row_stop = min(src.height, max(row_top, row_bottom) + 1)
            col_start = max(0, min(col_left, col_right))
            col_stop = min(src.width, max(col_left, col_right) + 1)

            # 搜索窗口完全超出栅格，跳过该节点。
            if row_start >= row_stop or col_start >= col_stop:
                skipped_count += 1
                print(
                    f"警告：节点 {node_id} 周围 {radius:.0f}m "
                    "搜索范围完全超出人口栅格，已忽略。"
                )
                continue

            window = rasterio.windows.Window(
                col_start,
                row_start,
                col_stop - col_start,
                row_stop - row_start,
            )

            pixels = src.read(1, window=window, masked=True)
            valid_mask = (
                (~np.ma.getmaskarray(pixels))
                & np.isfinite(pixels.data)
            )
            valid_mask &= pixels.data >= 0

            # 搜索窗口内没有任何有效人口像元，跳过该节点。
            if not np.any(valid_mask):
                skipped_count += 1
                print(
                    f"警告：节点 {node_id} 周围 {radius:.0f}m "
                    "内没有有效人口像元，已忽略。"
                )
                continue

            local_rows, local_cols = np.indices(pixels.shape)
            local_rows += row_start
            local_cols += col_start

            pixel_lons, pixel_lats = rasterio.transform.xy(
                src.transform,
                local_rows.ravel().tolist(),
                local_cols.ravel().tolist(),
                offset="center",
            )

            pixel_lons = np.asarray(
                pixel_lons, dtype=np.float64
            ).reshape(pixels.shape)

            pixel_lats = np.asarray(
                pixel_lats, dtype=np.float64
            ).reshape(pixels.shape)

            dx = (pixel_lons - lon) * meters_per_degree_lon
            dy = (pixel_lats - lat) * meters_per_degree_lat
            distances = np.hypot(dx, dy)

            valid_mask &= distances <= radius

            # 搜索窗口内有像元，但半径范围内没有有效像元。
            if not np.any(valid_mask):
                skipped_count += 1
                print(
                    f"警告：节点 {node_id} 周围 {radius:.0f}m "
                    "内没有有效人口像元，已忽略。"
                )
                continue

            weights = np.exp(
                -0.5 * (distances[valid_mask] / sigma) ** 2
            )

            population_values = pixels.data[valid_mask].astype(
                np.float64
            )

            weight_sum = float(weights.sum())

            if not np.isfinite(weight_sum) or weight_sum <= 0:
                raise ValueError(
                    f"节点 {node_id} 的高斯权重无法归一化。"
                )

            population_estimate = float(
                np.dot(weights, population_values) / weight_sum
            )

            results.append({
                "id": node_id,
                "x": lon,
                "y": lat,
                "population": population_estimate,
                "valid_pixels": int(np.count_nonzero(valid_mask)),
            })

    print(
        f"人口提取完成：成功 {len(results)} 个节点，"
        f"忽略 {skipped_count} 个节点。"
    )

    return results


def normalize_population_weights(
    node_populations: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """按论文 v1 的定义计算 u_i = D(x_i,y_i) / sum_j D(x_j,y_j)。"""
    if not node_populations:
        raise ValueError(
            "没有可用于计算的有效节点，无法归一化人口权重。"
        )

    total_population = sum(
        float(item["population"]) for item in node_populations
    )

    if not np.isfinite(total_population) or total_population <= 0:
        raise ValueError(
            "所有节点对应的人口像元值之和为 0，无法归一化人口权重。"
        )

    weighted = []

    for item in node_populations:
        record = dict(item)
        record["weight"] = (
            float(item["population"]) / total_population
        )
        weighted.append(record)

    return weighted
