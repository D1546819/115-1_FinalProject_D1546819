import json
import time
import dht
import machine
import network
import ubinascii
from machine import Pin, PWM, time_pulse_us
from umqtt.simple import MQTTClient
from wifi_config import (
    STUDENT_ID,
    WIFI_SSID,
    WIFI_PASS,
    MQTT_BROKER,
    MQTT_PORT,
    MQTT_USER,
    MQTT_PASS,
)

CLIENT_ID = b"fridge-" + ubinascii.hexlify(machine.unique_id())
TOPIC_STATUS = f"{STUDENT_ID}/aita/esp32/fridge/status".encode()
TOPIC_CMD = f"{STUDENT_ID}/aita/esp32/fridge/cmd".encode()

# === 偵測參數 ===
DIST_LIMIT = 20.0   # 判定「靠近」的距離上限（公分）
DELAY_SEC = 1.0     # 連續靠近幾秒後響鈴
STEP_SEC = 0.2      # 每次偵測間隔（秒）
REPORT_STEPS = 10   # 每 10 次（約 2 秒）讀溫濕度並上報一次
BUZZER_VOL = 512    # 蜂鳴器音量（0~1023）

# === 硬體腳位 ===
trig_pin = Pin(5, Pin.OUT)
echo_pin = Pin(18, Pin.IN)
dht_sensor = dht.DHT11(Pin(15))  # 預留腳位，未接線時會回傳 None
buzzer = PWM(Pin(25), freq=2000)
buzzer.duty(0)

state = {"muted": False, "stay_sec": 0.0}


def set_buzzer(on):
    """開啟或關閉蜂鳴器。"""
    buzzer.duty(BUZZER_VOL if on else 0)


def on_cmd(topic, msg):
    """收到遠端指令時更新靜音狀態。"""
    if msg.decode().strip() == "mute_alarm":
        state["muted"] = True
        set_buzzer(False)
        print(">> 收到遠端靜音指令")


def start_wifi():
    """啟動 Wi-Fi 背景連線，不擋住感測流程。"""
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        wlan.connect(WIFI_SSID, WIFI_PASS)
    return wlan


def connect_mqtt(wlan):
    """連線 MQTT 並訂閱控制指令，失敗回傳 None。"""
    if not wlan.isconnected():
        return None
    try:
        client = MQTTClient(
            CLIENT_ID,
            MQTT_BROKER,
            port=MQTT_PORT,
            user=MQTT_USER.encode() if MQTT_USER else None,
            password=MQTT_PASS.encode() if MQTT_PASS else None,
            keepalive=60,
        )
        client.set_callback(on_cmd)
        client.connect()
        client.subscribe(TOPIC_CMD)
        print(">> MQTT 已連線")
        return client
    except Exception:
        return None


def measure_cm():
    """量測超音波距離（公分），逾時或失敗回傳 None。"""
    try:
        trig_pin.value(0)
        time.sleep_us(2)
        trig_pin.value(1)
        time.sleep_us(10)
        trig_pin.value(0)
        pulse = time_pulse_us(echo_pin, 1, 30000)
        if pulse < 0:
            return None
        return round(pulse * 0.0343 / 2, 1)
    except Exception:
        return None


def read_env(prev_temp, prev_hum):
    """讀取 DHT11 溫濕度，失敗時保留上次數值。"""
    try:
        dht_sensor.measure()
        return dht_sensor.temperature(), dht_sensor.humidity()
    except Exception:
        return prev_temp, prev_hum


def format_status(dist, stay_sec, alarm):
    """組合終端機要印出的狀態文字。"""
    dist_info = f"{dist} cm" if dist is not None else "讀取失敗"
    alarm_info = "警報中" if alarm else "正常"
    return f"距離: {dist_info} | 靠近: {stay_sec:.1f} 秒 | 狀態: {alarm_info}"


def run():
    wlan = start_wifi()
    client = connect_mqtt(wlan)
    temp, hum = None, None
    prev_alarm = False
    tick = 0

    while True:
        if client:
            try:
                client.check_msg()
            except Exception:
                client = None

        dist = measure_cm()
        is_close = (dist is not None) and (dist < DIST_LIMIT)
        if is_close:
            state["stay_sec"] = round(state["stay_sec"] + STEP_SEC, 1)
        else:
            state["stay_sec"] = 0.0
            if dist is not None:
                state["muted"] = False

        alarm = is_close and (state["stay_sec"] >= DELAY_SEC) and (not state["muted"])
        set_buzzer(alarm)

        is_report_time = (tick % REPORT_STEPS == 0)
        if is_report_time:
            temp, hum = read_env(temp, hum)

        if is_report_time or (alarm != prev_alarm):
            payload = {
                "temp": temp,
                "hum": hum,
                "dist": dist,
                "close_sec": state["stay_sec"],
                "alarm": alarm,
            }
            text = format_status(dist, state["stay_sec"], alarm)

            try:
                if client is None and is_report_time:
                    client = connect_mqtt(wlan)
                if client:
                    client.publish(TOPIC_STATUS, json.dumps(payload))
                    print(f"[連線] {text}")
                else:
                    print(f"[離線] {text}")
            except Exception:
                client = None
                print(f"[斷線] {text}")

            prev_alarm = alarm

        tick += 1
        time.sleep(STEP_SEC)


if __name__ == "__main__":
    run()