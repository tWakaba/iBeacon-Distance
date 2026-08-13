"""
BLEスキャンのデバッグ用スクリプト。

実際にBLEスキャンを実行し、デバイスが検出されるか確認する。
"""

import asyncio


async def debug_scan() -> None:
    """BLEスキャンを実行して結果を表示する。"""
    from bleak import BleakScanner

    print("=== BLEスキャン開始 ===")
    try:
        devices = await BleakScanner.discover(timeout=5, return_adv=True)
        print(f"戻り値の型: {type(devices)}")
        print(f"検出デバイス数: {len(devices)}")

        for address, adv_data in devices.items():
            device_name = adv_data.local_name or "Unknown"
            print(f"  - デバイス名: {device_name}, アドレス: {address}, RSSI: {adv_data.rssi}")

    except Exception as e:
        print(f"エラー発生: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

    print("=== BLEスキャン終了 ===")


if __name__ == "__main__":
    asyncio.run(debug_scan())