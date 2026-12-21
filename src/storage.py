import csv
from pathlib import Path
from typing import Dict, List, Optional

DATA_FILE = Path("data/fridge_log.csv")


def format_value(value: object, unit: str = "", digits: int = 1) -> str:
    """將數值格式化為指定小數位數；遇到 None 時回傳『讀取失敗』。"""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f"{value:.{digits}f}{unit}"
    return "讀取失敗"


def save_reading_to_csv(record: Dict[str, object], filepath: Path = DATA_FILE) -> bool:
    """將單筆感測紀錄附加寫入 CSV 檔案，發生 IO 錯誤時不崩潰。"""
    try:
        filepath.parent.mkdir(parents=True, exist_ok=True)
        file_exists = filepath.exists()
        fieldnames = ["timestamp", "temp", "hum", "dist", "close_sec", "alarm"]
        with open(filepath, mode="a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            if not file_exists:
                writer.writeheader()
            writer.writerow(record)
        return True
    except OSError as error:
        print(f"[錯誤] 無法寫入 CSV：{error}")
        return False


def calculate_history_stats(history: List[Dict[str, object]]) -> Dict[str, Optional[float]]:
    """使用迴圈計算有效距離的平均值與警報次數佔比。"""
    if not history:
        return {"avg_dist": None, "alarm_rate": 0.0}

    valid_dists: List[float] = []
    alarm_count = 0
    for item in history:
        dist = item.get("dist")
        if isinstance(dist, (int, float)) and not isinstance(dist, bool):
            valid_dists.append(float(dist))
        if item.get("alarm"):
            alarm_count += 1

    avg_dist = sum(valid_dists) / len(valid_dists) if valid_dists else None
    alarm_rate = (alarm_count / len(history)) * 100.0
    return {"avg_dist": avg_dist, "alarm_rate": alarm_rate}
