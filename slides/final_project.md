---
marp: true
paginate: true
theme: default
title: 冰箱未關／異常靠近警報系統 - 115-1 期末專題
---

# 冰箱未關／異常靠近警報系統
## 115-1 基礎程式設計（一）期末專題

* **學號**：D1546819
* **姓名**：蘇于傑
* **班級**：人工智慧一
* **日期**：2026-12-23
* **技術棧**：Python (`uv`) × ESP32 (MicroPython) × MQTT × Node-RED
* **GitHub**：https://github.com/D1546819/115-1_FinalProject_D1546819

---

## 2. 情境與痛點（Q1 Why）

### 誰遇到問題？在什麼場合？
* **對象與場合**：宿舍住宿生與外宿學生，使用小冰箱或公共冰箱的日常情境。
* **現況痛點**：
  1. 冰箱門常因塞滿食物或隨手未推緊而留下縫隙，肉眼不易即時察覺。
  2. 冷氣持續外洩導致食材變質、冰箱結霜、壓縮機過載與電費暴增。
  3. 傳統做法只能等下次開啟才發現，既無現場警示，也沒有歷史紀錄與遠端靜音能力。
* **系統目標**：結合「現場聲響提醒」、「1 秒防誤報去抖動」、「遠端網頁靜音」與「CSV 紀錄統計」，完整解決痛點。

---

## 3. 使用者故事與功能取捨（Q1 & Q2）

### 使用者故事（User Story）
> 身為〔宿舍住宿生／外宿學生〕，我希望〔當冰箱門未關妥或物體異常靠近小於 20 cm 持續滿 1 秒時，現場立即響起蜂鳴器並在網頁儀表板收到告警與紀錄，且可遠端靜音〕，因為〔冷氣外洩會讓食材腐壞並浪費電力，且短暫經過不應誤響〕。

### 功能取捨（MVP vs 未來工作）與里程碑

| 類別 | 規劃項目 | 設計理由／完成定義（DoD） |
| :--- | :--- | :--- |
| **本次必做（MVP）** | HC-SR04 超音波測距＋1 秒去抖動＋PWM 蜂鳴器 | 聚焦核心異常偵測與現場警報，避免短暫經過誤報 |
| **本次必做（MVP）** | MQTT 雙向通訊（`status` 上報 ＋ `mute_alarm` 靜音） | 達成遠端監控與雙向控制加分項 |
| **本次必做（MVP）** | Node-RED Dashboard ＋ Python 遞迴重連＋CSV 紀錄 | 完整呈現視覺化趨勢、歷史統計與斷線容錯 |
| **未來工作** | 補接預留 G15 的 DHT11、LINE 推播、3D 列印外殼 | 程式與欄位已預留，待後續擴充雙條件判定與外殼封裝 |

---

## 4. 系統架構圖與端到端資料流（Q2 & Q4）

![圖 4-1 系統與網路通訊架構圖](../docs/architecture.png)

<sub>註：本系統與網路通訊架構圖由 AI 輔助生成，並經本人核對與實機系統架構一致。</sub>

* **資料流向**：`HC-SR04 量測` → `ESP32 本地 1 秒判定與蜂鳴器` → `Wi-Fi / MQTT Broker` → `Node-RED 儀表板（顯示＋遠端靜音回傳）` ＆ `Python CLI（統計＋寫入 data/fridge_log.csv）`

---

## 5. 裝置設備爆炸圖（Q3 What）

![圖 3-1 裝置設備爆炸圖](../docs/exploded_view.png)

---

## 6. 硬體清單（BOM）與接線表（Q3 What）

### 硬體清單（Bill of Materials）
| 編號 | 元件名稱 | 型號／規格 | 數量 | 工作電壓 |
| :---: | :--- | :--- | :---: | :---: |
| 1 | 微控制器開發板 | ESP32-WROOM-32 DevKit | 1 | USB 5V / GPIO 3.3V |
| 2 | 超音波測距模組 | HC-SR04 | 1 | 3.3V / 5V |
| 3 | 無源蜂鳴器模組 | MH-FMD（Passive Buzzer） | 1 | 3.3V |
| 4 | 溫濕度模組（預留） | DHT11（3 腳模組） | 1（選配） | 3.3V |
| 5～7 | 麵包板、杜邦線、USB 供電 | 830 孔麵包板×1、杜邦線×9、Micro-USB 線×1 | 各 1 組 | DC 5V |

