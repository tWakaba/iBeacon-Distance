// BLE RSSI距離推定システム キャリブレーション画面スクリプト

// DOM要素の取得
const btnStart = document.getElementById('btn-start');
const btnStop = document.getElementById('btn-stop');
const scanStatus = document.getElementById('scan-status');
const navHome = document.getElementById('nav-home');
const deviceSelect = document.getElementById('device-select');
const btnMeasure1m = document.getElementById('btn-measure-1m');
const btnMeasure5m = document.getElementById('btn-measure-5m');
const btnMeasure10m = document.getElementById('btn-measure-10m');
const btnCalculate = document.getElementById('btn-calculate');
const result1m = document.getElementById('result-1m');
const result5m = document.getElementById('result-5m');
const result10m = document.getElementById('result-10m');
const calibrationResult = document.getElementById('calibration-result');
const resultP0 = document.getElementById('result-p0');
const resultN = document.getElementById('result-n');

// スキャン状態
let isScanning = false;

// 測定結果の保持
const measurements = {
    '1m': [],
    '5m': [],
    '10m': [],
};

// デバイス一覧の取得と表示
async function loadDevices() {
    try {
        const response = await fetch('/api/devices');
        const devices = await response.json();

        const currentValue = deviceSelect.value;
        deviceSelect.innerHTML = '<option value="">-- デバイスを選択 --</option>';

        devices.forEach(device => {
            const option = document.createElement('option');
            option.value = device.address;
            // デバイス名とUUIDを表示（ホーム画面と同じ形式）
            const displayText = device.uuid 
                ? `${device.name} (${device.uuid})` 
                : device.name;
            option.textContent = displayText;
            deviceSelect.appendChild(option);
        });

        if (currentValue) {
            deviceSelect.value = currentValue;
        }
    } catch (error) {
        console.error('デバイス一覧の取得に失敗しました:', error);
    }
}

// スキャン状態の取得
async function loadScanStatus() {
    try {
        const response = await fetch('/api/scan/status');
        if (!response.ok) {
            return;
        }
        const data = await response.json();
        updateScanStatusUI(data.is_scanning);
    } catch (error) {
        console.error('スキャン状態の取得に失敗しました:', error);
    }
}

// スキャン状態UIの更新
function updateScanStatusUI(scanning) {
    isScanning = scanning;
    if (scanning) {
        btnStart.disabled = true;
        btnStop.disabled = false;
        scanStatus.textContent = 'スキャン状態: 実行中';
    } else {
        btnStart.disabled = false;
        btnStop.disabled = true;
        scanStatus.textContent = 'スキャン状態: 停止中';
    }
    updateMeasureButtons();
}

// 測定ボタン・キャリブレーション実行ボタンの有効/無効を更新
function updateMeasureButtons() {
    btnMeasure1m.disabled = !isScanning;
    btnMeasure5m.disabled = !isScanning;
    btnMeasure10m.disabled = !isScanning;
    btnCalculate.disabled = !isScanning;
}

// スキャン開始
async function startScan() {
    try {
        const response = await fetch('/api/scan/start', { method: 'POST' });
        if (!response.ok) {
            const data = await response.json();
            alert(data.error || 'スキャンの開始に失敗しました');
            return;
        }

        updateScanStatusUI(true);

        // デバイス一覧を定期更新
        loadDevices();
        setInterval(loadDevices, 10000);
    } catch (error) {
        console.error('スキャン開始に失敗しました:', error);
    }
}

// スキャン停止
async function stopScan() {
    try {
        const response = await fetch('/api/scan/stop', { method: 'POST' });
        if (!response.ok) {
            const data = await response.json();
            alert(data.error || 'スキャンの停止に失敗しました');
            return;
        }

        updateScanStatusUI(false);
    } catch (error) {
        console.error('スキャン停止に失敗しました:', error);
    }
}

