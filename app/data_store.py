"""
データ層モジュール。

JSONファイル（settings.json / calibration.json）の保存・読込を担当する。
設計書: [[02_data_model.md]]
"""

import json
import os
from datetime import datetime
from typing import Any, Dict

# 設定ファイルのデフォルトパス
DEFAULT_CONFIG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config")
SETTINGS_FILE = os.path.join(DEFAULT_CONFIG_DIR, "settings.json")
CALIBRATION_FILE = os.path.join(DEFAULT_CONFIG_DIR, "calibration.json")

# デフォルト設定値
DEFAULT_SETTINGS: Dict[str, Any] = {
    "measured_power": -59.0,
    "path_loss_exponent": 2.5,
    "alpha": 0.3,
    "scan_duration_sec": 3,
    "scan_interval_sec": 1,
}


class DataStoreError(Exception):
    """データ保存・読込に関するエラー。"""


class DataStore:
    """
    JSONファイルの保存・読込を管理するクラス。
    """

    def __init__(self, config_dir: str = DEFAULT_CONFIG_DIR):
        """
        初期化。

        Args:
            config_dir: 設定ファイルの保存ディレクトリ。
        """
        self.config_dir = config_dir
        self.settings_file = os.path.join(config_dir, "settings.json")
        self.calibration_file = os.path.join(config_dir, "calibration.json")
        self._ensure_config_dir()

    def _ensure_config_dir(self) -> None:
        """configディレクトリが存在しない場合は作成する。"""
        os.makedirs(self.config_dir, exist_ok=True)

    # =========================================================
    # settings.json の読み込み・保存
    # =========================================================

    def load_settings(self) -> Dict[str, Any]:
        """
        settings.json を読み込む。

        Returns:
            設定データの辞書。

        Raises:
            DataStoreError: ファイル読み込みまたはバリデーションに失敗した場合。
        """
        if not os.path.exists(self.settings_file):
            self._save_json(self.settings_file, DEFAULT_SETTINGS)
            return dict(DEFAULT_SETTINGS)

        try:
            with open(self.settings_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            raise DataStoreError(f"settings.jsonの読み込みに失敗しました: {e}") from e

        self._validate_settings(data)
        return data

    def save_settings(self, settings: Dict[str, Any]) -> None:
        """
        settings.json に保存する。

        Args:
            settings: 保存する設定データ。

        Raises:
            DataStoreError: バリデーションに失敗した場合。
        """
        self._validate_settings(settings)
        self._save_json(self.settings_file, settings)

    def _validate_settings(self, settings: Dict[str, Any]) -> None:
        """
        設定データのバリデーション。

        Args:
            settings: 検証する設定データ。

        Raises:
            DataStoreError: バリデーションに失敗した場合。
        """
        required_keys = [
            "measured_power",
            "path_loss_exponent",
            "alpha",
            "scan_duration_sec",
            "scan_interval_sec",
        ]
        for key in required_keys:
            if key not in settings:
                raise DataStoreError(f"設定データに必須キーがありません: {key}")

        self._validate_range("measured_power", settings["measured_power"], -100.0, 0.0)
        self._validate_range("path_loss_exponent", settings["path_loss_exponent"], 1.0, 5.0)
        self._validate_range("alpha", settings["alpha"], 0.0, 1.0)
        self._validate_int_range("scan_duration_sec", settings["scan_duration_sec"], 1, 60)
        self._validate_int_range("scan_interval_sec", settings["scan_interval_sec"], 0, 60)

    # =========================================================
    # calibration.json の読み込み・保存
    # =========================================================

    def load_calibration(self) -> Dict[str, Any] | None:
        """
        calibration.json を読み込む。

        Returns:
            キャリブレーションデータの辞書。ファイルが存在しない場合はNone。
        """
        if not os.path.exists(self.calibration_file):
            return None

        try:
            with open(self.calibration_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            raise DataStoreError(f"calibration.jsonの読み込みに失敗しました: {e}") from e

        self._validate_calibration(data)
        return data

    def save_calibration(self, calibration: Dict[str, Any]) -> None:
        """
        calibration.json に保存する。

        Args:
            calibration: 保存するキャリブレーションデータ。

        Raises:
            DataStoreError: バリデーションに失敗した場合。
        """
        self._validate_calibration(calibration)
        self._save_json(self.calibration_file, calibration)

    def _validate_calibration(self, calibration: Dict[str, Any]) -> None:
        """
        キャリブレーションデータのバリデーション。

        Args:
            calibration: 検証するキャリブレーションデータ。

        Raises:
            DataStoreError: バリデーションに失敗した場合。
        """
        if "calibrated_at" not in calibration:
            raise DataStoreError("キャリブレーションデータにcalibrated_atがありません")

        measurements = calibration.get("measurements")
        if not measurements or not all(
            point in measurements for point in ["1m", "5m", "10m"]
        ):
            raise DataStoreError("キャリブレーションデータに測定地点(1m/5m/10m)がありません")

        for point in ["1m", "5m", "10m"]:
            point_data = measurements[point]
            if "rssi_values" not in point_data or "trim_mean" not in point_data:
                raise DataStoreError(f"{point}地点の測定データが不正です")

            rssi_values = point_data["rssi_values"]
            if not isinstance(rssi_values, list) or len(rssi_values) < 1:
                raise DataStoreError(f"{point}地点のRSSI値が不正です")

            self._validate_range(f"{point}.trim_mean", point_data["trim_mean"], -100.0, 0.0)

        result = calibration.get("result")
        if not result:
            raise DataStoreError("キャリブレーションデータにresultがありません")

        self._validate_range("result.measured_power", result["measured_power"], -100.0, 0.0)
        self._validate_range("result.path_loss_exponent", result["path_loss_exponent"], 1.0, 5.0)

    # =========================================================
    # 内部ヘルパー
    # =========================================================

    def _save_json(self, file_path: str, data: Dict[str, Any]) -> None:
        """
        JSONファイルに保存する。

        Args:
            file_path: 保存先ファイルパス。
            data: 保存するデータ。

        Raises:
            DataStoreError: 書き込みに失敗した場合。
        """
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError as e:
            raise DataStoreError(f"ファイル書き込みに失敗しました: {e}") from e

    def _validate_range(
        self, key: str, value: Any, min_value: float, max_value: float
    ) -> None:
        """
        数値範囲のバリデーション（float）。

        Args:
            key: フィールド名。
            value: 検証する値。
            min_value: 最小値。
            max_value: 最大値。

        Raises:
            DataStoreError: 範囲外の場合。
        """
        if not isinstance(value, (int, float)):
            raise DataStoreError(f"{key}は数値である必要があります")
        if value < min_value or value > max_value:
            raise DataStoreError(
                f"{key}は{min_value}〜{max_value}の範囲である必要があります"
            )

    def _validate_int_range(
        self, key: str, value: Any, min_value: int, max_value: int
    ) -> None:
        """
        数値範囲のバリデーション（integer）。

        Args:
            key: フィールド名。
            value: 検証する値。
            min_value: 最小値。
            max_value: 最大値。

        Raises:
            DataStoreError: 範囲外の場合。
        """
        if not isinstance(value, int) or isinstance(value, bool):
            raise DataStoreError(f"{key}は整数である必要があります")
        if value < min_value or value > max_value:
            raise DataStoreError(
                f"{key}は{min_value}〜{max_value}の整数である必要があります"
            )