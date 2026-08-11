"""
BLEスキャン制御モジュール。

bleakライブラリを使用してBLEビーコンをスキャンし、RSSI値を取得する。
設計書: [[04_ble_communication.md]]
"""

import asyncio
from typing import Callable, Dict, List, Optional

from bleak import BleakScanner


class BLEScanner:
    """
    BLEスキャン制御クラス。

    スキャンサイクル（3秒スキャン + 1秒待機）でBLEビーコンをスキャンする。
    """

    def __init__(
        self,
        scan_duration: int = 3,
        scan_interval: int = 1,
        callback: Optional[Callable[[str, str, float], None]] = None,
    ):
        """
        初期化。

        Args:
            scan_duration: スキャン実行時間（秒、デフォルト: 3）。
            scan_interval: スキャン待機時間（秒、デフォルト: 1）。
            callback: RSSI値受信時のコールバック（device_name, device_address, rssi）。
        """
        self.scan_duration = scan_duration
        self.scan_interval = scan_interval
        self.callback = callback
        self._is_running = False
        self._devices: Dict[str, Dict[str, object]] = {}

    async def start(self) -> None:
        """
        スキャンを開始する。

        スキャンサイクル（スキャン → 待機 → 再開）を継続的に実行する。
        """
        self._is_running = True
        while self._is_running:
            try:
                await self._scan_once()
            except Exception:
                # スキャンエラー時は一定時間後に自動再試行する
                await asyncio.sleep(5)
                continue

            if self._is_running:
                await asyncio.sleep(self.scan_interval)

    async def stop(self) -> None:
        """スキャンを停止する。"""
        self._is_running = False

    async def _scan_once(self) -> None:
        """
        1回のスキャンを実行する。

        スキャン実行時間（scan_duration）分スキャンし、RSSI値を収集する。
        """
        devices = await BleakScanner.discover(timeout=self.scan_duration, return_adv=True)

        for device, adv_data in devices:
            device_name = device.name or "Unknown"
            device_address = device.address
            rssi = adv_data.rssi

            self._devices[device_address] = {
                "name": device_name,
                "address": device_address,
                "rssi": rssi,
            }

            if self.callback:
                self.callback(device_name, device_address, rssi)

    def get_devices(self) -> List[Dict[str, object]]:
        """
        検出したデバイス一覧を返す。

        Returns:
            デバイス情報のリスト。
        """
        return list(self._devices.values())

    def get_rssi(self, device_address: str) -> Optional[float]:
        """
        指定デバイスの最新RSSI値を返す。

        Args:
            device_address: デバイスのMACアドレス。

        Returns:
            RSSI値。デバイスが見つからない場合はNone。
        """
        device = self._devices.get(device_address)
        if device:
            return device["rssi"]
        return None

    @property
    def is_running(self) -> bool:
        """スキャン実行中かどうかを返す。"""
        return self._is_running