from datetime import datetime, timedelta


class Rotator:
    """Ротация лога при достижении размера файла и раз в сутки (в полночь)."""

    def __init__(self, size_bytes: int):
        self._size = size_bytes
        self._next_rotation = self._next_midnight(datetime.now())

    @staticmethod
    def _next_midnight(now: datetime) -> datetime:
        return (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)

    def should_rotate(self, message, file) -> bool:
        file.seek(0, 2)  # конец файла
        if file.tell() + len(message) > self._size:
            return True
        if message.record["time"].timestamp() >= self._next_rotation.timestamp():
            self._next_rotation = self._next_midnight(message.record["time"])
            return True
        return False
