# 冰箱未關／異常靠近警報系統（115-1 期末專題）

* 學號／姓名：D1546819 蘇于傑
* 核心功能：以 ESP32 搭配 HC-SR04 超音波偵測靠近／未關狀態，持續距離小於 `20 cm` 滿 `1 秒` 即觸發蜂鳴器警報並透過 MQTT 同步上報；電腦端 Python 紀錄 CSV 與統計平均距離／警報率；Node-RED Dashboard 顯示即時趨勢並支援遠端靜音（`mute_alarm`）。

## 資料夾結構
```text
esp32/
  main.py                  # MicroPython 主程式（超音波、蜂鳴器、預留 DHT11、MQTT）
  wifi_config.example.py   # Wi-Fi 與 MQTT 設定範本（本機另建 wifi_config.py，已列入 .gitignore）
src/
  main.py                  # 電腦端 MQTT 監控、CLI 門檻設定與遞迴指數退避重連
  storage.py               # CSV 寫入與歷史平均／警報率統計模組
  mqtt_config.example.py   # 電腦端 MQTT 設定範本（本機另建 mqtt_config.py，已列入 .gitignore）
node-red/
  flow.json                # Node-RED 儀表板匯出流程
docs/
  topics.md                # MQTT Topic 規劃表與失效處理說明
```

## 硬體接線表（ESP32-WROOM-32）
| 元件 | 模組腳位 | ESP32 腳位 | 電壓 | 備註 |
| :--- | :--- | :--- | :---: | :--- |
| HC-SR04 超音波模組 | `VCC` / `TRIG` / `ECHO` / `GND` | `3V3`（或 `5V`） / `G5` / `G18` / `GND` | 3.3V / 5V | 若為 5V 版且以 5V 供電，`ECHO` 須經分壓電阻降壓再接 `G18` |
| MH-FMD 無源蜂鳴器 | `VCC` / `I/O` / `GND` | `3V3` / `G25` / `GND` | 3.3V | 透過 PWM（2000 Hz）驅動 |
| DHT11 溫濕度模組 | `+` / `DATA` / `-` | `3V3` / `G15` / `GND`（預留） | 3.3V | 目前實機未接，欄位顯示 `讀取失敗`／空值，不影響警報邏輯 |

## 啟動方式
1. **ESP32 端**：將 `esp32/wifi_config.example.py` 複製為 `esp32/wifi_config.py` 並填入 Wi-Fi 資訊，連同 `esp32/main.py` 透過 Thonny 存至 ESP32 後執行。
2. **電腦端 Python 監控（使用 `uv` 虛擬環境）**：
   先建立設定檔（若略過此步，程式也會自動回退至公開測試 Broker 預設值），再於專案根目錄同步環境並啟動：
   ```powershell
   Copy-Item src/mqtt_config.example.py src/mqtt_config.py
   uv sync
   uv run src/main.py
   ```
   紀錄會自動附加至 `data/fridge_log.csv`（已排除於 `.gitignore`）。
3. **Node-RED Dashboard**：執行 `node-red`，開啟 http://127.0.0.1:1880 匯入 `node-red/flow.json` 並按 **Deploy**，再到 http://127.0.0.1:1880/ui 檢視儀表板與操作遠端靜音按鈕。

## 安全與 MQTT 說明
* 敏感設定（`esp32/wifi_config.py`、`src/mqtt_config.py`、`data/`）皆已列入 `.gitignore`，不隨專案上傳。
* 完整 Topic、QoS/Retain 理由與斷線失效處理請見 [docs/topics.md](docs/topics.md)。