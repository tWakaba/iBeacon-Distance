"""
データストアのテスト。

設計書: [[02_data_model.md]]
"""

import json
import os
import tempfile

import pytest

from app.data_store import DEFAULT_SETTINGS, DataStore, DataStoreError


@pytest.fixture
def data_store(tmp_path):
    """一時ディレクトリを使用したDataStoreインスタンスを返す。"""
    return DataStore(config_dir=str(tmp_path))


class TestDataStore:
    """DataStoreクラスのテスト。"""

    def test_load_settings_default(self, data_store):
        """設定ファイルが存在しない場合、デフォルト値が返されること。"""
        settings = data_store.load_settings()
        assert settings == DEFAULT_SETTINGS

    def test_load_settings_default_created(self, data_store):
        """設定ファイルが存在しない場合、ファイルが作成されること。"""
        data_store.load_settings()
        assert os.path.exists(data_store.settings_file)

    def test_save_and_load_settings(self, data_store):
        """設定を保存し、読み込めること。"""
        settings = {
            "measured_power": -60.0,
            "path_loss_exponent": 3.0,
            "alpha": 0.5,
            "scan_duration_sec": 5,
            "scan_interval_sec": 2,
        }
        data_store.save_settings(settings)
        loaded = data_store.load_settings()
        assert loaded == settings

    def test_save_settings_invalid_missing_key(self, data_store):
        """必須キーが欠けている場合、DataStoreErrorが発生すること。"""
        settings = {
            "measured_power": -59.0,
            "path_loss_exponent": 2.5,
            "alpha": 0.3,
            "scan_duration_sec": 3,
        }
        with pytest.raises(DataStoreError):
            data_store.save_settings(settings)

    def test_save_settings_invalid_range(self, data_store):
        """範囲外の値の場合、DataStoreErrorが発生すること。"""
        settings = {
            "measured_power": 10.0,  # 範囲外
            "path_loss_exponent": 2.5,
            "alpha": 0.3,
            "scan_duration_sec": 3,
            "scan_interval_sec": 1,
        }
        with pytest.raises(DataStoreError):
            data_store.save_settings(settings)

    def test_save_settings_invalid_type(self, data_store):
        """型が不正な場合、DataStoreErrorが発生すること。"""
        settings = {
            "measured_power": -59.0,
            "path_loss_exponent": 2.5,
            "alpha": "0.3",  # 文字列
            "scan_duration_sec": 3,
            "scan_interval_sec": 1,
        }
        with pytest.raises(DataStoreError):
            data_store.save_settings(settings)

    def test_load_settings_invalid_json(self, tmp_path):
        """JSON形式が不正な場合、DataStoreErrorが発生すること。"""
        store = DataStore(config_dir=str(tmp_path))
        # 不正なJSONファイルを作成
        with open(store.settings_file, "w", encoding="utf-8") as f:
            f.write("{invalid json}")

        with pytest.raises(DataStoreError):
            store.load_settings()

    def test_load_calibration_none(self, data_store):
        """キャリブレーションファイルが存在しない場合、Noneが返されること。"""
        assert data_store.load_calibration() is None

    def test_save_and_load_calibration(self, data_store):
        """キャリブレーションを保存し、読み込めること。"""
        calibration = {
            "calibrated_at": "2026-08-11T00:00:00",
            "measurements": {
                "1m": {"rssi_values": [-59.0], "trim_mean": -59.0},
                "5m": {"rssi_values": [-74.0], "trim_mean": -74.0},
                "10m": {"rssi_values": [-84.0], "trim_mean": -84.0},
            },
            "result": {
                "measured_power": -59.0,
                "path_loss_exponent": 2.5,
            },
        }
        data_store.save_calibration(calibration)
        loaded = data_store.load_calibration()
        assert loaded == calibration

    def test_save_calibration_invalid(self, data_store):
        """不正なキャリブレーションデータの場合、DataStoreErrorが発生すること。"""
        calibration = {
            "calibrated_at": "2026-08-11T00:00:00",
            "measurements": {},
            "result": {},
        }
        with pytest.raises(DataStoreError):
            data_store.save_calibration(calibration)

    def test_config_dir_created(self, tmp_path):
        """configディレクトリが存在しない場合、作成されること。"""
        config_dir = os.path.join(str(tmp_path), "nonexistent", "config")
        store = DataStore(config_dir=config_dir)
        assert os.path.exists(config_dir)