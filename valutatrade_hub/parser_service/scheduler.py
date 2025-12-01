import time
from valutatrade_hub.logging_config import logger


def scheduler(updater, interval_seconds=1800):
    logger.info(f"Scheduler started: interval {interval_seconds}s")

    while True:
        updater.run_update()
        time.sleep(interval_seconds)
