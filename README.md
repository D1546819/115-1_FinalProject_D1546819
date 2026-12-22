# 冰箱未關／異常靠近警報系統（115-1 基礎程式設計期末專題）

> **一句話說明**：結合 ESP32 超音波感測與無源蜂鳴器、MQTT 雙向通訊、Node-RED 視覺化儀表板與 Python 遞迴容錯紀錄，在冰箱門未關妥或異常靠近滿 1 秒時即時發出本地聲響警報，並支援網頁遠端靜音與 CSV 歷史統計。

* **作者**：`D1546819` 蘇于傑
* **GitHub Repository**：https://github.com/D1546819/115-1_FinalProject_D1546819

---

## 1. 解決的情境與使用者故事（Why）

* **現況痛點**：宿舍或住家冰箱門常因塞滿物品或隨手沒推緊而留下縫隙，導致冷氣持續外洩、壓縮機過載耗電甚至食材變質；傳統做法只能等下次開冰箱才發現，無法即時提醒，也無法留存異常紀錄或從遠端靜音。
* **使用者故事**：
  > 身為〔宿舍住宿生／外宿學生〕，我希望〔當冰箱門未關妥或物體異常靠近小於 20 cm 持續滿 1 秒時，現場立即響起蜂鳴器並在電腦／網頁看板同步顯示與記錄，且可遠端靜音〕，因為〔冷氣外洩會讓食材腐壞與電費暴增，且短暫經過不應造成誤報〕。

---

## 2. 硬體清單（BOM）與接線表（What）

### 硬體清單（Bill of Materials）

| 編號 | 元件名稱 | 型號／規格 | 數量 | 工作電壓 | 用途說明 |
| :---: | :--- | :--- | :---: | :---: | :--- |
| 1 | 微控制器開發板 | ESP32-WROOM-32 DevKit | 1 | USB 5V / GPIO 3.3V | 執行 MicroPython 主控與 Wi-Fi / MQTT 通訊 |
| 2 | 超音波測距模組 | HC-SR04 | 1 | 3.3V / 5V | 每 0.2 秒量測門縫／靠近距離 |
| 3 | 無源蜂鳴器模組 | MH-FMD（Passive Buzzer） | 1 | 3.3V | 以 PWM 2000 Hz 發出本地警報音 |
| 4 | 溫濕度感測模組 | DHT11（3 腳模組） | 1（預留） | 3.3V | 預留擴充腳位（本次 MVP 實機未接，程式已容錯） |
| 5 | 麵包板 | 830 孔標準麵包板 | 1 | - | 元件固定與 3V3 / GND 共用電源軌 |
| 6 | 杜邦連接線 | 公對母／公對公 | 9 條 | - | 連接電源軌（3V3/GND）、VCC 與感測／致動訊號腳位 |
| 7 | 供電與固定件 | Micro-USB 線（5V）＋泡棉固定 | 1 組 | DC 5V | 電腦 USB 或行動電源供電，固定於門側測試台 |

### 接線表（ESP32-WROOM-32）

| 元件 | 模組腳位 | ESP32 腳位 | 工作電壓 | 備註 |
| :--- | :--- | :--- | :---: | :--- |
| HC-SR04 超音波模組 | `VCC` / `TRIG` / `ECHO` / `GND` | `3V3`（或 `5V`） / `G5` / `G18` / `GND` | 3.3V / 5V | 若為 5V 版且以 5V 供電，`ECHO` 須經分壓電阻降壓至 3.3V 再接 `G18` |
| MH-FMD 無源蜂鳴器 | `VCC` / `I/O` / `GND` | `3V3` / `G25` / `GND` | 3.3V | 透過 PWM（`freq=2000`, `duty=512`）驅動發聲 |
| DHT11 溫濕度模組 | `+` / `DATA` / `-` | `3V3` / `G15` / `GND`（預留） | 3.3V | 目前實機未接，欄位顯示 `讀取失敗`／空值，不影響警報邏輯 |

---

## 3. 系統架構圖與裝置爆炸圖

### 圖 3-1 裝置設備爆炸圖（Exploded View）
![圖 3-1 裝置設備爆炸圖](docs/exploded_view.png)

