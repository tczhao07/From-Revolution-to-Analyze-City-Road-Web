"""
中心集中二维高斯人口分布函数

接口：
    func(x, y) -> float

分布中心：(0, 0)
标准差：sigma = 0.8

返回未归一化的相对人口密度。
"""

from math import exp

SIGMA = 0.8


def func(x, y):
    return exp(-(x**2 + y**2) / (2 * SIGMA**2))