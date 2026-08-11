"""
エントリーポイント。

BLE RSSI距離推定システムのWebサーバを起動する。
"""

import os
import sys

# プロジェクトルートをパスに追加
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.ble_scanner import BLEScanner
from app.calibration import Calibration
from app.data_store import DataStore
from app.distance_estimator import DistanceEstimator
from app.filter import FilterPipeline
from app.web_server import WebServer


def main() -> None:
    """
    アプリケーションのエントリーポイント。

    DataStore、BLEスキャナー、フィルタ、距離推定器、キャリブレーションを初期化し、
    Webサーバを起動する。
    """
    # データストアの初期化
    data_store = DataStore()

    # 設定の読み込み
    settings = data_store.load_settings()

    # 各モジュールの初期化
    ble_scanner = BLEScanner(
        scan_duration=settings["scan_duration_sec"],
        scan_interval=settings["scan_interval_sec"],
    )
    filter_pipeline = FilterPipeline(alpha=settings["alpha"])
    distance_estimator = DistanceEstimator(
        measured_power=settings["measured_power"],
        path_loss_exponent=settings["path_loss_exponent"],
    )
    calibration = Calibration()

    # Webサーバの起動
    web_server = WebServer(
        data_store=data_store,
        ble_scanner=ble_scanner,
        filter_pipeline=filter_pipeline,
        distance_estimator=distance_estimator,
        calibration=calibration,
        static_dir=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static"),
    )

    print("BLE RSSI距離推定システムを起動します...")
    print("http://127.0.0.1:5000 にアクセスしてください。")
    web_server.run()


if __name__ == "__main__":
    main()