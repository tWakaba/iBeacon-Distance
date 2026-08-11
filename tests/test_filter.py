"""
フィルタリング処理のテスト。

設計書: [[03_algorithm.md]]
"""

import pytest

from app.filter import AlphaFilter, FilterPipeline, MedianFilter


class TestMedianFilter:
    """メディアンフィルタのテスト。"""

    def test_initial_value(self):
        """最初の値はそのまま返されること。"""
        filter = MedianFilter(window_size=5)
        assert filter.add_value(-60.0) == -60.0

    def test_median_odd_count(self):
        """奇数件の場合、中央値が返されること。"""
        filter = MedianFilter(window_size=5)
        filter.add_value(5.0)
        filter.add_value(1.0)
        filter.add_value(3.0)
        assert filter.add_value(2.0) == 2.5  # [1,2,3,5]の中央2値の平均
        assert filter.add_value(4.0) == 3.0  # [1,2,3,4,5]の中央値

    def test_median_even_count(self):
        """偶数件の場合、中央2値の平均が返されること。"""
        filter = MedianFilter(window_size=4)
        filter.add_value(1.0)
        filter.add_value(2.0)
        filter.add_value(3.0)
        assert filter.add_value(4.0) == 2.5  # [1,2,3,4]の中央値

    def test_outlier_removal(self):
        """突発的な外れ値が除去されること。"""
        filter = MedianFilter(window_size=5)
        filter.add_value(-60.0)
        filter.add_value(-59.0)
        filter.add_value(-61.0)
        filter.add_value(-58.0)
        # 外れ値（-100.0）を追加しても中央値は影響を受けない
        assert filter.add_value(-100.0) == -60.0  # [-100,-61,-60,-59,-58]の中央値

    def test_window_size_rollover(self):
        """ウィンドウサイズを超えると古い値が破棄されること。"""
        filter = MedianFilter(window_size=3)
        filter.add_value(1.0)
        filter.add_value(2.0)
        filter.add_value(3.0)
        filter.add_value(4.0)  # [2,3,4]
        assert filter.get_median() == 3.0

    def test_single_value(self):
        """ウィンドウ内のデータが1件の場合、その値が返されること。"""
        filter = MedianFilter(window_size=5)
        filter.add_value(-60.0)
        assert filter.get_median() == -60.0

    def test_empty_window_raises(self):
        """ウィンドウ内にデータがない場合、ValueErrorが発生すること。"""
        filter = MedianFilter(window_size=5)
        with pytest.raises(ValueError):
            filter.get_median()

    def test_invalid_window_size(self):
        """不正なウィンドウサイズの場合、ValueErrorが発生すること。"""
        with pytest.raises(ValueError):
            MedianFilter(window_size=0)

    def test_reset(self):
        """リセットするとウィンドウ内のデータがクリアされること。"""
        filter = MedianFilter(window_size=5)
        filter.add_value(-60.0)
        filter.reset()
        with pytest.raises(ValueError):
            filter.get_median()


class TestAlphaFilter:
    """αフィルタのテスト。"""

    def test_initial_value(self):
        """最初の値はそのまま返されること。"""
        filter = AlphaFilter(alpha=0.3)
        assert filter.add_value(-60.0) == -60.0

    def test_smoothing(self):
        """平滑化されること。"""
        filter = AlphaFilter(alpha=0.5)
        filter.add_value(-60.0)
        result = filter.add_value(-70.0)
        # x_k = -60.0 + 0.5 * (-70.0 - (-60.0)) = -65.0
        assert result == pytest.approx(-65.0)

    def test_alpha_zero(self):
        """α=0の場合、前回の値が維持されること。"""
        filter = AlphaFilter(alpha=0.0)
        filter.add_value(-60.0)
        assert filter.add_value(-70.0) == -60.0

    def test_alpha_one(self):
        """α=1の場合、観測値がそのまま反映されること。"""
        filter = AlphaFilter(alpha=1.0)
        filter.add_value(-60.0)
        assert filter.add_value(-70.0) == -70.0

    def test_invalid_alpha(self):
        """不正なαの場合、ValueErrorが発生すること。"""
        with pytest.raises(ValueError):
            AlphaFilter(alpha=-0.1)
        with pytest.raises(ValueError):
            AlphaFilter(alpha=1.1)

    def test_reset(self):
        """リセットすると初期化され、次の値がそのまま返されること。"""
        filter = AlphaFilter(alpha=0.3)
        filter.add_value(-60.0)
        filter.reset()
        assert filter.add_value(-70.0) == -70.0


class TestFilterPipeline:
    """フィルタリングパイプラインのテスト。"""

    def test_pipeline_processing(self):
        """パイプラインが正常に動作すること。"""
        pipeline = FilterPipeline(window_size=5, alpha=0.3)
        # RSSI生値 → メディアンフィルタ → αフィルタ → 距離算出
        result = pipeline.process(-60.0)
        assert result == -60.0

    def test_pipeline_smoothing(self):
        """パイプラインで平滑化されること。"""
        pipeline = FilterPipeline(window_size=5, alpha=0.5)
        pipeline.process(-60.0)
        result = pipeline.process(-70.0)
        # メディアンフィルタ: [-70, -60]の中央値 = -65.0
        # αフィルタ: -60.0 + 0.5 * (-65.0 - (-60.0)) = -62.5
        assert result == pytest.approx(-62.5)

    def test_pipeline_reset(self):
        """パイプラインがリセットできること。"""
        pipeline = FilterPipeline(window_size=5, alpha=0.3)
        pipeline.process(-60.0)
        pipeline.reset()
        assert pipeline.process(-70.0) == -70.0