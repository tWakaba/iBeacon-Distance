"""
BLEスキャンのデバッグ用スクリプト（コールバック方式）。

コールバックベースでBLEスキャンを実行し、詳細な情報を確認する。
"""

import asyncio
from bleak import BleakScanner


def detection_callback(device, advertisement_data):
    """デバイス検出時のコールバック。"""
    print(f"[検出] デバイス名: {device.name}, アドレス: {device.address}, RSSI: {advertisement_data.rssi}")
    print(f"  AdvertisementData: {advertisement_data}")


async def debug_scan_callback() -> None:
    """コールバック方式でBLEスキャンを実行する。"""
    print("=== BLEスキャン開始（コールバック方式） ===")

    scanner = BleakScanner(detection_callback=detection_callback)

    try:
        await scanner.start()
        print("スキャン開始: 10秒間待機します...")
        await asyncio.sleep(10)
        await scanner.stop()

        devices = scanner.discovered_devices
        print(f"検出デバイス数: {len(devices)}")
        for device in devices:
            print(f"  - デバイス名: {device.name}, アドレス: {device.address}, RSSI: {device.rssi}")

    except Exception as e:
        print(f"エラー発生: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

    print("=== BLEスキャン終了 ===")


if __name__ == "__main__":
    asyncio.run(debug_scan_callback())