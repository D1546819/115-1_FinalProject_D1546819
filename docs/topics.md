# MQTT Topic 規劃表與失效處理說明

* **Broker**：`broker.hivemq.com`（TCP/1883，免帳密公開測試 Broker）
* **Broker 選用與排查紀錄**：
  * 初期測試課程 Broker `mqtt.clearsky.idv.tw` 時，MQTT 3.1.1 下雖可完成 CONNACK / SUBACK / PUBACK，但所有訊息均未轉發。
  * 後續改用 **MQTT v5** 協定進行診斷，取得伺服器明確回傳 `PUBACK: Not authorized`，並進一步以多組 `client_id` 交叉驗證確認該 Broker 採嚴格單一 Client ID ACL（`pattern readwrite %c/#`）：僅允許 `client_id="D1546819"` 發布至 `D1546819/#`，任何副名稱（如 `D1546819-esp32`、`D1546819_nodered`）皆被拒絕。
  * 由於 MQTT 協定不允許兩台裝置同時使用相同 Client ID（會互相踢下線），若要同時支援「ESP32 上報狀態」與「Node-RED 下發遠端靜音指令」雙向通訊，遂改採 `broker.hivemq.com:1883` 並保留學號前綴 `D1546819` 防止撞名。
* **網路架構**：`ESP32 → (2.4 GHz Wi-Fi) → 手機熱點/AP → (TCP/1883) → MQTT Broker (broker.hivemq.com) → Node-RED (1880) / Python CLI 監控端`

## Topic 規劃表

| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `D1546819/aita/esp32/fridge/status` | ESP32 → Broker → Node-RED / Python | `{"temp":null,"hum":null,"dist":12.8,"close_sec":1.0,"alarm":true}` | 0 | 否 | 約每 2 秒或警報狀態切換瞬間上報 |
| `D1546819/aita/esp32/fridge/cmd` | Dashboard → Broker → ESP32 | `mute_alarm` | 1 | 否 | 遠端靜音控制（立即關閉蜂鳴器 PWM） |

## QoS 與 Retain 選擇理由

* **狀態上報（QoS 0，Retain 否）**：
  * 屬於高頻週期性遙測資料（每約 2 秒一筆），偶發漏包很快會由下一筆更新覆蓋，採 QoS 0 可降低 ESP32 運算與記憶體延遲。
  * 不開啟 Retain，避免 Dashboard 或 Python 監控端重連時誤將過期的 `alarm: true` 當作當下警報。
* **遠端控制指令（QoS 1，Retain 否）**：
  * 使用者點擊遠端靜音按鈕時，希望指令「至少送達一次（At Least Once）」，因此採用 QoS 1。
  * 不開啟 Retain，避免 ESP32 斷電重開機時重新吃到舊的 `mute_alarm` 指令而誤關閉正常警戒功能。
* **安全考量**：公開 Broker 僅傳送非敏感的距離／警報狀態數值，不傳送任何密碼或個人隱私；敏感連線設定檔（`esp32/wifi_config.py`、`src/mqtt_config.py`）均由 `.gitignore` 隔離。

## 斷線與失效處理

* **Wi-Fi 斷線**：ESP32 的 `start_wifi()` 不會阻塞主感測迴圈，離線時本地超音波測距與 1 秒蜂鳴器警報照常運作，序列埠印出 `[離線]`。
* **Broker 斷線／無法連線**：
  * **ESP32 端**：發布或檢查訊息發生例外時將 `client` 重設為 `None`，待下一個上報週期自動呼叫 `connect_mqtt()` 重連。
  * **電腦端 Python**：透過遞迴函式 `connect_with_backoff()` 執行指數退避重試（最多 3 次，依序等待 `2 / 4 / 8` 秒），超過上限後進入離線安全模式不崩潰。
* **感測器讀取失敗（`None`）**：
  * 超音波回波逾時回傳 `None`，顯示「讀取失敗」，不會觸發誤報也不會誤解除既有靜音鎖定。
  * 未接 DHT11 或讀取例外時保留前值（初始為 `None`），電腦端與 Dashboard 安全顯示「讀取失敗」，主迴圈不中斷。
