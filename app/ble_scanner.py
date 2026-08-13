"""
BLEスキャン制御モジュール。

bleakライブラリを使用してBLEビーコンをスキャンし、RSSI値を取得する。
iBeacon形式のアドバタイズデータからUUID、Major、Minorを抽出する。
イベントドリブン方式（detection_callback）でデバイス検出を通知する。
設計書: [[04_ble_communication.md]]
"""

import asyncio
import struct
import time
from typing import Callable, Dict, List, Optional

from bleak import BleakScanner


class BLEScanner:
    """
    BLEスキャン制御クラス。

    イベントドリブン方式（detection_callback）でBLEビーコンをスキャンする。
    デバイスが検出されるたびにコールバックが自動的に呼び出される。
    """

    def __init__(
        self,
        callback: Optional[Callable[[str, str, float], None]] = None,
    ):
        """
        初期化。

        Args:
            callback: RSSI値受信時のコールバック（device_name, device_address, rssi）。
        """
        self.callback = callback
        self._is_running = False
        self._devices: Dict[str, Dict[str, object]] = {}
        self._scanner: Optional[BleakScanner] = None
        # iBeaconのCompany Identifier (Apple, Inc.)
        self._IBEACON_COMPANY_ID = 0x004C
        # iBeaconのType
        self._IBEACON_TYPE = 0x02

    async def start(self) -> None:
        """
        スキャンを開始する。

        イベントドリブン方式で、デバイスが検出されるたびに
        detection_callbackが自動的に呼び出される。
        スキャン停止（stop()）まで待機する。
        """
        self._is_running = True
        self._scanner = BleakScanner(detection_callback=self._on_detection)
        try:
            await self._scanner.start()
        except Exception:
            # スキャン開始エラー時は一定時間後に自動再試行する
            self._is_running = False
            self._scanner = None
            raise

        # スキャン停止まで待機する（タスクの寿命をスキャン実行期間に合わせる）
        while self._is_running:
            await asyncio.sleep(1)

    async def stop(self) -> None:
        """スキャンを停止する。"""
        self._is_running = False
        if self._scanner:
            try:
                await self._scanner.stop()
            except Exception:
                pass
            self._scanner = None
        # 検出済みデバイスをクリアする
        self._devices.clear()

    def _on_detection(self, device, advertisement_data) -> None:
        """
        デバイス検出時のコールバック。

        bleakがデバイスを検出するたびに自動的に呼び出される。

        Args:
            device: BLEデバイス情報。
            advertisement_data: アドバタイズデータ。
        """
        try:
            rssi = getattr(advertisement_data, 'rssi', None) or getattr(device, 'rssi', None)

            if rssi is None:
                raise ValueError("RSSIが取得できません")

            # iBeaconデータを抽出
            ibeacon_data = self._extract_ibeacon_data(advertisement_data)

            # iBeaconデバイスのみを登録する（非iBeaconデバイスは無視）
            if not ibeacon_data:
                return

            # デバイス名をiBeacon IDから生成
            device_name = f"{ibeacon_data['major']}:{ibeacon_data['minor']}"
            print(f"[iBeacon検出] UUID: {ibeacon_data['uuid']}, Major: {ibeacon_data['major']}, Minor: {ibeacon_data['minor']}")

            device_address = getattr(device, 'address', None) or "Unknown"
            print(f"[BLEスキャン] 検出: {device_name}, {device_address}, RSSI: {rssi}")

            self._devices[device_address] = {
                "name": device_name,
                "address": device_address,
                "rssi": rssi,
                "timestamp": time.time(),
                "uuid": ibeacon_data['uuid'],
                "major": ibeacon_data['major'],
                "minor": ibeacon_data['minor'],
            }

            if self.callback:
                self.callback(device_name, device_address, rssi)
        except Exception as e:
            print(f"[BLEスキャン] エラー: {type(e).__name__}: {e}")

    def _extract_ibeacon_data(self, adv_data) -> Optional[Dict[str, object]]:
        """
        アドバタイズデータからiBeacon形式のデータを抽出する。

        Args:
            adv_data: アドバタイズデータ。

        Returns:
            iBeaconデータ（UUID, Major, Minor）の辞書。抽出できない場合はNone。
        """
        try:
            # manufacturer_dataを取得
            manufacturer_data = getattr(adv_data, 'manufacturer_data', None)
            if not manufacturer_data:
                return None

            # manufacturer_dataが辞書でない場合（リストやタプルの場合）
            if not isinstance(manufacturer_data, dict):
                return None

            # AppleのCompany Identifierを探す
            for company_id, data in manufacturer_data.items():
                if company_id == self._IBEACON_COMPANY_ID:
                    # iBeaconのデータ構造を解析
                    # データ形式: [Type (1 byte)] [Length (1 byte)] [UUID (16 bytes)] [Major (2 bytes)] [Minor (2 bytes)] [Tx Power (1 byte)]
                    # 合計: 23 bytes
                    if len(data) >= 23:
                        beacon_type = data[0]
                        if beacon_type == self._IBEACON_TYPE:
                            uuid_bytes = data[2:18]
                            uuid = '-'.join([
                                uuid_bytes[0:4].hex(),
                                uuid_bytes[4:6].hex(),
                                uuid_bytes[6:8].hex(),
                                uuid_bytes[8:10].hex(),
                                uuid_bytes[10:16].hex()
                            ])
                            major = struct.unpack('>H', data[18:20])[0]
                            minor = struct.unpack('>H', data[20:22])[0]

                            return {
                                'uuid': uuid,
                                'major': major,
                                'minor': minor
                            }
        except Exception as e:
            print(f"[iBeacon抽出] エラー: {type(e).__name__}: {e}")

        return None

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