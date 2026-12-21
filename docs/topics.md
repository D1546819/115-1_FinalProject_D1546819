# MQTT Topic 規劃表與失效處理說明

* Broker：`broker.hivemq.com`（TCP/1883，免帳密公開測試 Broker；註：原測試 `mqtt.clearsky.idv.tw` 可完成 CONNACK/SUBACK/PUBACK 但無轉發訊息，經對照測試確認改採 `broker.hivemq.com`）
* 網路架構：`ESP32 → (Wi-Fi) → 熱點/AP → (TCP/1883) → MQTT Broker → Node-RED (1880) / Python 監控端`

| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `D1546819/aita/esp32/fridge/status` | ESP32 → Broker → Node-RED / Python | `{"temp":null,"hum":null,"dist":14.3,"close_sec":1.2,"alarm":true}` | 0 | 否 | 約每 2 秒或警報狀態切換時上報 |
| `D1546819/aita/esp32/fridge/cmd` | Dashboard → Broker → ESP32 | `mute_alarm` | 1 | 否 | 遠端靜音控制（關閉蜂鳴器） |

## 安全與 Topic 設計說明
* Topic 前綴保留學號 `D1546819`，降低在公開 Broker 上與他人撞名的風險；公開 Broker 僅傳輸非敏感感測狀態，不傳送密碼或個人資訊。
* 狀態上報採 QoS 0、不開 Retain，避免重連時把舊的 `alarm: true` 誤判為當下警報；遠端靜音採 QoS 1、不開 Retain，避免 ESP32 重開機時誤吃到舊指令。

## 斷線與失效處理
* **Wi-Fi 斷線**：ESP32 本機超音波偵測與蜂鳴器警報照常運作，終端機顯示 `[離線]`。
* **Broker 斷線**：ESP32 會在下次上報週期自動重連；電腦端 Python 以 `connect_with_backoff()` 遞迴指數退避重試（最多 3 次、等待 2/4/8 秒），超過上限後進入離線安全模式不崩潰。
* **感測器讀取失敗（`None`）**：超音波逾時顯示「讀取失敗」，不會觸發誤報也不會解除既有靜音；未接 DHT11 或讀取失敗時顯示「讀取失敗」，主迴圈持續運作。
