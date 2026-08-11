// BLE RSSI距離推定システム 設定画面スクリプト

// DOM要素の取得
const inputP0 = document.getElementById('input-p0');
const inputN = document.getElementById('input-n');
const inputAlpha = document.getElementById('input-alpha');
const inputScanDuration = document.getElementById('input-scan-duration');
const inputScanInterval = document.getElementById('input-scan-interval');
const btnSave = document.getElementById('btn-save');
const btnCancel = document.getElementById('btn-cancel');
const messageDiv = document.getElementById('message');

// 設定の読み込み
async function loadSettings() {
    try {
        const response = await fetch('/api/settings');
        if (!response.ok) {
            const data = await response.json();
            showMessage(data.error || '設定の読み込みに失敗しました', true);
            return;
        }

        const settings = await response.json();
        inputP0.value = settings.measured_power;
        inputN.value = settings.path_loss_exponent;
        inputAlpha.value = settings.alpha;
        inputScanDuration.value = settings.scan_duration_sec;
        inputScanInterval.value = settings.scan_interval_sec;
    } catch (error) {
        console.error('設定の読み込みに失敗しました:', error);
        showMessage('設定の読み込みに失敗しました', true);
    }
}

// 設定の保存
async function saveSettings() {
    // バリデーション
    if (!validateSettings()) {
        return;
    }

    const settings = {
        measured_power: parseFloat(inputP0.value),
        path_loss_exponent: parseFloat(inputN.value),
        alpha: parseFloat(inputAlpha.value),
        scan_duration_sec: parseInt(inputScanDuration.value),
        scan_interval_sec: parseInt(inputScanInterval.value),
    };

    try {
        const response = await fetch('/api/settings', {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(settings),
        });

        if (!response.ok) {
            const data = await response.json();
            showMessage(data.error || '設定の保存に失敗しました', true);
            return;
        }

        showMessage('設定を保存しました');
    } catch (error) {
        console.error('設定の保存に失敗しました:', error);
        showMessage('設定の保存に失敗しました', true);
    }
}

// バリデーション
function validateSettings() {
    const p0 = parseFloat(inputP0.value);
    if (isNaN(p0) || p0 < -100 || p0 > 0) {
        showMessage('Measured Power (P₀) は -100.0〜0.0 の範囲で入力してください', true);
        return false;
    }

    const n = parseFloat(inputN.value);
    if (isNaN(n) || n < 1.0 || n > 5.0) {
        showMessage('環境減衰指数 (n) は 1.0〜5.0 の範囲で入力してください', true);
        return false;
    }

    const alpha = parseFloat(inputAlpha.value);
    if (isNaN(alpha) || alpha < 0.0 || alpha > 1.0) {
        showMessage('αフィルタ係数 (α) は 0.0〜1.0 の範囲で入力してください', true);
        return false;
    }

    const scanDuration = parseInt(inputScanDuration.value);
    if (isNaN(scanDuration) || scanDuration < 1 || scanDuration > 60) {
        showMessage('スキャン実行時間は 1〜60 の整数で入力してください', true);
        return false;
    }

    const scanInterval = parseInt(inputScanInterval.value);
    if (isNaN(scanInterval) || scanInterval < 0 || scanInterval > 60) {
        showMessage('スキャン待機時間は 0〜60 の整数で入力してください', true);
        return false;
    }

    return true;
}

// メッセージ表示
function showMessage(message, isError = false) {
    messageDiv.textContent = message;
    messageDiv.className = 'message' + (isError ? ' error' : '');
    messageDiv.style.display = 'block';

    // 3秒後に自動的に非表示
    setTimeout(() => {
        messageDiv.style.display = 'none';
    }, 3000);
}

// キャンセル処理
function cancelSettings() {
    // メイン画面に戻る
    window.location.href = '/';
}

// イベントリスナーの登録
btnSave.addEventListener('click', saveSettings);
btnCancel.addEventListener('click', cancelSettings);

// 初期表示
loadSettings();