// BLE RSSI距離推定システム キャリブレーション画面スクリプト

// DOM要素の取得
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

// デバイスのRSSI値を取得
async function getRssi(address) {
    try {
        const response = await fetch('/api/devices');
        const devices = await response.json();
        const device = devices.find(d => d.address === address);
        return device ? device.rssi : null;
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
        // 複数回測定して平均を算出（簡易実装: 3回測定）
        let sum = 0;
        let count = 0;
        for (let i = 0; i < 3; i++) {
            const rssi = await getRssi(address);
            if (rssi !== null) {
                sum += rssi;
                count++;
            }
            // 測定間隔
            await new Promise(resolve => setTimeout(resolve, 300));
        }

        if (count === 0) {
            alert('RSSI値が取得できませんでした');
            return;
        }

        const avg = sum / count;
        measurements[point] = avg;
        resultElement.textContent = avg.toFixed(1);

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

// イベントリスナーの登録
btnMeasure1m.addEventListener('click', () => measure('1m', btnMeasure1m, result1m));
btnMeasure5m.addEventListener('click', () => measure('5m', btnMeasure5m, result5m));
btnMeasure10m.addEventListener('click', () => measure('10m', btnMeasure10m, result10m));
btnCalculate.addEventListener('click', calculateCalibration);

// 初期表示
loadDevices();
setInterval(loadDevices, 10000);