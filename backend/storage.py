import os
import shutil
from abc import ABC, abstractmethod


class StorageBackend(ABC):
    @abstractmethod
    def save_artifact(self, file_path: str, destination_uri: str) -> str:
        pass

    @abstractmethod
    def load_artifact(self, uri: str, download_path: str) -> str:
        pass


class LocalStorage(StorageBackend):
    def __init__(self, base_dir: str = "./artifacts"):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    def save_artifact(self, file_path: str, destination_uri: str) -> str:
        dest = os.path.join(self.base_dir, destination_uri)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy(file_path, dest)
        return dest

    def load_artifact(self, uri: str, download_path: str) -> str:
        src = os.path.join(self.base_dir, uri)
        shutil.copy(src, download_path)
        return download_path


class S3Storage(StorageBackend):
    def save_artifact(self, file_path: str, destination_uri: str) -> str:
        raise NotImplementedError("S3 Backend to be implemented in Phase 4")

    def load_artifact(self, uri: str, download_path: str) -> str:
        raise NotImplementedError("S3 Backend to be implemented in Phase 4")


# Dependency injection
def get_storage_backend() -> StorageBackend:
    return LocalStorage()
