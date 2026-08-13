---
title: スキャン状態の共有設計（メイン画面とキャリブレーション画面）
category: UI設計
tags: [BLE, スキャン, 画面共有, 設計]
date: 2026-08-12
updated: 2026-08-13
---

# スキャン状態の共有設計（メイン画面とキャリブレーション画面）

## 概要

メイン画面とキャリブレーション画面で「スキャン開始」「スキャン停止」「対象デバイス」の操作を共有する設計についての知見を記録する。

## 1. 背景

キャリブレーション画面でデバイスを選択するには、事前にメイン画面でスキャンを開始しておく必要があった。キャリブレーション画面から独立してスキャン操作ができるようにするため、スキャン操作を両画面で共有する設計に変更した。

## 2. 設計方針

### スキャン状態の管理

- スキャン状態は**サーバー側で管理**する
- メイン画面とキャリブレーション画面でスキャン状態を共有する
- 各画面は現在のスキャン状態（開始中/停止中）を表示する
- スキャン状態は `GET /api/scan/status` で取得する

### API一覧

| API                | メソッド | 説明                                                |
| ------------------ | -------- | --------------------------------------------------- |
| `/api/scan/start`  | POST     | スキャンを開始する                                  |
| `/api/scan/stop`   | POST     | スキャンを停止する                                  |
| `/api/scan/status` | GET      | 現在のスキャン状態を返す（`{"is_scanning": bool}`） |

## 3. 実装上のポイント

- スキャン状態はサーバー側で一元管理するため、画面間で状態の不整合が発生しない
- 各画面はページロード時と定期ポーリング（5秒）でスキャン状態を取得し、ボタンの表示状態を更新する
- スキャン停止中は「測定開始」「キャリブレーション実行」ボタンを無効化する

## 4. 画面遷移時の自動スキャン停止

- ホーム画面⇔キャリブレーション画面の遷移時は、スキャン実行中であれば**スキャンを自動停止**してから遷移する
- ナビゲーションリンクに `id` を付与し、クリック時に `stopScanBeforeLeave()` でスキャンを停止してから `window.location.href` で遷移する
- `beforeunload` イベントでもスキャンを停止する（ブラウザの戻るボタン・URL直接入力にも対応）

### 実装例（main.js / calibration.js）

```js
// 画面遷移前にスキャンを停止する
async function stopScanBeforeLeave(event, href) {
  if (isScanning) {
    event.preventDefault();
    await stopScan();
    window.location.href = href;
  }
}

// ページ離脱時にもスキャンを停止する
window.addEventListener("beforeunload", () => {
  if (isScanning) {
    stopScan();
  }
});
```

## 5. BLEスキャナー側の注意点

- iBeaconデバイスのみを登録する（非iBeaconデバイスは `_on_detection` 内で `return` して無視）
- スキャン停止時（`stop()`）にデバイス一覧（`_devices`）をクリアする
  - これにより、スキャン開始・停止を繰り返してもデバイスが重複しない

## 6. 関連ファイル

- `app/web_server.py`: `_api_scan_status`（スキャン状態API）
- `app/ble_scanner.py`: iBeaconのみ登録、停止時クリア
- `static/calibration.html`: キャリブレーション画面（スキャン操作追加済み）
- `static/js/calibration.js`: キャリブレーション画面のJavaScript
- `static/js/main.js`: メイン画面のJavaScript
- `tests/test_api_routes.py`: `test_scan_status`（スキャン状態APIのテスト）

## 7. 関連文書

- [[06_web_ui.md]]: Web UI設計書
- [[ble_scanner_event_driven.md]]: BLEスキャナーのイベントドリブン方式