### 圖 4-1 系統與網路通訊架構圖
![圖 4-1 系統與網路通訊架構圖](docs/architecture.png)

### ESP32 實機測試與 Node-RED 儀表板截圖
![Node-RED Flow 雙向流程](docs/nodered_flow.png)
![Node-RED Dashboard 即時警報看板](docs/nodered_dashboard.png)
![ESP32 實機測試紀錄](docs/demo_log.png)

---

## 4. MQTT Topic 規劃表（Where）

* **MQTT Broker**：`broker.hivemq.com`（TCP Port `1883`；Topic 前綴保留學號 `D1546819` 避免撞名）

| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `D1546819/aita/esp32/fridge/status` | ESP32 → Broker → Node-RED / Python | `{"temp":null,"hum":null,"dist":12.8,"close_sec":1.0,"alarm":true}` | 0 | 否 | 每約 2 秒或警報狀態切換時上報 |
| `D1546819/aita/esp32/fridge/cmd` | Dashboard → Broker → ESP32 | `mute_alarm` | 1 | 否 | 遠端靜音控制（立即關閉蜂鳴器） |

> 完整 QoS / Retain 選擇理由、斷線失效處理與 `mqtt.clearsky.idv.tw` MQTT v5 排查紀錄請見 [docs/topics.md](docs/topics.md)。

---

## 5. 專案資料夾結構

```text
115-1_FinalProject_D1546819_蘇于傑/
├── README.md                    # 專題說明（本文件）
├── pyproject.toml               # uv 專案與相依套件設定
├── uv.lock                      # uv 鎖定檔
├── .gitignore                   # 排除敏感帳密檔、虛擬環境與暫存紀錄
├── esp32/
│   ├── main.py                  # MicroPython 主程式（超音波、蜂鳴器、預留 DHT11、MQTT）
│   └── wifi_config.example.py   # Wi-Fi 與 MQTT 設定範本（真實檔 wifi_config.py 已排除）
├── src/
│   ├── main.py                  # 電腦端 MQTT 監控、CLI 門檻驗證與遞迴指數退避重連
│   ├── storage.py               # CSV 寫入（with open）與平均距離／警報率統計模組
│   └── mqtt_config.example.py   # 電腦端 MQTT 設定範本（真實檔 mqtt_config.py 已排除）
├── tests/
│   └── test_storage.py          # assert 自動化單元測試（加分項）
├── node-red/
│   └── flow.json                # Node-RED 儀表板與遠端靜音流程
├── docs/
│   ├── exploded_view.png        # 圖 3-1 裝置設備爆炸圖（實機手繪接線標註）
│   ├── architecture.png         # 圖 4-1 系統與網路架構圖
│   ├── nodered_flow.png         # Node-RED 雙向通訊流程截圖
│   ├── nodered_dashboard.png    # Node-RED Dashboard 警報實測截圖
│   ├── demo_log.png             # ESP32 Thonny 實機測試紀錄截圖
│   └── topics.md                # MQTT Topic 規劃表與失效處理說明
├── slides/
│   ├── final_project.pdf        # 期末專題投影片（PDF 必繳，16 頁）
│   ├── final_project.pptx       # 期末專題投影片原始檔（PowerPoint）
│   └── final_project.md         # 期末專題投影片原始檔（Markdown）
└── video/
    └── demo.mp4                 # 5～10 分鐘實機口述介紹影片（隨壓縮檔繳交）
```

---

## 6. 安裝與執行步驟（How to Run）

### (1) ESP32 板端（MicroPython）
1. 在 Thonny 安裝套件 `micropython-umqtt.simple`。
2. 複製 `esp32/wifi_config.example.py` 為 `esp32/wifi_config.py`，填入 2.4 GHz Wi-Fi 名稱與密碼。
3. 將 `esp32/wifi_config.py` 與 `esp32/main.py` 存至 **MicroPython 裝置** 並按 `F5` 執行。

### (2) 電腦端 Python 監控（使用 `uv`）
在專案根目錄執行以下指令（若未先複製 `src/mqtt_config.py`，程式也會安全回退至公開 Broker 預設值，不崩潰）：

```powershell
Copy-Item src/mqtt_config.example.py src/mqtt_config.py
uv sync
uv run src/main.py
```

