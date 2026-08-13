---
title: BLEスキャナーのイベントドリブン方式への移行とタイムスタンプ問題
category: BLE
tags: [BLE, bleak, イベントドリブン, タイムスタンプ, トラブルシューティング]
date: 2026-08-12
---

# BLEスキャナーのイベントドリブン方式への移行とタイムスタンプ問題

## 概要

BLEスキャナーをポーリング方式（`discover()` のループ）からイベントドリブン方式（`detection_callback`）へ移行した際の知見と、実機確認で発生したタイムスタンプの基準不一致問題の解決方法を記録する。

## 1. イベントドリブン方式への移行

### 変更前（ポーリング方式）

```python
async def start(self) -> None:
    self._is_running = True
    while self._is_running:
        devices = await BleakScanner.discover(timeout=3, return_adv=True)
        # デバイス処理...
        await asyncio.sleep(1)  # 1秒待機
```

- 3秒スキャン + 1秒待機のループを継続的に実行
- ビーコンが存在しなくてもスキャンループが回り続ける
- CPUリソースを無駄に消費

### 変更後（イベントドリブン方式）

```python
async def start(self) -> None:
    self._is_running = True
    self._scanner = BleakScanner(detection_callback=self._on_detection)
    await self._scanner.start()
    # スキャン停止まで待機（タスクの寿命をスキャン実行期間に合わせる）
    while self._is_running:
        await asyncio.sleep(1)

def _on_detection(self, device, advertisement_data) -> None:
    # デバイス検出時に自動的に呼び出される
    ...
```

- `BleakScanner(detection_callback=...)` でデバイス検出時にコールバックが自動呼び出し
- ポーリングループが不要になり、CPUリソースを削減
- ビーコン検出が即座に反映される（最大3秒の遅延がなくなる）

### 重要なポイント

- `start()` はスキャン停止まで待機する必要がある（`while self._is_running: await asyncio.sleep(1)`）
  - これがないと `BleakScanner.start()` の呼び出しが完了した時点でタスクが完了してしまい、`web_server.py` のタスクライフサイクル管理が壊れる
- `stop()` は `_scanner.stop()` を呼び出し、`_is_running = False` に設定する
- `web_server.py` の `_run_scan()` は `try/finally` でキャンセル時・エラー時も確実にスキャナーを停止する

## 2. タイムスタンプの基準不一致問題（重要）

### 症状

- ホーム画面で距離・RSSIが表示されない
- コンソールに「データが古すぎます」が連続表示される

### 原因

サーバー側とフロントエンド側でタイムスタンプの基準が異なっていた。

| 側                   | タイムスタンプ形式                | 基準                                         |
| -------------------- | --------------------------------- | -------------------------------------------- |
| サーバー側（修正前） | `asyncio.get_event_loop().time()` | イベントループ起動からの経過秒数（小さな値） |
| フロントエンド側     | `Date.now() / 1000`               | Unixエポック秒（巨大な値）                   |

フロントエンドで `Date.now() / 1000 - timestamp` を計算すると、基準が異なるため `age` が常に巨大な値となり、**5秒以上古い**と判定されてデータが常に破棄されていた。

### 修正

サーバー側のタイムスタンプを `time.time()`（Unixエポック秒）に統一する。

```python
# 修正前
"timestamp": asyncio.get_event_loop().time(),

# 修正後
"timestamp": time.time(),
```

### 教訓

- サーバーとクライアントでタイムスタンプを共有する場合は、必ず**Unixエポック秒（`time.time()`）**を使用する
- `asyncio.get_event_loop().time()` はイベントループ内のモノトニッククロックであり、クライアントとの共有には不適切

## 3. ビーコン検出間隔とタイムスタンプ検証の閾値調整

### 症状

- キャリブレーションの10m地点・1m地点で測定結果が表示されない
- ホーム画面で「データが古すぎます」が表示される

### 原因

イベントドリブン方式では、ビーコンが検出されるたびに `timestamp` が更新されるが、**ビーコンの検出間隔が距離や環境により変動**する。遠距離（10m地点）や検出間隔が長いビーコンでは、`getRssi()` を呼び出した時点で最後の検出から5秒以上経過していることがある。

### 修正

タイムスタンプ検証の閾値を画面ごとに適切に設定する。

| 画面                                   | 閾値 | 理由                                                               |
| -------------------------------------- | ---- | ------------------------------------------------------------------ |
| ホーム画面（`main.js`）                | 60秒 | ビーコン検出間隔が長い場合でも表示が途切れないようにする           |
| キャリブレーション（`calibration.js`） | 30秒 | 意図的な測定のため、ビーコンが検出されていればRSSI値は有効とみなす |

### 教訓

- イベントドリブン方式では、ビーコンの検出間隔が距離や環境により変動するため、タイムスタンプ検証の閾値は**実機での検出間隔を考慮して設定**する必要がある
- キャリブレーションは意図的な測定のため、ビーコンが検出されていれば（`rssi` が `null` でなければ）RSSI値は有効とみなせる

## 4. 関連ファイル

- `app/ble_scanner.py`: BLEスキャナー実装（イベントドリブン方式）
- `app/web_server.py`: Webサーバ（スキャンタスク管理）
- `static/js/main.js`: ホーム画面（タイムスタンプ検証: 60秒）
- `static/js/calibration.js`: キャリブレーション画面（タイムスタンプ検証: 30秒）

## 5. 関連文書

- [[ble_rssi_distance_estimation_requirements.md]]: 要件定義書
- [[04_ble_communication.md]]: BLE通信設計書
- [[bleak_scanner_return_value.md]]: BleakScannerの戻り値構造