### 接線表（ESP32-WROOM-32）
| 元件 | 元件腳位 | ESP32 腳位 | 電壓 | 備註 |
| :--- | :--- | :--- | :---: | :--- |
| HC-SR04 | `VCC` / `TRIG` / `ECHO` / `GND` | `3V3(或5V)` / `G5` / `G18` / `GND` | 3.3V / 5V | 5V 供電時 ECHO 須經分壓電阻降壓 |
| MH-FMD | `VCC` / `I/O` / `GND` | `3V3` / `G25` / `GND` | 3.3V | PWM 2000 Hz（`duty=512`） |
| DHT11 | `+` / `DATA` / `-` | `3V3` / `G15` / `GND` | 3.3V | 預留腳位，未接安全回傳 `None` |

---

## 7. 網路與通訊規劃：Topic 表與 QoS 設計（Q4 Where）

* **網路路徑**：`ESP32 → (2.4 GHz Wi-Fi) → AP/熱點 → (TCP/1883) → broker.hivemq.com → Node-RED (1880) / Python`

| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `D1546819/aita/esp32/fridge/status` | ESP32 → Node-RED / Python | `{"temp":null,"hum":null,"dist":12.8,"close_sec":1.0,"alarm":true}` | **0** | **否** | 約每 2 秒或警報切換時上報 |
| `D1546819/aita/esp32/fridge/cmd` | Dashboard → ESP32 | `mute_alarm` | **1** | **否** | 遠端靜音控制指令 |

### QoS 與 Retain 選擇理由
* **狀態上報（QoS 0, Retain 否）**：屬高頻週期遙測，偶發漏包很快被下筆覆蓋，QoS 0 降低 ESP32 負擔；不開 Retain 避免重連時誤判過期的 `alarm: true`。
* **遠端控制（QoS 1, Retain 否）**：靜音按鈕希望至少送達一次，故採 QoS 1；不開 Retain 避免板子重開機吃到舊的 `mute_alarm` 而誤關閉警報。

---

## 8. 網路與通訊規劃：斷線與失效保護（Q4 Where）

| 異常情境 | 系統處理機制 | 預期結果 |
| :--- | :--- | :--- |
| **Wi-Fi 斷線** | `start_wifi()` 不阻塞主迴圈；本地測距與蜂鳴器照常執行 | 序列埠印 `[離線]`，本地警報功能不受影響 |
| **Broker 連不上／斷線** | ESP32 下個上報週期自動重連；Python 執行 `connect_with_backoff()` 遞迴重試 3 次 | 超過重試上限進入離線安全模式，程式不崩潰 |
| **超音波逾時 (`None`)** | `measure_cm()` 逾時回傳 `None`，不計入靠近時間 | 顯示「讀取失敗」，不誤報也不誤解除靜音 |
| **DHT11 未接或讀不到** | `read_env()` 透過 `try/except` 保留前值（初始 `None`） | 顯示「讀取失敗」，不中斷距離偵測 |
| **缺 `mqtt_config.py`** | `src/main.py` 捕捉 `ModuleNotFoundError` 回退公開 Broker 預設值 | 助教直接 `uv run src/main.py` 即可跑通 |

---

## 9. 程式架構：模組切分與核心邏輯（W02–W12）

| 模組路徑 | 主要函式（均含參數、回傳值、docstring） | 負責任務 |
| :--- | :--- | :--- |
| `esp32/main.py` | `measure_cm()`, `read_env()`, `set_buzzer()`, `on_cmd()`, `connect_mqtt()`, `run()` | 每 0.2 秒測距、1 秒去抖動警報、PWM 蜂鳴器、MQTT 收發 |
| `src/main.py` | `get_valid_dist_threshold()`, `connect_with_backoff()`, `on_connect()`, `on_message()`, `main()` | CLI 輸入驗證、遞迴重連、JSON 解析、格式化即時輸出 |
| `src/storage.py` | `format_value()`, `save_reading_to_csv()`, `calculate_history_stats()` | 精度格式化、`with open` 寫入 CSV、`list/dict` 計算均距與警報率 |
| `tests/test_storage.py` | `test_format_value()`, `test_calculate_history_stats()`, `test_save_reading_to_csv()` | `assert` 自動化單元測試（加分項） |

* 所有主程式皆採 `if __name__ == "__main__":` 入口設計，並以 `.gitignore` 隔離 `wifi_config.py`、`mqtt_config.py` 與 `data/`。

