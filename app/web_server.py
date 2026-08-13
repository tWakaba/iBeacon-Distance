"""
Webサーバモジュール。

Flaskを使用してWeb UIを配信し、APIエンドポイントを提供する。
設計書: [[06_web_ui.md]]
"""

import asyncio
import threading
from typing import Optional

from flask import Flask, jsonify, request, send_from_directory

from app.ble_scanner import BLEScanner
from app.calibration import Calibration
from app.data_store import DataStore, DataStoreError
from app.distance_estimator import DistanceEstimator
from app.filter import FilterPipeline


class WebServer:
    """
    Webサーバクラス。

    Flaskアプリケーションを管理し、APIエンドポイントを提供する。
    """

    def __init__(
        self,
        data_store: DataStore,
        ble_scanner: BLEScanner,
        filter_pipeline: FilterPipeline,
        distance_estimator: DistanceEstimator,
        calibration: Calibration,
        static_dir: str = "static",
    ):
        """
        初期化。

        Args:
            data_store: データストア。
            ble_scanner: BLEスキャナー。
            filter_pipeline: フィルタリングパイプライン。
            distance_estimator: 距離推定器。
            calibration: キャリブレーション。
            static_dir: 静的ファイルのディレクトリ。
        """
        self.data_store = data_store
        self.ble_scanner = ble_scanner
        self.filter_pipeline = filter_pipeline
        self.distance_estimator = distance_estimator
        self.calibration = calibration
        self.static_dir = static_dir

        self.app = Flask(__name__, static_folder=static_dir, static_url_path="")
        self._register_routes()

        # スキャンタスク管理
        self._scan_task: Optional[asyncio.Task] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def _register_routes(self) -> None:
        """APIルートを登録する。"""
        self.app.add_url_rule("/", "index", self._serve_index)
        self.app.add_url_rule("/calibration.html", "calibration", self._serve_calibration)
        self.app.add_url_rule("/settings.html", "settings", self._serve_settings)

        # API
        self.app.add_url_rule("/api/scan/start", "scan_start", self._api_scan_start, methods=["POST"])
        self.app.add_url_rule("/api/scan/stop", "scan_stop", self._api_scan_stop, methods=["POST"])
        self.app.add_url_rule("/api/scan/status", "scan_status", self._api_scan_status, methods=["GET"])
        self.app.add_url_rule("/api/devices", "devices", self._api_devices, methods=["GET"])
        self.app.add_url_rule("/api/distance", "distance", self._api_distance, methods=["GET"])
        self.app.add_url_rule("/api/calibration", "calibration_api", self._api_calibration, methods=["POST"])
        self.app.add_url_rule("/api/settings", "settings_get", self._api_settings_get, methods=["GET"])
        self.app.add_url_rule("/api/settings", "settings_put", self._api_settings_put, methods=["PUT"])

    # =========================================================
    # 静的ファイル配信
    # =========================================================

    def _serve_index(self):
        """メイン画面を配信する。"""
        return send_from_directory(self.static_dir, "index.html")

    def _serve_calibration(self):
        """キャリブレーション画面を配信する。"""
        return send_from_directory(self.static_dir, "calibration.html")

    def _serve_settings(self):
        """設定画面を配信する。"""
        return send_from_directory(self.static_dir, "settings.html")

    # =========================================================
    # API: スキャン制御
    # =========================================================

    def _api_scan_start(self):
        """スキャンを開始する。"""
        if self._scan_task and not self._scan_task.done():
            return jsonify({"error": "スキャンは既に実行中です"}), 400

        self._loop = asyncio.new_event_loop()
        self._scan_task = self._loop.create_task(self._run_scan())
        threading.Thread(target=self._loop.run_forever, daemon=True).start()
        return jsonify({"status": "started"})

    def _api_scan_stop(self):
        """スキャンを停止する。"""
        if self._scan_task and not self._scan_task.done():
            self._scan_task.cancel()
            if self._loop:
                # スキャナーも確実に停止する
                asyncio.run_coroutine_threadsafe(self.ble_scanner.stop(), self._loop)
                self._loop.call_soon_threadsafe(self._loop.stop)
        # タスクをリセット
        self._scan_task = None
        self._loop = None
        return jsonify({"status": "stopped"})

    def _api_scan_status(self):
        """現在のスキャン状態を返す。"""
        is_scanning = bool(self._scan_task and not self._scan_task.done())
        return jsonify({"is_scanning": is_scanning})

    async def _run_scan(self) -> None:
        """スキャンを実行し、距離推定を行う。"""
        try:
            await self.ble_scanner.start()
        finally:
            # キャンセル時・エラー時も確実にスキャナーを停止する
            await self.ble_scanner.stop()

    # =========================================================
    # API: デバイス一覧
    # =========================================================

    def _api_devices(self):
        """検出したデバイス一覧を返す。"""
        devices = self.ble_scanner.get_devices()
        # iBeaconデータ（uuid, major, minor）を含めて返す
        return jsonify(devices)

    # =========================================================
    # API: 距離推定
    # =========================================================

    def _api_distance(self):
        """指定デバイスの距離を推定する。"""
        address = request.args.get("address")
        if not address:
            return jsonify({"error": "addressパラメータが必要です"}), 400

        rssi = self.ble_scanner.get_rssi(address)
        if rssi is None:
            return jsonify({"error": "デバイスが見つかりません"}), 404

        # フィルタリング処理
        filtered_rssi = self.filter_pipeline.process(rssi)

        # 距離推定
        distance = self.distance_estimator.estimate(filtered_rssi)

        return jsonify({
            "address": address,
            "rssi": filtered_rssi,
            "distance": distance,
        })

    # =========================================================
    # API: キャリブレーション
    # =========================================================

    def _api_calibration(self):
        """キャリブレーションを実行する。"""
        try:
            # リクエストボディから測定値を設定
            data = request.get_json(silent=True) or {}
            measurements = data.get("measurements", {})
            if measurements:
                self.calibration.reset()
                for point in ["1m", "5m", "10m"]:
                    if point in measurements:
                        rssi = measurements[point]
                        if isinstance(rssi, (int, float)):
                            self.calibration.add_measurement(point, rssi)

            result = self.calibration.calculate()
            self.data_store.save_calibration(result)
            return jsonify(result)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        except DataStoreError as e:
            return jsonify({"error": str(e)}), 500

    # =========================================================
    # API: 設定
    # =========================================================

    def _api_settings_get(self):
        """設定を取得する。"""
        try:
            settings = self.data_store.load_settings()
            return jsonify(settings)
        except DataStoreError as e:
            return jsonify({"error": str(e)}), 500

    def _api_settings_put(self):
        """設定を保存する。"""
        try:
            settings = request.get_json()
            if not settings:
                return jsonify({"error": "リクエストボディが不正です"}), 400
            self.data_store.save_settings(settings)
            return jsonify({"status": "saved"})
        except DataStoreError as e:
            return jsonify({"error": str(e)}), 400

    # =========================================================
    # 起動
    # =========================================================

    def run(self, host: str = "127.0.0.1", port: int = 5000) -> None:
        """
        Webサーバを起動する。

        Args:
            host: バインドするホスト。
            port: バインドするポート。
        """
        self.app.run(host=host, port=port, debug=False)