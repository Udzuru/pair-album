import time
from collections import defaultdict

_buckets: dict = defaultdict(list)


def check_rate_limit(key: str, limit: int = 5, window_sec: int = 60) -> bool:
    now = time.time()
    _buckets[key] = [t for t in _buckets[key] if now - t < window_sec]
    if len(_buckets[key]) >= limit:
        return False
    _buckets[key].append(now)
    return True
