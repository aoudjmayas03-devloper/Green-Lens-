import shutil
from pathlib import Path

from app.core.config import get_settings


class LocalStorage:
    """Stockage disque (MVP). Clés générées par le serveur uniquement, jamais par l'utilisateur."""

    def _path(self, key: str) -> Path:
        base = Path(get_settings().upload_dir).resolve()
        p = (base / key).resolve()
        if base not in p.parents:
            raise ValueError("invalid storage key")
        return p

    def save(self, key: str, data: bytes) -> None:
        p = self._path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)

    def delete_dir(self, prefix: str) -> None:
        shutil.rmtree(self._path(prefix), ignore_errors=True)


def get_storage() -> LocalStorage:
    return LocalStorage()
