"""
キャリブレーション処理モジュール。

3点キャリブレーション（1m・5m・10m）を実装する。
設計書: [[03_algorithm.md]]
"""

import math
from datetime import datetime
from typing import Dict, List


class Calibration:
    """
    3点キャリブレーションクラス。

    1m・5m・10mの3地点で測定し、Measured Power（P₀）と環境減衰指数（n）を算出する。
    """

    # 測定地点と距離の対応
    MEASUREMENT_POINTS = {
        "1m": 1.0,
        "5m": 5.0,
        "10m": 10.0,
    }

    def __init__(self):
        """初期化。"""
        self._measurements: Dict[str, List[float]] = {
            "1m": [],
            "5m": [],
            "10m": [],
        }

    def add_measurement(self, point: str, rssi: float) -> None:
        """
        測定値を追加する。

        Args:
            point: 測定地点（"1m" / "5m" / "10m"）。
            rssi: RSSI値。

        Raises:
            ValueError: 不正な測定地点の場合。
        """
        if point not in self.MEASUREMENT_POINTS:
            raise ValueError(f"不正な測定地点です: {point}")
        self._measurements[point].append(rssi)

    def get_measurements(self, point: str) -> List[float]:
        """
        指定地点の測定値を返す。

        Args:
            point: 測定地点（"1m" / "5m" / "10m"）。

        Returns:
            測定値のリスト。

        Raises:
            ValueError: 不正な測定地点の場合。
        """
        if point not in self.MEASUREMENT_POINTS:
            raise ValueError(f"不正な測定地点です: {point}")
        return list(self._measurements[point])

    def reset(self) -> None:
        """測定値をクリアする。"""
        self._measurements = {
            "1m": [],
            "5m": [],
            "10m": [],
        }

    def trim_mean(self, values: List[float]) -> float:
        """
        トリム平均を算出する。

        上下20%を切り落とした中央60%の平均を返す。
        サンプル数が5未満の場合は全サンプルの平均を返す。

        Args:
            values: RSSI値のリスト。

        Returns:
            トリム平均値。

        Raises:
            ValueError: 値が空の場合。
        """
        if not values:
            raise ValueError("測定値がありません")

        sorted_values = sorted(values)
        n = len(sorted_values)

        if n < 5:
            # サンプル数が5未満の場合は全サンプルの平均
            return sum(sorted_values) / n

        # 上下20%を切り落とす
        trim_count = max(1, int(n * 0.2))
        trimmed = sorted_values[trim_count : n - trim_count]

        if not trimmed:
            return sum(sorted_values) / n

        return sum(trimmed) / len(trimmed)

    def calculate(self) -> Dict[str, object]:
        """
        キャリブレーションを実行し、P₀とnを算出する。

        Returns:
            キャリブレーション結果の辞書。

        Raises:
            ValueError: 測定データが不足している場合。
        """
        # 各地点のトリム平均を算出
        trim_means: Dict[str, float] = {}
        for point in self.MEASUREMENT_POINTS:
            values = self._measurements[point]
            if not values:
                raise ValueError(f"{point}地点の測定データがありません")
            trim_means[point] = self.trim_mean(values)

        # 1m地点のトリム平均をMeasured Power（P₀）として設定
        measured_power = trim_means["1m"]

        # 5m地点と10m地点の環境減衰指数を算出
        n_5m = self._calculate_path_loss_exponent(
            measured_power, trim_means["5m"], self.MEASUREMENT_POINTS["5m"]
        )
        n_10m = self._calculate_path_loss_exponent(
            measured_power, trim_means["10m"], self.MEASUREMENT_POINTS["10m"]
        )

        # 重み付き平均で最終的な環境減衰指数を算出
        # N = (N₅ × 2 + N₁₀ × 1) / 3
        path_loss_exponent = (n_5m * 2.0 + n_10m * 1.0) / 3.0

        return {
            "calibrated_at": datetime.now().isoformat(timespec="seconds"),
            "measurements": {
                point: {
                    "rssi_values": self._measurements[point],
                    "trim_mean": trim_means[point],
                }
                for point in self.MEASUREMENT_POINTS
            },
            "result": {
                "measured_power": measured_power,
                "path_loss_exponent": path_loss_exponent,
            },
        }

    def _calculate_path_loss_exponent(
        self, measured_power: float, rssi: float, distance: float
    ) -> float:
        """
        環境減衰指数を算出する。

        距離推定式を逆算:
        n = (P₀ - RSSI) / (10 × log10(d))

        Args:
            measured_power: Measured Power（P₀）。
            rssi: 測定地点のトリム平均RSSI値。
            distance: 測定地点の距離（m）。

        Returns:
            環境減衰指数（n）。
        """
        if distance <= 0:
            raise ValueError("distanceは0より大きい必要があります")

        denominator = 10.0 * math.log10(distance)
        if denominator == 0:
            raise ValueError("距離が1mのため環境減衰指数を算出できません")

        return (measured_power - rssi) / denominator