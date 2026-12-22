import json
import time
import uuid
from datetime import datetime
from typing import Dict, List
import paho.mqtt.client as mqtt

try:
    from mqtt_config import MQTT_BROKER, MQTT_PASS, MQTT_PORT, MQTT_USER, STUDENT_ID
except ModuleNotFoundError:
    print("[提示] 未找到 src/mqtt_config.py，自動改用公開測試 Broker 預設設定。")
    STUDENT_ID = "D1546819"
    MQTT_BROKER = "broker.hivemq.com"
    MQTT_PORT = 1883
    MQTT_USER = ""
    MQTT_PASS = ""
from storage import calculate_history_stats, format_value, save_reading_to_csv

TOPIC_STATUS = f"{STUDENT_ID}/aita/esp32/fridge/status"
history_records: List[Dict[str, object]] = []
alert_dist_limit: float = 20.0


def get_valid_dist_threshold() -> float:
    """透過 CLI 讓使用者設定警戒距離門檻，並驗證格式與合理範圍。"""
    while True:
        user_input = input("請輸入靠近警戒距離門檻 (5~100 cm，直接按 Enter 預設 20): ").strip()
        if user_input == "":
            return 20.0
        try:
            value = float(user_input)
            if 5.0 <= value <= 100.0:
                return value
            print("數值超出範圍，請輸入 5 到 100 之間的數字。")
        except ValueError:
            print("輸入格式錯誤，請輸入數字。")


def connect_with_backoff(
    client: mqtt.Client, attempt: int = 1, max_attempts: int = 3
) -> bool:
    """
    遞迴函式（重試退避 Retry Backoff）：
    連線至 MQTT Broker，失敗時等待 2^attempt 秒後遞迴重試。
    終止條件：連線成功，或嘗試次數大於 max_attempts。
    """
    if attempt > max_attempts:
        print("[失敗] 已達最大重試次數，進入離線安全模式（程式不崩潰）。")
        return False
    try:
        print(f"嘗試連線 MQTT Broker（第 {attempt}/{max_attempts} 次）...")
        client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
        return True
    except Exception as error:
        wait_seconds = 2 ** attempt
        print(f"連線失敗 ({error})，{wait_seconds} 秒後重試...")
        time.sleep(wait_seconds)
        return connect_with_backoff(client, attempt + 1, max_attempts)


def on_connect(client, userdata, flags, reason_code, properties) -> None:
    """MQTT 連線成功後訂閱 ESP32 狀態主題。"""
    if reason_code == 0:
        print(f"已連線至 {MQTT_BROKER}:{MQTT_PORT}，訂閱：{TOPIC_STATUS}")
        client.subscribe(TOPIC_STATUS, qos=0)
    else:
        print(f"[錯誤] MQTT 連線被拒，代碼：{reason_code}")


def on_subscribe(client, userdata, mid, reason_code_list, properties) -> None:
    """確認 Broker 是否同意訂閱該主題。"""
    print(f"[訂閱回報] {reason_code_list}")


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties) -> None:
    """印出斷線原因，方便排查連線問題。"""
    print(f"[斷線] 原因代碼：{reason_code}")


def on_message(client, userdata, msg) -> None:
    """解析收到的 JSON 封包、記錄歷史、寫入 CSV 並輸出格式化結果。"""
    try:
        data = json.loads(msg.payload.decode("utf-8"))
        temp = data.get("temp")
        hum = data.get("hum")
        dist = data.get("dist")
        close_sec = float(data.get("close_sec", 0.0))
        esp_alarm = bool(data.get("alarm", False))

        pc_close = (
            isinstance(dist, (int, float))
            and not isinstance(dist, bool)
            and dist < alert_dist_limit
        )
        is_alarm = esp_alarm or (pc_close and close_sec >= 1.0)
        status_label = "【警報】" if is_alarm else "正常"

        record: Dict[str, object] = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "temp": temp,
            "hum": hum,
            "dist": dist,
            "close_sec": close_sec,
            "alarm": is_alarm,
        }
        history_records.append(record)
        save_reading_to_csv(record)

        stats = calculate_history_stats(history_records)
        print(
            f"[{record['timestamp']}] "
            f"距離: {format_value(dist, ' cm')} | 靠近: {close_sec:.1f}s | "
            f"溫度: {format_value(temp, '°C', 0)} | 濕度: {format_value(hum, '%', 0)} | "
            f"狀態: {status_label} | 均距: {format_value(stats['avg_dist'], ' cm', 2)} | "
            f"警報率: {stats['alarm_rate']:.1f}%"
        )
    except Exception as error:
        print(f"[警告] 封包處理失敗（{msg.payload}）：{error}")


def main() -> None:
    global alert_dist_limit
    print("=== 冰箱未關／異常靠近警報系統（電腦端 MQTT 監控）===")
    alert_dist_limit = get_valid_dist_threshold()
    print(f"警戒距離門檻：{alert_dist_limit:.1f} cm")

    unique_id = f"pc-{STUDENT_ID}-{uuid.uuid4().hex[:6]}"
    print(f"Client ID：{unique_id}")
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=unique_id,
    )
    if MQTT_USER:
        client.username_pw_set(MQTT_USER, MQTT_PASS)
    client.on_connect = on_connect
    client.on_subscribe = on_subscribe
    client.on_disconnect = on_disconnect
    client.on_message = on_message

    if connect_with_backoff(client):
        try:
            client.loop_forever()
        except KeyboardInterrupt:
            print("\n使用者中斷程式，安全結束。")
            client.disconnect()


if __name__ == "__main__":
    main()
