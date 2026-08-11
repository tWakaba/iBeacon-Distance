"""
キャリブレーション処理のテスト。

設計書: [[03_algorithm.md]]
"""

import pytest

from app.calibration import Calibration


class TestCalibration:
    """キャリブレーションクラスのテスト。"""

    def test_trim_mean_normal(self):
        """通常のトリム平均が算出されること。"""
        calibration = Calibration()
        values = [-58.0, -59.0, -60.0, -61.0, -62.0, -63.0, -64.0, -65.0, -66.0, -67.0]
        # 上下20% (各2件) を切り落とし、中央6件 [-65,-64,-63,-62,-61,-60] の平均
        result = calibration.trim_mean(values)
        assert result == pytest.approx(-62.5)

    def test_trim_mean_less_than_5(self):
        """サンプル数が5未満の場合、全サンプルの平均が返されること。"""
        calibration = Calibration()
        values = [-60.0, -62.0, -64.0]
        result = calibration.trim_mean(values)
        assert result == pytest.approx(-62.0)

    def test_trim_mean_5_samples(self):
        """サンプル数が5の場合、上下1件ずつ切り落とし中央3件の平均が返されること。"""
        calibration = Calibration()
        values = [-60.0, -61.0, -62.0, -63.0, -64.0]
        # 中央3件 [-63, -62, -61] の平均 = -62.0
        result = calibration.trim_mean(values)
        assert result == pytest.approx(-62.0)

    def test_trim_mean_empty(self):
        """値が空の場合、ValueErrorが発生すること。"""
        calibration = Calibration()
        with pytest.raises(ValueError):
            calibration.trim_mean([])

    def test_add_measurement(self):
        """測定値を追加できること。"""
        calibration = Calibration()
        calibration.add_measurement("1m", -59.0)
        assert calibration.get_measurements("1m") == [-59.0]

    def test_add_measurement_invalid_point(self):
        """不正な測定地点の場合、ValueErrorが発生すること。"""
        calibration = Calibration()
        with pytest.raises(ValueError):
            calibration.add_measurement("2m", -59.0)

    def test_calculate_missing_data(self):
        """測定データが不足している場合、ValueErrorが発生すること。"""
        calibration = Calibration()
        calibration.add_measurement("1m", -59.0)
        with pytest.raises(ValueError):
            calibration.calculate()

    def test_calculate_success(self):
        """キャリブレーションが正常に実行できること。"""
        calibration = Calibration()
        # 1m地点: P₀ = -59.0
        calibration.add_measurement("1m", -59.0)
        # 5m地点: RSSI = -74.0
        calibration.add_measurement("5m", -74.0)
        # 10m地点: RSSI = -84.0
        calibration.add_measurement("10m", -84.0)

        result = calibration.calculate()

        # P₀の検証
        assert result["result"]["measured_power"] == pytest.approx(-59.0)

        # nの検証
        # n₅ = (-59 - (-74)) / (10 * log10(5)) = 15 / 6.99 = 2.146
        # n₁₀ = (-59 - (-84)) / (10 * log10(10)) = 25 / 10 = 2.5
        # n = (2.146 * 2 + 2.5 * 1) / 3 = 2.264
        n = result["result"]["path_loss_exponent"]
        assert n == pytest.approx(2.264, abs=0.01)

        # 測定データの検証
        assert "calibrated_at" in result
        assert result["measurements"]["1m"]["trim_mean"] == pytest.approx(-59.0)
        assert result["measurements"]["5m"]["trim_mean"] == pytest.approx(-74.0)
        assert result["measurements"]["10m"]["trim_mean"] == pytest.approx(-84.0)

    def test_reset(self):
        """リセットすると測定値がクリアされること。"""
        calibration = Calibration()
        calibration.add_measurement("1m", -59.0)
        calibration.reset()
        with pytest.raises(ValueError):
            calibration.calculate()