// デバイスのRSSI値を取得（新しい値を待つ）
async function getRssi(address) {
    try {
        // 最新のRSSI値を取得するために、少し待機してから取得
        await new Promise(resolve => setTimeout(resolve, 100));
        const response = await fetch('/api/devices');
        const devices = await response.json();
        const device = devices.find(d => d.address === address);
        const rssi = device ? device.rssi : null;
        const timestamp = device ? device.timestamp : null;
        const age = timestamp ? (Date.now() / 1000 - timestamp) : null;
        
        console.log(`[キャリブレーション] RSSI取得: ${rssi} dBm, 経過時間: ${age ? age.toFixed(1) : 'N/A'}秒 (address: ${address})`);
        
        // 30秒以上古いデータは使用しない
        // イベントドリブン方式ではビーコン検出間隔が距離により変動するため、
        // ビーコンの検出間隔が長い場合でも測定できるよう30秒に設定
        // キャリブレーションは意図的な測定のため、ビーコンが検出されていれば
        // RSSI値は有効とみなす（検出されていなければrssiがnullになる）
        if (age !== null && age > 30) {
            console.warn(`[キャリブレーション] データが古すぎます: ${age.toFixed(1)}秒`);
            return null;
        }
        
        return rssi;
    } catch (error) {
        console.error('RSSI値の取得に失敗しました:', error);
        return null;
    }
}

// 測定処理
async function measure(point, button, resultElement) {
    const address = deviceSelect.value;
    if (!address) {
        alert('対象デバイスを選択してください');
        return;
    }

    button.disabled = true;
    button.textContent = '測定中...';

    try {
        console.log(`[キャリブレーション] ${point}の測定開始`);
        // 複数回測定して平均を算出（簡易実装: 3回測定）
        let sum = 0;
        let count = 0;
        
        for (let i = 0; i < 3; i++) {
            console.log(`[キャリブレーション] ${point} - 測定${i+1}回目開始`);
            // スキャンサイクル（3秒）を考慮して待機
            // 初回は待機しない、2回目以降は3.5秒待機
            if (i > 0) {
                console.log(`[キャリブレーション] ${point} - 3.5秒待機中...`);
                await new Promise(resolve => setTimeout(resolve, 3500));
            }
            
            // 現在のRSSI値を取得（同じ値でもOK、時間経過による異なるタイミングの測定とする）
            const rssi = await getRssi(address);
            if (rssi !== null) {
                console.log(`[キャリブレーション] ${point} - 測定${i+1}回目: ${rssi} dBm`);
                sum += rssi;
                count++;
            } else {
                console.warn(`[キャリブレーション] ${point} - 測定${i+1}回目: RSSI取得失敗`);
            }
        }

        if (count === 0) {
            alert('RSSI値が取得できませんでした');
            return;
        }

        const avg = sum / count;
        measurements[point] = avg;
        resultElement.textContent = avg.toFixed(1);
        console.log(`[キャリブレーション] ${point}の測定完了: 平均=${avg.toFixed(1)} dBm (${count}回の測定)`);

        // 3地点全て測定されたら実行ボタンを有効化
        if (measurements['1m'] !== null && measurements['5m'] !== null && measurements['10m'] !== null) {
            btnCalculate.disabled = false;
        }
    } catch (error) {
        console.error('測定に失敗しました:', error);
        alert('測定に失敗しました');
    } finally {
        button.disabled = false;
        button.textContent = '測定開始';
    }
}

// キャリブレーション実行
async function calculateCalibration() {
    try {
        btnCalculate.disabled = true;

        const response = await fetch('/api/calibration', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                measurements: measurements,
            }),
        });

        if (!response.ok) {
            const data = await response.json();
            alert(data.error || 'キャリブレーションに失敗しました');
            return;
        }

        const data = await response.json();
        resultP0.textContent = data.result.measured_power.toFixed(1);
        resultN.textContent = data.result.path_loss_exponent.toFixed(2);
        calibrationResult.style.display = 'block';
    } catch (error) {
        console.error('キャリブレーション実行に失敗しました:', error);
        alert('キャリブレーション実行に失敗しました');
    } finally {
        btnCalculate.disabled = false;
    }
}

// 画面遷移前にスキャンを停止する
async function stopScanBeforeLeave(event, href) {
    if (isScanning) {
        event.preventDefault();
        await stopScan();
        window.location.href = href;
    }
}

// イベントリスナーの登録
btnStart.addEventListener('click', startScan);
btnStop.addEventListener('click', stopScan);
btnMeasure1m.addEventListener('click', () => measure('1m', btnMeasure1m, result1m));
btnMeasure5m.addEventListener('click', () => measure('5m', btnMeasure5m, result5m));
btnMeasure10m.addEventListener('click', () => measure('10m', btnMeasure10m, result10m));
btnCalculate.addEventListener('click', calculateCalibration);
navHome.addEventListener('click', (e) => stopScanBeforeLeave(e, '/'));

// ページ離脱時にもスキャンを停止する
window.addEventListener('beforeunload', () => {
    if (isScanning) {
        stopScan();
    }
});

// 初期表示
loadDevices();
loadScanStatus();
setInterval(loadScanStatus, 5000);
