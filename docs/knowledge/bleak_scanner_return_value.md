# BleakScanner.discover(return_adv=True) の戻り値構造

## 概要

bleakライブラリの `BleakScanner.discover(return_adv=True)` の戻り値構造について、実機確認で判明した事実を記録する。

## 戻り値の構造

**実際の構造（Windows 11 + bleak 3.0.2）:**

```python
{
    "デバイスアドレス（文字列）": (device_object, advertisement_data_object),
    ...
}
```

### 詳細

- **戻り値の型**: `dict`
- **キー**: デバイスのMACアドレス（文字列、例: `"40:11:BC:96:34:6A"`）
- **値**: `tuple` で、要素数は2
  - `tuple[0]`: `BLEDevice` オブジェクト
  - `tuple[1]`: `AdvertisementData` オブジェクト

## よくある誤認

### 誤認1: 戻り値がリスト

```python
# 誤り
devices = await BleakScanner.discover(timeout=5, return_adv=True)
for device, adv_data in devices:  # これは動作しない
    ...
```

### 誤認2: 値が AdvertisementData オブジェクト

```python
# 誤り
devices = await BleakScanner.discover(timeout=5, return_adv=True)
for address, adv_data in devices.items():
    name = adv_data.local_name  # AttributeError: 'tuple' object has no attribute 'local_name'
    ...
```

## 正しい実装例

### パターン1: タプル判定を含む安全な実装

```python
from bleak import BleakScanner

async def scan_devices():
    devices = await BleakScanner.discover(timeout=5, return_adv=True)

    for address, adv_data in devices.items():
        # タプル構造を判定
        if isinstance(adv_data, tuple):
            device_obj, adv_obj = adv_data[0], adv_data[1]
            device_name = getattr(adv_obj, 'local_name', None) or getattr(device_obj, 'name', None) or "Unknown"
            rssi = getattr(adv_obj, 'rssi', None) or getattr(device_obj, 'rssi', None)
        else:
            # オブジェクトの場合（バージョン依存）
            device_name = getattr(adv_data, 'local_name', None) or "Unknown"
            rssi = getattr(adv_data, 'rssi', None)

        print(f"検出: {device_name}, {address}, RSSI: {rssi}")
```

### パターン2: コールバック方式

```python
from bleak import BleakScanner

def detection_callback(device, advertisement_data):
    print(f"検出: {device.name}, {device.address}, RSSI: {advertisement_data.rssi}")

scanner = BleakScanner(detection_callback=detection_callback)
await scanner.start()
await asyncio.sleep(10)
await scanner.stop()
```

## バージョン情報

- **bleak**: 3.0.2
- **Python**: 3.14.7
- **OS**: Windows 11

## 注意点

- バージョンによって戻り値構造が異なる可能性がある
- `return_adv=True` を指定しない場合は、戻り値の構造が異なる
- タプル構造は `return_adv=True` を指定した場合の動作

## 関連ファイル

- `app/ble_scanner.py`: 本プロジェクトのBLEスキャナー実装
- `tests/debug_ble_scan2.py`: コールバック方式のデバッグスクリプト

## 参考

- [bleak公式ドキュメント](https://bleak.readthedocs.io/)
- 実機確認日: 2026-08-11