---

## 10. 程式架構：遞迴函式與適用理由（W10 必做）

```python
def connect_with_backoff(
    client: mqtt.Client, attempt: int = 1, max_attempts: int = 3
) -> bool:
    if attempt > max_attempts:           # 明確終止條件 1：達重試上限
        print("[失敗] 已達最大重試次數，進入離線安全模式（程式不崩潰）。")
        return False
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
        return True                      # 明確終止條件 2：連線成功
    except Exception as error:
        wait_seconds = 2 ** attempt      # 指數退避：2s → 4s → 8s
        time.sleep(wait_seconds)
        return connect_with_backoff(client, attempt + 1, max_attempts)
```

### 為何這裡適合使用遞迴？
1. **問題具備自然遞迴結構**：每次連線失敗後「等待 `2^attempt` 秒再執行相同的連線動作」，子問題與原問題完全同型。
2. **遞迴深度嚴格受控**：最多僅 3 層（`attempt = 1 → 2 → 3 → 4` 終止），完全沒有堆疊溢位風險，且比巢狀 `while` 更清楚呈現終止條件與退避狀態傳遞。

---

## 11. Demo 畫面截圖：Node-RED Flow 與 Dashboard（Q5 Proof）

### Node-RED 雙向通訊流程（`node-red/flow.json`）
![Node-RED Flow](../docs/nodered_flow.png)
* 兩組 MQTT 節點皆亮綠燈「已連接」，完整串接目前距離儀表、距離變化趨勢、警報狀態與遠端靜音按鈕。

### Node-RED Dashboard 警報實測畫面（`http://127.0.0.1:1880/ui`）
![Node-RED Dashboard](../docs/nodered_dashboard.png)
* 實測靠近至 `8.4 cm` 持續 `1.4 秒`：折線圖明顯陡降、狀態顯示「【警報響起！】已靠近 1.4 秒」，並可點擊下方按鈕發送 `mute_alarm` 遠端靜音。

---

## 12. Demo 實測紀錄與三端同步運作（Q5 Proof）

### 三端同步運作流程（對應 `video/demo.mp4` 實機展示）
1. **ESP32 實體板（Thonny 序列埠）**：每 0.2 秒測距、靠近滿 1 秒啟動蜂鳴器並即時上報，收到遠端靜音立刻關音。
2. **ESP32 實測紀錄（Thonny 互動環境）**：
   ![ESP32 實測紀錄](../docs/demo_log.png)
   * 距離由 `40.3 cm` 降至 `20.8 cm` 維持正常；進入 `20 cm` 內（`7.8 cm`）並持續滿 `1.0 秒` 瞬間切換為「警報中」，`1.4 秒` 仍維持警報。
   * 電腦端同步累積寫入 **1,290 筆**紀錄於 `data/fridge_log.csv`（2026-12-21），完整實機運作與遠端靜音閉環詳見 `video/demo.mp4`。

---

## 13. 測試案例表與驗證結果（Q5 Proof）

| 編號 | 輸入／測試情境 | 預期輸出 | 實際輸出（實測紀錄） | 結果 |
| :---: | :--- | :--- | :--- | :---: |
| **T1** | 物體距離 `40.3 cm` → `20.8 cm`（`> 20 cm`） | 蜂鳴器靜音、狀態 `正常`、`alarm=False` | 相同（Thonny 實測截圖與 CSV 紀錄） | ✅ |
| **T2** | 靠近 `15.0 cm` 僅 `0.4 秒`（未滿 1 秒） | 去抖動生效，不觸發警報、`alarm=False` | 相同（`23:45:41` CSV 紀錄） | ✅ |
| **T3** | 持續靠近 `7.8 cm` 滿 `1.0 秒`（`13.7 cm` 達 `1.4 秒`） | 蜂鳴器 2000 Hz 響起、狀態切換「警報中」 | 相同（Thonny 實測截圖與 CSV `alarm=True`） | ✅ |
| **T4** | 警報中按下 Dashboard「遠端靜音」 | 蜂鳴器立刻關閉，Thonny 印 `>> 收到遠端靜音指令` | 相同（移開至 `35.9 cm` 後自動復歸） | ✅ |
| **T5** | 超音波逾時／DHT11 未接（回傳 `None`） | 顯示「讀取失敗」，記錄 `alarm=False` 不當機 | 相同（`23:45:43` 空值安全寫入 CSV） | ✅ |
| **T6** | CLI 輸入 `abc` 或 Broker 斷線測試 | 擋下非法輸入；遞迴退避 2/4/8 秒後安全離線 | 相同＋`uv run tests/test_storage.py` 3/3 通過 | ✅ |

