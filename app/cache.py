"""
Basit bellek içi önbellek
"""
import time
from threading import Lock
from typing import Any, Optional, Dict, Tuple


class BellekOnbellek:
    """Thread-safe bellek içi önbellek"""

    def __init__(self, ttl: int = 86400):
        self._ttl = ttl
        self._cache: Dict[str, Tuple[float, Any]] = {}
        self._lock = Lock()

    def get(self, key: str) -> Optional[Any]:
        """Anahtara karşılık gelen değeri döndür, süresi dolmuşsa None"""
        with self._lock:
            if key in self._cache:
                expiry, value = self._cache[key]
                if time.time() < expiry:
                    return value
                else:
                    del self._cache[key]
            return None

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Değeri önbelleğe yaz"""
        ttl = ttl or self._ttl
        with self._lock:
            self._cache[key] = (time.time() + ttl, value)

    def delete(self, key: str) -> None:
        """Anahtarı önbellekten sil"""
        with self._lock:
            self._cache.pop(key, None)

    def clear(self) -> None:
        """Tüm önbelleği temizle"""
        with self._lock:
            self._cache.clear()

    def keys(self) -> list:
        """Tüm anahtarları döndür"""
        with self._lock:
            return list(self._cache.keys())

    def size(self) -> int:
        """Önbellekteki öğe sayısı"""
        with self._lock:
            return len(self._cache)


# Global önbellek örneği
onbellek = BellekOnbellek(ttl=86400)  # 24 saat
