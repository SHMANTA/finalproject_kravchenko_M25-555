import json
import os
from tempfile import NamedTemporaryFile


class Storage:
    def __init__(self, config):
        self.config = config

    def load_rates(self) -> dict:
        if not os.path.exists(self.config.RATES_FILE_PATH):
            return {"pairs": {}, "last_refresh": None}

        with open(self.config.RATES_FILE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_rates(self, data: dict):
        tmp = NamedTemporaryFile("w", delete=False, encoding="utf-8")
        json.dump(data, tmp, indent=2)
        tmp.close()
        os.replace(tmp.name, self.config.RATES_FILE_PATH)

    def append_history(self, entries: list):
        history = []
        if os.path.exists(self.config.HISTORY_FILE_PATH):
            with open(self.config.HISTORY_FILE_PATH, "r", encoding="utf-8") as f:
                try:
                    history = json.load(f)
                except json.JSONDecodeError:
                    history = []

        history.extend(entries)

        tmp = NamedTemporaryFile("w", delete=False, encoding="utf-8")
        json.dump(history, tmp, indent=2)
        tmp.close()
        os.replace(tmp.name, self.config.HISTORY_FILE_PATH)
