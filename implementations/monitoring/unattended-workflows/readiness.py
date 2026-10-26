"""Bounded readiness polling; exceptions never imply successful acceptance."""
import time

def wait_ready(check, timeout=60, interval=2, *, clock=time.monotonic, sleep=time.sleep):
    if timeout <= 0 or interval <= 0:
        raise ValueError('Positive timeout and interval required')
    deadline = clock() + timeout
    while True:
        try:
            if check():
                return True
        except (OSError, ValueError, RuntimeError):
            pass
        remaining = deadline - clock()
        if remaining <= 0:
            return False
        sleep(min(interval, remaining))
