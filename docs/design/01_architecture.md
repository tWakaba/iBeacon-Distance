---
title: BLE RSSI距離推定システム アーキテクチャ設計書
version: 1.0.0
status: レビュー待ち
date: 2026-08-11
source: [[ble_rssi_distance_estimation_requirements.md]]
---

# BLE RSSI距離推定システム アーキテクチャ設計書

## 1. 文書情報

| 項目       | 内容                                             |
| ---------- | ------------------------------------------------ |
| 文書名     | BLE RSSI距離推定システム アーキテクチャ設計書    |
| バージョン | 1.0.0                                            |
| 作成日     | 2026-08-11                                       |
| ステータス | レビュー待ち                                     |
| 上位文書   | [[ble_rssi_distance_estimation_requirements.md]] |

## 2. 技術スタック

| 項目                 | 内容                               |
| -------------------- | ---------------------------------- |
| 対象プラットフォーム | Windows 11 デスクトップ            |
| 開発言語             | Python                             |
| GUI                  | Web技術（HTML / CSS / JavaScript） |
| BLE通信              | bleakライブラリ                    |
| Webサーバ            | Flask                              |
| リアルタイム通信     | WebSocket（websocketsライブラリ）  |
| データ保存           | JSON形式のファイル保存             |

## 3. システム構成

### 3.1 レイヤー構造（3層分離）

```
┌─────────────────────────────────────┐
│  UI層 (Web)                         │
│  - HTML / CSS / JavaScript          │
│  - 表示・操作受付のみ                │
├─────────────────────────────────────┤
│  ロジック層 (Python)                │
│  - BLEスキャン制御 (bleak)          │
│  - フィルタリング処理               │
│  - 距離推定処理                     │
│  - キャリブレーション処理           │
├─────────────────────────────────────┤
│  データ層 (Python)                  │
│  - JSONファイル保存・読込           │
│  - 設定データ管理                   │
└─────────────────────────────────────┘
```

### 3.2 レイヤー間の依存関係

- **UI層** → **ロジック層**（HTTP / WebSocket経由）
- **ロジック層** → **データ層**（直接呼び出し）
- **データ層** → 外部依存なし

各レイヤーは上位レイヤーのみに依存し、下位レイヤーへの依存は持たない。

## 4. モジュール分割

| モジュール名         | レイヤー | 役割                           | 対応要件       |
| -------------------- | -------- | ------------------------------ | -------------- |
| `ble_scanner`        | ロジック | bleakを使用したBLEスキャン制御 | FR-101〜104    |
| `filter`             | ロジック | メディアンフィルタ・αフィルタ  | FR-201〜204    |
| `distance_estimator` | ロジック | 距離推定計算                   | FR-301〜304    |
| `calibration`        | ロジック | 3点キャリブレーション          | FR-401〜405    |
| `data_store`         | データ   | JSONファイル保存・読込         | FR-405, IR-202 |
| `web_server`         | ロジック | Web UI配信・API提供            | FR-501〜503    |

### 4.1 モジュール間の依存関係

```
web_server
  ├── ble_scanner
  ├── filter
  ├── distance_estimator
  ├── calibration
  └── data_store

ble_scanner → filter → distance_estimator
calibration → ble_scanner, data_store
```

## 5. データフロー

### 5.1 距離推定フロー

```
BLEビーコン
    ↓ (RSSI)
ble_scanner
    ↓ (RSSI生値)
filter (メディアンフィルタ → αフィルタ)
    ↓ (平滑化RSSI)
distance_estimator
    ↓ (推定距離)
web_server
    ↓ (WebSocket)
UI層 (表示)
```

### 5.2 キャリブレーションフロー

```
UI層 (キャリブレーション開始)
    ↓ (HTTP)
web_server
    ↓
calibration
    ↓ (3地点測定指示)
ble_scanner
    ↓ (RSSI収集)
calibration (トリム平均・パラメータ算出)
    ↓ (結果保存)
data_store (calibration.json)
    ↓ (結果返却)
web_server
    ↓ (HTTP)
UI層 (結果表示)
```

## 6. 設定データ管理

| 設定項目               | 保存先           | 管理方法                       |
| ---------------------- | ---------------- | ------------------------------ |
| P₀（Measured Power）   | settings.json    | 設定画面から変更可能           |
| n（環境減衰指数）      | settings.json    | 設定画面から変更可能           |
| α（フィルタ重み係数）  | settings.json    | 設定画面から変更可能           |
| キャリブレーション結果 | calibration.json | キャリブレーション実行時に更新 |

## 7. 関連文書

- [[ble_rssi_distance_estimation_requirements.md]]: 上位文書（要件定義書）
- [[02_data_model.md]]: データモデル設計書
- [[03_algorithm.md]]: アルゴリズム設計書
- [[04_ble_communication.md]]: BLE通信設計書
- [[05_sequence_diagrams.md]]: シーケンス設計書
- [[06_web_ui.md]]: Web UI設計書
