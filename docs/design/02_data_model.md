---
title: BLE RSSI距離推定システム データモデル設計書
version: 1.0.0
status: レビュー待ち
date: 2026-08-11
source: [[ble_rssi_distance_estimation_requirements.md]]
---

# BLE RSSI距離推定システム データモデル設計書

## 1. 文書情報

| 項目       | 内容                                             |
| ---------- | ------------------------------------------------ |
| 文書名     | BLE RSSI距離推定システム データモデル設計書      |
| バージョン | 1.0.0                                            |
| 作成日     | 2026-08-11                                       |
| ステータス | レビュー待ち                                     |
| 上位文書   | [[ble_rssi_distance_estimation_requirements.md]] |

## 2. データ保存方式

本システムでは、データを **JSON形式のファイル** として保存する。

### 2.1 ファイル構成

```
config/
  settings.json        # 設定データ（P₀, n, α）
  calibration.json     # キャリブレーション結果
```

### 2.2 ファイル配置場所

- アプリケーションの実行ディレクトリ配下の `config/` ディレクトリに配置する
- 初回起動時に `config/` ディレクトリが存在しない場合は自動生成する

## 3. 設定データ（settings.json）

### 3.1 スキーマ定義

```json
{
  "measured_power": -59.0,
  "path_loss_exponent": 2.5,
  "alpha": 0.3,
  "scan_duration_sec": 3,
  "scan_interval_sec": 1
}
```

### 3.2 フィールド定義

| フィールド名         | 型      | 必須 | デフォルト値 | 説明                        | 対応要件 |
| -------------------- | ------- | ---- | ------------ | --------------------------- | -------- |
| `measured_power`     | float   | 必須 | -59.0        | 1m地点での基準RSSI値（P₀）  | FR-304   |
| `path_loss_exponent` | float   | 必須 | 2.5          | 環境減衰指数（n）           | FR-304   |
| `alpha`              | float   | 必須 | 0.3          | αフィルタの重み係数（0〜1） | FR-204   |
| `scan_duration_sec`  | integer | 必須 | 3            | スキャン実行時間（秒）      | FR-102   |
| `scan_interval_sec`  | integer | 必須 | 1            | スキャン待機時間（秒）      | FR-102   |

### 3.3 バリデーションルール

| フィールド名         | バリデーションルール                   |
| -------------------- | -------------------------------------- |
| `measured_power`     | 数値であること（-100.0 〜 0.0 の範囲） |
| `path_loss_exponent` | 数値であること（1.0 〜 5.0 の範囲）    |
| `alpha`              | 数値であること（0.0 〜 1.0 の範囲）    |
| `scan_duration_sec`  | 正の整数であること（1 〜 60 の範囲）   |
| `scan_interval_sec`  | 非負の整数であること（0 〜 60 の範囲） |

## 4. キャリブレーションデータ（calibration.json）

### 4.1 スキーマ定義

```json
{
  "calibrated_at": "2026-08-11T00:00:00",
  "measurements": {
    "1m": {
      "rssi_values": [-58.0, -59.0, -60.0, -58.5, -59.5],
      "trim_mean": -59.0
    },
    "5m": {
      "rssi_values": [-74.0, -75.0, -76.0, -74.5, -75.5],
      "trim_mean": -75.0
    },
    "10m": {
      "rssi_values": [-84.0, -85.0, -86.0, -84.5, -85.5],
      "trim_mean": -85.0
    }
  },
  "result": {
    "measured_power": -59.0,
    "path_loss_exponent": 2.5
  }
}
```

### 4.2 フィールド定義

| フィールド名                 | 型     | 必須 | 説明                                       | 対応要件 |
| ---------------------------- | ------ | ---- | ------------------------------------------ | -------- |
| `calibrated_at`              | string | 必須 | キャリブレーション実行日時（ISO 8601形式） | FR-405   |
| `measurements.1m`            | object | 必須 | 1m地点の測定データ                         | FR-401   |
| `measurements.5m`            | object | 必須 | 5m地点の測定データ                         | FR-401   |
| `measurements.10m`           | object | 必須 | 10m地点の測定データ                        | FR-401   |
| `measurements.*.rssi_values` | array  | 必須 | 測定したRSSI値の配列（float）              | FR-402   |
| `measurements.*.trim_mean`   | float  | 必須 | トリム平均値（上下20%切り落とし後の平均）  | FR-402   |
| `result.measured_power`      | float  | 必須 | 算出されたMeasured Power（P₀）             | FR-403   |
| `result.path_loss_exponent`  | float  | 必須 | 算出された環境減衰指数（n）                | FR-404   |

### 4.3 バリデーションルール

| フィールド名                 | バリデーションルール                   |
| ---------------------------- | -------------------------------------- |
| `calibrated_at`              | ISO 8601形式の日時文字列であること     |
| `measurements.*.rssi_values` | 数値の配列であること（要素数 1 以上）  |
| `measurements.*.trim_mean`   | 数値であること（-100.0 〜 0.0 の範囲） |
| `result.measured_power`      | 数値であること（-100.0 〜 0.0 の範囲） |
| `result.path_loss_exponent`  | 数値であること（1.0 〜 5.0 の範囲）    |

## 5. データアクセス仕様

### 5.1 読み込み

- アプリケーション起動時に `settings.json` を読み込む
- キャリブレーション結果が必要な場合は `calibration.json` を読み込む
- ファイルが存在しない場合はデフォルト値で初期化する

### 5.2 書き込み

- 設定変更時: `settings.json` に即時書き込み
- キャリブレーション完了時: `calibration.json` に即時書き込み

### 5.3 エラーハンドリング

| エラー種別           | 対応                                         |
| -------------------- | -------------------------------------------- |
| ファイルが存在しない | デフォルト値で初期化し、新規作成する         |
| JSON形式が不正       | エラーログを出力し、デフォルト値で初期化する |
| バリデーションエラー | エラーログを出力し、デフォルト値で初期化する |
| 書き込み失敗         | エラーログを出力し、ユーザーに通知する       |

## 6. 関連文書

- [[ble_rssi_distance_estimation_requirements.md]]: 上位文書（要件定義書）
- [[01_architecture.md]]: アーキテクチャ設計書
- [[03_algorithm.md]]: アルゴリズム設計書
- [[04_ble_communication.md]]: BLE通信設計書
- [[05_sequence_diagrams.md]]: シーケンス設計書
- [[06_web_ui.md]]: Web UI設計書
