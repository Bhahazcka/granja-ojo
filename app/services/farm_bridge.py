"""Cliente HTTP hacia el backend de ventas (Farm Adapter)."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

from PySide6.QtCore import QObject, QThread, Signal

from app.config import DEFAULT_BACKEND_URL, LOCAL_BACKEND_URLS


class _Job(QThread):
    done = Signal(object)
    fail = Signal(str)

    def __init__(self, fn, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._fn = fn

    def run(self) -> None:  # noqa: D401
        try:
            self.done.emit(self._fn())
        except Exception as exc:  # noqa: BLE001
            self.fail.emit(str(exc))


class FarmBridge(QObject):
    synced = Signal(dict)
    live_ready = Signal(dict)
    live_stopped = Signal(dict)
    failed = Signal(str)
    backend_changed = Signal(str)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self.backend_url = DEFAULT_BACKEND_URL
        self.api_key = "farm-dev-key"
        self.enabled = True
        self._jobs: List[_Job] = []
        self._syncing = False

    def configure(self, backend_url: str, api_key: str, enabled: bool) -> None:
        self.backend_url = (backend_url or DEFAULT_BACKEND_URL).rstrip("/")
        self.api_key = api_key or "farm-dev-key"
        self.enabled = enabled

    def sync_devices(self, devices: List[Dict[str, Any]]) -> None:
        if not self.enabled or self._syncing:
            return
        self._syncing = True
        payload = {"devices": devices}

        def _done(data: object) -> None:
            self._syncing = False
            self.synced.emit(data if isinstance(data, dict) else {})

        def _err(msg: str) -> None:
            self._syncing = False
            self.failed.emit(msg)

        self._start(lambda: self._request("POST", "/api/farm/devices/sync", payload), _done, _err)

    def start_live(self, serial: str, tiktok_username: str, product_sku: str) -> None:
        payload = {
            "serial": serial,
            "tiktok_username": tiktok_username,
            "product_sku": product_sku,
        }
        self._start(
            lambda: self._request("POST", "/api/farm/live/start", payload),
            lambda data: self.live_ready.emit(data if isinstance(data, dict) else {}),
        )

    def stop_live(self, serial: str) -> None:
        self._start(
            lambda: self._request("POST", "/api/farm/live/stop", {"serial": serial}),
            lambda data: self.live_stopped.emit(data if isinstance(data, dict) else {}),
        )

    def _start(self, fn, success, fail=None) -> None:
        job = _Job(fn, self)

        def _ok(data: object, j: _Job = job) -> None:
            success(data)
            if j in self._jobs:
                self._jobs.remove(j)

        def _err(msg: str, j: _Job = job) -> None:
            if fail:
                fail(msg)
            else:
                self.failed.emit(msg)
            if j in self._jobs:
                self._jobs.remove(j)

        job.done.connect(_ok)
        job.fail.connect(_err)
        self._jobs.append(job)
        job.start()

    def _request(self, method: str, path: str, payload: Optional[dict] = None) -> dict:
        try:
            return self._open(method, path, payload, self.backend_url)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(self._http_message(exc.code, path, detail)) from exc
        except urllib.error.URLError as exc:
            if self._is_unreachable(exc) and self._is_local(self.backend_url):
                fallback = DEFAULT_BACKEND_URL.rstrip("/")
                try:
                    data = self._open(method, path, payload, fallback)
                except urllib.error.HTTPError as http_exc:
                    detail = http_exc.read().decode("utf-8", errors="replace")
                    self._use_backend(fallback)
                    raise RuntimeError(self._http_message(http_exc.code, path, detail)) from http_exc
                except urllib.error.URLError as fallback_exc:
                    raise RuntimeError(self._url_message(fallback, fallback_exc)) from fallback_exc
                self._use_backend(fallback)
                return data
            raise RuntimeError(self._url_message(self.backend_url, exc)) from exc

    def _open(self, method: str, path: str, payload: Optional[dict], base: str) -> dict:
        url = f"{base.rstrip('/')}{path}"
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=body, method=method)
        req.add_header("Content-Type", "application/json")
        req.add_header("X-Farm-Key", self.api_key)
        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}

    def _use_backend(self, url: str) -> None:
        if self.backend_url.rstrip("/") == url.rstrip("/"):
            return
        self.backend_url = url.rstrip("/")
        self.backend_changed.emit(self.backend_url)

    @staticmethod
    def _is_local(url: str) -> bool:
        return url.rstrip("/") in {u.rstrip("/") for u in LOCAL_BACKEND_URLS} or url.startswith(
            ("http://127.0.0.1:", "http://localhost:")
        )

    @staticmethod
    def _is_unreachable(exc: urllib.error.URLError) -> bool:
        reason = exc.reason
        winerror = getattr(reason, "winerror", None)
        errno = getattr(reason, "errno", None)
        return winerror in {10061, 10060} or errno in {111, 61, 10061}

    @staticmethod
    def _http_message(code: int, path: str, detail: str) -> str:
        if code == 401:
            return (
                "El backend respondió 401: la Farm API key no coincide. "
                "Revisá Live / Ventas (misma clave que FARM_API_KEY del servidor)."
            )
        return f"HTTP {code} {path}: {detail}"

    @staticmethod
    def _url_message(url: str, exc: urllib.error.URLError) -> str:
        reason = exc.reason
        winerror = getattr(reason, "winerror", None)
        if winerror == 10061:
            return (
                f"Nadie está escuchando en {url}. "
                f"Poné {DEFAULT_BACKEND_URL} en Live / Ventas, o arrancá el backend local en el puerto 8000."
            )
        if winerror == 10060:
            return f"Tiempo agotado al contactar {url}. Revisá internet o la URL del backend."
        return f"No se pudo contactar el backend ({url}): {reason}"
