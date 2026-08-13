"""
APIルートの統合テスト。

WebServerのAPIエンドポイントが正常に動作することを確認する。
"""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.ble_scanner import BLEScanner
from app.calibration import Calibration
from app.data_store import DataStore
from app.distance_estimator import DistanceEstimator
from app.filter import FilterPipeline
from app.web_server import WebServer


class TestAPIRoutes:
    """APIルートの統合テスト。"""

    def setup_method(self):
        """各テストの前にサーバを初期化する。"""
        self.data_store = DataStore()
        self.ble_scanner = BLEScanner()
        self.filter_pipeline = FilterPipeline()
        self.distance_estimator = DistanceEstimator()
        self.calibration = Calibration()
        self.web_server = WebServer(
            data_store=self.data_store,
            ble_scanner=self.ble_scanner,
            filter_pipeline=self.filter_pipeline,
            distance_estimator=self.distance_estimator,
            calibration=self.calibration,
            static_dir=os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static"
            ),
        )
        self.client = self.web_server.app.test_client()

    def test_index(self):
        """メイン画面が配信されることを確認する。"""
        resp = self.client.get("/")
        assert resp.status_code == 200

    def test_calibration_html(self):
        """キャリブレーション画面が配信されることを確認する。"""
        resp = self.client.get("/calibration.html")
        assert resp.status_code == 200

    def test_settings_html(self):
        """設定画面が配信されることを確認する。"""
        resp = self.client.get("/settings.html")
        assert resp.status_code == 200

    def test_settings_get(self):
        """設定取得APIが動作することを確認する。"""
        resp = self.client.get("/api/settings")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "alpha" in data
        assert "measured_power" in data
        assert "path_loss_exponent" in data

    def test_settings_put(self):
        """設定保存APIが動作することを確認する。"""
        settings = {
            "alpha": 0.5,
            "measured_power": -60.0,
            "path_loss_exponent": 2.0,
        }
        resp = self.client.put("/api/settings", json=settings)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["status"] == "saved"

    def test_calibration_post(self):
        """キャリブレーションAPIが動作することを確認する。"""
        payload = {"measurements": {"1m": -59, "5m": -73, "10m": -80}}
        resp = self.client.post("/api/calibration", json=payload)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "result" in data
        assert "measured_power" in data["result"]
        assert "path_loss_exponent" in data["result"]

    def test_scan_status(self):
        """スキャン状態APIが動作することを確認する。"""
        resp = self.client.get("/api/scan/status")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "is_scanning" in data
        assert data["is_scanning"] is False

    def test_devices(self):
        """デバイス一覧APIが動作することを確認する。"""
        resp = self.client.get("/api/devices")
        assert resp.status_code == 200
        assert isinstance(resp.get_json(), list)

    def test_distance_no_address(self):
        """addressパラメータなしで400を返すことを確認する。"""
        resp = self.client.get("/api/distance")
        assert resp.status_code == 400

    def test_distance_not_found(self):
        """未知のデバイスで404を返すことを確認する。"""
        resp = self.client.get("/api/distance?address=AA:BB:CC:DD:EE:FF")
        assert resp.status_code == 404
