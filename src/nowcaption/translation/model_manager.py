"""Explicit Argos translation package download and removal."""
from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass

LOG = logging.getLogger(__name__)


@dataclass(frozen=True)
class ModelStatus:
    installed: bool
    busy: bool
    message: str


class ArgosModelManager:
    """Manage the English-to-Ukrainian Argos package."""

    def __init__(self, source_lang: str = 'en', target_lang: str = 'uk') -> None:
        self.source_lang = source_lang
        self.target_lang = target_lang
        self._busy = False
        self._operation = ''
        self._stopping = False
        self._lock = threading.Lock()
        self._threads: list[threading.Thread] = []

    def status(self) -> ModelStatus:
        with self._lock:
            busy, operation = self._busy, self._operation
        try:
            from argostranslate import package

            installed = any(
                pkg.from_code == self.source_lang and pkg.to_code == self.target_lang
                for pkg in package.get_installed_packages()
            )
            message = operation or ('Installed' if installed else 'Not installed')
            return ModelStatus(installed, busy, message)
        except ImportError:
            return ModelStatus(False, busy, operation or 'Argos Translate is not installed')
        except Exception as e:
            LOG.exception('Could not inspect Argos packages')
            return ModelStatus(False, busy, operation or f'Could not inspect model: {e}')

    def download(self, callback: Callable[[ModelStatus], None]) -> None:
        with self._lock:
            if self._busy or self._stopping:
                return
            self._busy = True
            self._operation = 'Downloading...'
        callback(self.status())
        thread = threading.Thread(target=self._download, args=(callback,), name='argos-model', daemon=True)
        with self._lock:
            self._threads.append(thread)
        thread.start()

    def remove(self, callback: Callable[[ModelStatus], None]) -> None:
        with self._lock:
            if self._busy or self._stopping:
                return
            self._busy = True
            self._operation = 'Removing...'
        callback(self.status())
        thread = threading.Thread(target=self._remove, args=(callback,), name='argos-model', daemon=True)
        with self._lock:
            self._threads.append(thread)
        thread.start()

    def stop(self) -> None:
        with self._lock:
            self._stopping = True
            threads = list(self._threads)
        for thread in threads:
            thread.join(timeout=3)

    def _download(self, callback: Callable[[ModelStatus], None]) -> None:
        try:
            from argostranslate import package

            package.update_package_index()
            available = [
                pkg for pkg in package.get_available_packages()
                if pkg.from_code == self.source_lang and pkg.to_code == self.target_lang
            ]
            if not available:
                raise RuntimeError('English-to-Ukrainian package is not available')
            available[0].install()
            status = ModelStatus(True, False, 'English-to-Ukrainian model installed')
        except Exception as e:
            LOG.exception('Argos model download failed')
            status = ModelStatus(False, False, f'Model download failed: {e}')
        finally:
            with self._lock:
                self._busy = False
                self._operation = ''
        with self._lock:
            stopping = self._stopping
        if not stopping:
            callback(status)

    def _remove(self, callback: Callable[[ModelStatus], None]) -> None:
        try:
            from argostranslate import package

            installed = [
                pkg for pkg in package.get_installed_packages()
                if pkg.from_code == self.source_lang and pkg.to_code == self.target_lang
            ]
            for pkg in installed:
                package.uninstall(pkg)
            status = ModelStatus(False, False, 'English-to-Ukrainian model removed')
        except Exception as e:
            LOG.exception('Argos model removal failed')
            status = ModelStatus(False, False, f'Model removal failed: {e}')
        finally:
            with self._lock:
                self._busy = False
                self._operation = ''
        with self._lock:
            stopping = self._stopping
        if not stopping:
            callback(status)