---

## 14. 遇到的問題與解決過程（實戰踩坑紀錄）

### 坑 1：課程 Broker `mqtt.clearsky.idv.tw` 連得上卻收不到訊息
* **現象**：ESP32 與 Python 在 Port 1883（MQTT 3.1.1）皆回報連線成功，卻完全收不到任何轉發訊息。
* **排查**：改用 **MQTT v5** 實測，伺服器明確回傳 `PUBACK: Not authorized`；進一步比對 MQTT Explorer 與多組 `client_id` 測試後，證實該 Broker 採用嚴格單一 Client ID ACL（`pattern readwrite %c/#`，僅限 `client_id="D1546819"` 發布，連 `D1546819-esp32` 都會被拒）。
* **解法**：因雙向系統需讓 ESP32 與 Node-RED 同時發布（無法共用同一個 Client ID），決定改用 `broker.hivemq.com:1883` 搭配學號前綴防撞名，立刻打通三端雙向通訊。

### 坑 2：硬體接線、無源蜂鳴器驅動與 Node-RED 紅三角
* **硬體與驅動**：實測盤點零件後改採 HC-SR04＋無源蜂鳴器，並針對無源蜂鳴器改寫 `PWM(Pin(25), freq=2000)` 才成功發聲（同時避開易干擾開機的 GPIO12）。
* **Node-RED 與編碼**：補齊 `ui_chart` 缺少的 `removeOlder` 等欄位消掉紅三角；修正 Windows 隱藏副檔名造成的 `flow.json.json`；以無 BOM UTF-8 寫檔避免 MicroPython 語法錯誤。

---

## 15. 結論、必做檢核與未來工作

### 系統成果總結
* 完成一套可實際運作的 **ESP32 + MQTT + Node-RED + Python (`uv`)** 冰箱未關／異常靠近警報系統。
* 涵蓋全部 W01～W12 技術必做項（≥ 10 次 Git commit、`uv` 環境、CLI 驗證、遞迴重試、多模組切分、`with open` CSV、`try/except` 容錯、雙向 MQTT、Dashboard），並額外達成 **雙向控制** 與 **`assert` 自動化測試** 兩項加分功能。

### 未來工作（Future Work）
1. **補接 DHT11（已預留 G15）**：加入「門未關＋溫度異常上升」雙條件複合告警。
2. **行動推播與安全強化**：整合 LINE / Telegram 推播通知，並導入 TLS 加密私有 Broker。
3. **機構與供電優化**：製作 3D 列印或壓克力防潮固定外殼，改以低功耗睡眠模式延長行動電源續航。

---

## 16. 參考資料與 AI 使用聲明

### 參考資料
* MicroPython 官方文件（`machine`, `umqtt.simple`）：https://docs.micropython.org/
* Eclipse Paho MQTT Python Client：https://eclipse.dev/paho/
* Node-RED Dashboard 3.6 文件：https://flows.nodered.org/node/node-red-dashboard
* `uv` 虛擬環境管理文件：https://docs.astral.sh/uv/

### AI 工具使用聲明（依課程規範具體揭露）
* **使用工具**：Google Gemini、Google Antigravity（AI 開發輔助代理）。
* **使用範圍**：(1) 解讀 Final_project.pdf 規格並協助規劃系統模組與遞迴重試函式草稿；(2) 協助 ESP32 MicroPython 程式、電腦端 src/main.py／src/storage.py、自動化測試與 Node-RED flow.json；(3) 協助以 MQTT v5 診斷 mqtt.clearsky.idv.tw 權限問題並繪製架構圖與投影片草稿。
* **個人修改與驗證**：(1) 依手邊實際設備將原訂 DHT11 宿舍防潮改為 HC-SR04 超音波＋無源蜂鳴器，完成麵包板接線與 1 秒去抖動實測調校；(2) 於 Thonny、PowerShell、Node-RED 與 MQTT Explorer 完成端到端實機測試（取得 1,290 筆 data/fridge_log.csv 紀錄、驗證遠端靜音與斷線容錯）。