* 啟動後依 CLI 提示輸入警戒距離門檻（`5~100 cm`，直接按 Enter 預設 `20.0 cm`）。
* 紀錄會自動附加寫入 `data/fridge_log.csv`（已由 `.gitignore` 排除不上傳）。
* 執行自動化單元測試（驗證數值格式化、歷史統計與 CSV 寫入容錯）：

```powershell
uv run tests/test_storage.py
```

### (3) Node-RED Dashboard
1. 啟動 Node-RED：`node-red`（需先安裝 `node-red-dashboard`）。
2. 開啟 http://127.0.0.1:1880 → 右上角選單 **Import** 匯入 `node-red/flow.json` → 按 **Deploy**。
3. 開啟 http://127.0.0.1:1880/ui 檢視即時距離儀表、變化趨勢折線圖，並可點擊 **遠端靜音 (`mute_alarm`)** 進行雙向控制。

---

## 7. 已知問題與未來工作

### 已知問題與排查紀錄
* **課程 Broker Client ID ACL 限制**：初期使用 `mqtt.clearsky.idv.tw` 時，在 MQTT 3.1.1 下雖可連上卻無轉發訊息；改以 **MQTT v5** 診斷後確認伺服器回傳 `PUBACK: Not authorized`，並實測出該 Broker 採用嚴格單一 Client ID ACL（`pattern readwrite %c/#`，僅允許 `client_id="D1546819"` 發布，無法讓 ESP32 與 Node-RED 同時雙向發布）。因此改採 `broker.hivemq.com:1883` 搭配學號前綴，完整支援雙向控制。
* **超音波偶發逾時**：當目標表面歪斜或無平整反射面時，`time_pulse_us` 會逾時回傳 `None`；程式已透過 `if dist is not None` 防呆，顯示「讀取失敗」且不觸發誤報，也不會誤解鎖既有靜音狀態。
* **DHT11 實機未接**：目前 MVP 聚焦距離偵測與遠端靜音，`G15` 已預留，欄位顯示「讀取失敗」不影響主流程。

### 未來工作（Future Work）
1. 補接 `G15` 的 DHT11 溫濕度模組，升級為「門未關＋冰箱周邊溫度升高」雙條件告警。
2. 整合 LINE Notify / Telegram Bot 推播通知至手機，並評估導入支援 TLS（Port 8883）與獨立裝置憑證的私有 MQTT Broker。
3. 設計 3D 列印或壓克力防潮固定外殼，取代現有麵包板測試平台。

---

## 8. 參考資料與 AI 使用聲明

### 參考資料
* MicroPython 官方文件（`machine.Pin`, `machine.PWM`, `time_pulse_us`, `umqtt.simple`）：https://docs.micropython.org/
* Eclipse Paho MQTT Python Client（Callback API v2）：https://eclipse.dev/paho/
* Node-RED Dashboard 官方文件：https://flows.nodered.org/node/node-red-dashboard
* `uv` Python 套件與專案管理工具文件：https://docs.astral.sh/uv/

### AI 使用聲明
* **使用工具**：Google Gemini、Google Antigravity（AI 開發輔助工具）。
* **使用範圍**：協助解讀作業規範、產生程式架構草稿（ESP32 MicroPython 模組、Python 遞迴重試函式與 CSV 儲存模組）、排查 `mqtt.clearsky.idv.tw` MQTT v5 `Not authorized` 權限問題、產出 Node-RED 流程 JSON 與系統圖／投影片初稿。
* **本人修改與驗證**：
  1. 依手邊實際零件從原訂 DHT11 宿舍防潮改為 HC-SR04 超音波＋MH-FMD 無源蜂鳴器（PWM 2000 Hz），親自完成麵包板實體接線與 1 秒去抖動參數調整。
  2. 親自於 Thonny、PowerShell、Node-RED 與 MQTT Explorer 執行實機與斷線／無硬體容錯測試，取得 `data/fridge_log.csv` 共 1,290 筆實測紀錄（含 `False → True → False` 狀態切換與逾時防呆驗證）。
  3. 逐行檢視並理解 `esp32/main.py`、`src/main.py`、`src/storage.py` 與 `tests/test_storage.py` 之運作邏輯，確保無敏感密碼外洩至 GitHub。
