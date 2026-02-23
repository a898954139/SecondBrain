"""Vault file operations with safe path handling."""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from app.config import settings


@dataclass(slots=True)
class VaultFileInfo:
    """Metadata for a vault file."""

    path: str
    size: int
    modified_at: str


class VaultService:
    """Read/write/list vault files with path traversal protection."""

    def __init__(self) -> None:
        self.vault_root = settings.get_vault_path().resolve()

    def list_files(self, *, prefix: str = "", limit: int = 200) -> list[VaultFileInfo]:
        prefix_path = self._resolve_relative_path(prefix, allow_directory=True)
        files: list[VaultFileInfo] = []
        for path in sorted(prefix_path.rglob("*.md")):
            if not path.is_file():
                continue
            rel = path.relative_to(self.vault_root).as_posix()
            stat = path.stat()
            files.append(
                VaultFileInfo(
                    path=rel,
                    size=stat.st_size,
                    modified_at=self._format_mtime(stat.st_mtime),
                )
            )
            if len(files) >= limit:
                break
        return files

    def read_file(self, path: str) -> tuple[str, VaultFileInfo]:
        file_path = self._resolve_relative_path(path)
        if not file_path.exists() or not file_path.is_file():
            raise FileNotFoundError(path)
        content = file_path.read_text(encoding="utf-8", errors="ignore")
        stat = file_path.stat()
        info = VaultFileInfo(
            path=file_path.relative_to(self.vault_root).as_posix(),
            size=stat.st_size,
            modified_at=self._format_mtime(stat.st_mtime),
        )
        return content, info

    def write_file(self, path: str, content: str) -> VaultFileInfo:
        file_path = self._resolve_relative_path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        stat = file_path.stat()
        return VaultFileInfo(
            path=file_path.relative_to(self.vault_root).as_posix(),
            size=stat.st_size,
            modified_at=self._format_mtime(stat.st_mtime),
        )

    def _resolve_relative_path(
        self, raw: str, *, allow_directory: bool = False
    ) -> Path:
        cleaned = raw.strip()
        if cleaned in {"", ".", "./"} and allow_directory:
            return self.vault_root
        if not cleaned:
            raise ValueError("Path must not be empty")
        candidate = (self.vault_root / cleaned).resolve()
        if not str(candidate).startswith(str(self.vault_root)):
            raise ValueError("Path escapes vault root")
        if not allow_directory and candidate.is_dir():
            raise ValueError("Path points to a directory")
        return candidate

    def _format_mtime(self, mtime: float) -> str:
        return datetime.fromtimestamp(mtime, tz=UTC).isoformat()
