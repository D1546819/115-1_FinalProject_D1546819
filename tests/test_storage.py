"""自動化單元測試：驗證 src/storage.py 的格式化、統計計算與 CSV 寫檔容錯。"""

import csv
import sys
import tempfile
from pathlib import Path

# 讓測試可直接從專案根目錄執行：uv run tests/test_storage.py
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from storage import calculate_history_stats, format_value, save_reading_to_csv


def test_format_value() -> None:
    """驗證數值格式化精度與 None / 布林值防呆。"""
    assert format_value(12.84, " cm", 1) == "12.8 cm"
    assert format_value(25, "°C", 0) == "25°C"
    assert format_value(None, " cm", 1) == "讀取失敗"
    assert format_value(True, " cm", 1) == "讀取失敗"


def test_calculate_history_stats() -> None:
    """驗證平均距離（自動略過 None）與警報率計算。"""
    assert calculate_history_stats([]) == {"avg_dist": None, "alarm_rate": 0.0}

    sample_history = [
        {"dist": 21.0, "alarm": False},
        {"dist": 15.0, "alarm": False},
        {"dist": 12.0, "alarm": True},
        {"dist": None, "alarm": False},
    ]
    stats = calculate_history_stats(sample_history)
    assert stats["avg_dist"] == 16.0  # (21 + 15 + 12) / 3
    assert stats["alarm_rate"] == 25.0  # 1 / 4 = 25%


def test_save_reading_to_csv() -> None:
    """驗證 CSV 標頭建立、附加寫入與資料內容一致。"""
    with tempfile.TemporaryDirectory() as tmp_dir:
        csv_path = Path(tmp_dir) / "test_log.csv"
        record = {
            "timestamp": "2026-12-21 23:45:41",
            "temp": None,
            "hum": None,
            "dist": 12.8,
            "close_sec": 1.0,
            "alarm": True,
        }
        assert save_reading_to_csv(record, filepath=csv_path) is True
        assert csv_path.exists()

        with open(csv_path, mode="r", encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        assert len(rows) == 1
        assert rows[0]["dist"] == "12.8"
        assert rows[0]["alarm"] == "True"


def main() -> None:
    test_format_value()
    test_calculate_history_stats()
    test_save_reading_to_csv()
    print("ALL TESTS PASSED (3/3): format_value, calculate_history_stats, save_reading_to_csv")


if __name__ == "__main__":
    main()
