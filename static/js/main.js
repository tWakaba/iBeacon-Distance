// BLE RSSI距離推定システム メイン画面スクリプト

// DOM要素の取得
const btnStart = document.getElementById('btn-start');
const btnStop = document.getElementById('btn-stop');
const navCalibration = document.getElementById('nav-calibration');
const navSettings = document.getElementById('nav-settings');
const deviceSelect = document.getElementById('device-select');
const distanceValue = document.getElementById('distance-value');
const rssiValue = document.getElementById('rssi-value');
const updateTime = document.getElementById('update-time');

// スキャン状態
let isScanning = false;
let pollInterval = null;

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
            // デバイス名とUUIDを表示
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

// 距離データのポーリング
async function pollDistance() {
    try {
        const address = deviceSelect.value;
        if (!address) {
            return;
        }

        // デバイス一覧からRSSI値を取得する簡易実装
        const response = await fetch('/api/devices');
        const devices = await response.json();

        const device = devices.find(d => d.address === address);
        if (device && typeof device.rssi === 'number') {
            // タイムスタンプを確認（60秒以上古いデータは使用しない）
            // イベントドリブン方式ではビーコン検出間隔が距離により変動するため、
            // ビーコンの検出間隔が長い場合でも表示が途切れないよう60秒に設定
            const timestamp = device.timestamp;
            const age = timestamp ? (Date.now() / 1000 - timestamp) : null;
            
            if (age !== null && age > 60) {
                console.warn(`[ホーム画面] データが古すぎます: ${age.toFixed(1)}秒`);
                return;
            }
            
            rssiValue.textContent = device.rssi.toFixed(1);
            // 距離推定はサーバー側で実施するため、ここではRSSI表示のみ
            // 実際の距離推定はWebSocketで受け取る設計だが、簡易的にサーバーから取得する
            const distResponse = await fetch(`/api/distance?address=${encodeURIComponent(address)}`);
            if (distResponse.ok) {
                const data = await distResponse.json();
                if (data.distance) {
                    distanceValue.textContent = data.distance.toFixed(1);
                }
            }
            updateTime.textContent = new Date().toLocaleTimeString('ja-JP');
        }
    } catch (error) {
        console.error('距離データの取得に失敗しました:', error);
    }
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

        isScanning = true;
        btnStart.disabled = true;
        btnStop.disabled = false;

        // デバイス一覧を定期更新
        loadDevices();
        setInterval(loadDevices, 10000);

        // 距離データを定期取得
        pollInterval = setInterval(pollDistance, 1000);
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

        isScanning = false;
        btnStart.disabled = false;
        btnStop.disabled = true;

        if (pollInterval) {
            clearInterval(pollInterval);
            pollInterval = null;
        }
    } catch (error) {
        console.error('スキャン停止に失敗しました:', error);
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
navCalibration.addEventListener('click', (e) => stopScanBeforeLeave(e, '/calibration.html'));
navSettings.addEventListener('click', (e) => stopScanBeforeLeave(e, '/settings.html'));

// ページ離脱時にもスキャンを停止する
window.addEventListener('beforeunload', () => {
    if (isScanning) {
        stopScan();
    }
});

// 初期表示
loadDevices();
