"""
距離推定処理のテスト。

設計書: [[03_algorithm.md]]
"""

import pytest

from app.distance_estimator import DistanceEstimator


class TestDistanceEstimator:
    """距離推定クラスのテスト。"""

    def test_distance_at_1m(self):
        """RSSIがP₀と等しい場合、距離は1mになること。"""
        estimator = DistanceEstimator(measured_power=-59.0, path_loss_exponent=2.5)
        # d = 10^((P₀ - RSSI) / (10n)) = 10^0 = 1.0
        distance = estimator.estimate(-59.0)
        assert distance == pytest.approx(1.0)

    def test_distance_at_closer(self):
        """RSSIがP₀より大きい場合、距離は1m未満になること。"""
        estimator = DistanceEstimator(measured_power=-59.0, path_loss_exponent=2.5)
        # P₀=0dB, RSSI=-59dB → 距離小さくなる
        distance = estimator.estimate(-49.0)
        assert distance < 1.0

    def test_distance_farther(self):
        """RSSIが小さいほど距離が遠くなること。"""
        estimator = DistanceEstimator(measured_power=-59.0, path_loss_exponent=2.5)
        distance_near = estimator.estimate(-60.0)
        distance_far = estimator.estimate(-80.0)
        assert distance_far > distance_near

    def test_clamp_minimum(self):
        """計算結果が0.1m未満の場合、0.1mにクランプされること。"""
        estimator = DistanceEstimator(measured_power=-59.0, path_loss_exponent=2.5)
        # RSSIがP₀より十分大きい場合
        distance = estimator.estimate(-10.0)
        assert distance == 0.1

    def test_clamp_maximum(self):
        """計算結果が30m超の場合、30mにクランプされること。"""
        estimator = DistanceEstimator(measured_power=-59.0, path_loss_exponent=2.5)
        # RSSIが極端に小さい場合
        distance = estimator.estimate(-150.0)
        assert distance == 30.0

    def test_invalid_path_loss_exponent(self):
        """path_loss_exponentが0以下の場合、ValueErrorが発生すること。"""
        estimator = DistanceEstimator(measured_power=-59.0, path_loss_exponent=0.0)
        with pytest.raises(ValueError):
            estimator.estimate(-60.0)

    def test_configurable_parameters(self):
        """パラメータを変更できること。"""
        estimator = DistanceEstimator(measured_power=-60.0, path_loss_exponent=2.0)
        # d = 10^((P₀ - RSSI) / (10n))
        # RSSIがP₀と等しい場合、距離は1m
        assert estimator.estimate(-60.0) == pytest.approx(1.0)