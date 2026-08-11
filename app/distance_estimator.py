"""
距離推定モジュール。

対数正規シャドウイングモデルに基づき、RSSI値から距離を推定する。
設計書: [[03_algorithm.md]]
"""

import math
from typing import Optional


class DistanceEstimator:
    """
    距離推定クラス。

    対数正規シャドウイングモデル:
    d = 10^((P₀ - RSSI) / (10n))
    """

    # 距離のクランプ範囲
    MIN_DISTANCE = 0.1  # 最小検知距離（m）
    MAX_DISTANCE = 30.0  # 最大検知距離（m）

    def __init__(self, measured_power: float = -59.0, path_loss_exponent: float = 2.5):
        """
        初期化。

        Args:
            measured_power: Measured Power（P₀、1m地点での基準RSSI値）。
            path_loss_exponent: 環境減衰指数（n）。
        """
        self.measured_power = measured_power
        self.path_loss_exponent = path_loss_exponent

    def estimate(self, rssi: float) -> float:
        """
        RSSI値から距離を推定する。

        Args:
            rssi: フィルタリング後のRSSI値。

        Returns:
            推定距離（m）。0.1m〜30mの範囲にクランプされる。
        """
        if self.path_loss_exponent <= 0:
            raise ValueError("path_loss_exponentは0より大きい必要があります")

        # 距離推定式: d = 10^((P₀ - RSSI) / (10n))
        exponent = (self.measured_power - rssi) / (10.0 * self.path_loss_exponent)
        distance = math.pow(10.0, exponent)

        # クランプ処理
        return self._clamp(distance)

    def _clamp(self, distance: float) -> float:
        """
        距離を0.1m〜30mの範囲にクランプする。

        Args:
            distance: 推定距離。

        Returns:
            クランプされた距離。
        """
        if distance < self.MIN_DISTANCE:
            return self.MIN_DISTANCE
        if distance > self.MAX_DISTANCE:
            return self.MAX_DISTANCE
        return distance