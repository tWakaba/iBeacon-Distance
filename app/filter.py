"""
フィルタリング処理モジュール。

メディアンフィルタとαフィルタ（一次低域通過フィルタ）を実装する。
設計書: [[03_algorithm.md]]
"""

from typing import List, Optional


class MedianFilter:
    """
    メディアンフィルタ。

    突発的なスパイクノイズ（外れ値）を除去する。
    ウィンドウ内の値をソートし、中央値を出力する。
    """

    def __init__(self, window_size: int = 5):
        """
        初期化。

        Args:
            window_size: 保持するRSSI値の数（デフォルト: 5）。
        """
        if window_size < 1:
            raise ValueError("window_sizeは1以上である必要があります")
        self.window_size = window_size
        self._values: List[float] = []

    def add_value(self, value: float) -> float:
        """
        値を追加し、中央値を返す。

        Args:
            value: RSSI値。

        Returns:
            中央値。
        """
        self._values.append(value)
        if len(self._values) > self.window_size:
            self._values.pop(0)
        return self.get_median()

    def get_median(self) -> float:
        """
        現在のウィンドウ内の中央値を返す。

        Returns:
            中央値。ウィンドウ内のデータが偶数件の場合は中央2値の平均。

        Raises:
            ValueError: ウィンドウ内にデータがない場合。
        """
        if not self._values:
            raise ValueError("ウィンドウ内にデータがありません")

        sorted_values = sorted(self._values)
        n = len(sorted_values)
        mid = n // 2

        if n % 2 == 1:
            # 奇数件: 中央値をそのまま返す
            return sorted_values[mid]
        else:
            # 偶数件: 中央2値の平均を返す
            return (sorted_values[mid - 1] + sorted_values[mid]) / 2.0

    def reset(self) -> None:
        """ウィンドウ内のデータをクリアする。"""
        self._values = []


class AlphaFilter:
    """
    αフィルタ（一次低域通過フィルタ）。

    ホワイトノイズを滑らかに減らす。
    x_k = x_{k-1} + α(z_k - x_{k-1})
    """

    def __init__(self, alpha: float = 0.3):
        """
        初期化。

        Args:
            alpha: 重み係数（0〜1、デフォルト: 0.3）。
        """
        if not 0.0 <= alpha <= 1.0:
            raise ValueError("alphaは0.0〜1.0の範囲である必要があります")
        self.alpha = alpha
        self._previous: Optional[float] = None

    def add_value(self, value: float) -> float:
        """
        値を追加し、平滑化された値を返す。

        Args:
            value: 観測値（メディアンフィルタ出力）。

        Returns:
            平滑化された値。
        """
        if self._previous is None:
            # 初期化: 最初の観測値で初期化する
            self._previous = value
            return value

        self._previous = self._previous + self.alpha * (value - self._previous)
        return self._previous

    def reset(self) -> None:
        """フィルタの状態をリセットする。"""
        self._previous = None


class FilterPipeline:
    """
    フィルタリングパイプライン。

    RSSI生値 → メディアンフィルタ → αフィルタ → 距離算出
    """

    def __init__(self, window_size: int = 5, alpha: float = 0.3):
        """
        初期化。

        Args:
            window_size: メディアンフィルタのウィンドウサイズ。
            alpha: αフィルタの重み係数。
        """
        self.median_filter = MedianFilter(window_size)
        self.alpha_filter = AlphaFilter(alpha)

    def process(self, rssi: float) -> float:
        """
        RSSI値のフィルタリング処理。

        Args:
            rssi: RSSI生値。

        Returns:
            平滑化されたRSSI値。
        """
        median_value = self.median_filter.add_value(rssi)
        return self.alpha_filter.add_value(median_value)

    def reset(self) -> None:
        """パイプラインの状態をリセットする。"""
        self.median_filter.reset()
        self.alpha_filter.reset()