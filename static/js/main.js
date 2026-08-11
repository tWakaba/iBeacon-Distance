// BLE RSSI距離推定システム メイン画面スクリプト

// DOM要素の取得
const btnStart = document.getElementById('btn-start');
const btnStop = document.getElementById('btn-stop');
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
            option.textContent = device.name;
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

// イベントリスナーの登録
btnStart.addEventListener('click', startScan);
btnStop.addEventListener('click', stopScan);

// 初期表示
loadDevices();