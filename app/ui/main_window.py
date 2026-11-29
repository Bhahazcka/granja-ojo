"""Ventana principal de Android Control Center."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStatusBar,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.config import DEFAULT_BACKEND_URL, AppConfig
from app.core.adb import AdbClient, AdbDevice, AdbError
from app.services.farm_bridge import FarmBridge
from app.services.scrcpy_manager import ScrcpyError, ScrcpyManager
from app.ui.styles import APP_STYLESHEET


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Android Control Center")
        self.resize(980, 680)
        self.setStyleSheet(APP_STYLESHEET)

        self.config = AppConfig.load()
        self.adb: AdbClient | None = None
        self.scrcpy = ScrcpyManager(
            scrcpy_path=self.config.scrcpy_path,
            options=self.config.scrcpy,
            parent=self,
        )
        self.scrcpy.started.connect(self._on_scrcpy_started)
        self.scrcpy.stopped.connect(self._on_scrcpy_stopped)
        self.scrcpy.failed.connect(self._on_scrcpy_failed)

        self.farm = FarmBridge(self)
        self.farm.configure(
            self.config.sales.backend_url,
            self.config.sales.farm_api_key,
            self.config.sales.enabled,
        )
        self.farm.synced.connect(self._on_farm_synced)
        self.farm.live_ready.connect(self._on_farm_live_ready)
        self.farm.live_stopped.connect(self._on_farm_live_stopped)
        self.farm.failed.connect(self._on_farm_failed)
        self.farm.backend_changed.connect(self._on_backend_changed)
        self._farm_lives: dict = {}
        self._devices_cache: list[AdbDevice] = []
        self._last_farm_fail_log = 0.0
        self._selected_serial: str | None = None

        self._build_menu()
        self._build_ui()
        self._init_adb()
        self._setup_auto_refresh()
        self.refresh_devices()
        self._append_log("Android Control Center listo.")

    # ------------------------------------------------------------------ UI
    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("&Archivo")
        act_refresh = QAction("Actualizar dispositivos", self)
        act_refresh.setShortcut("F5")
        act_refresh.triggered.connect(self.refresh_devices)
        file_menu.addAction(act_refresh)

        act_quit = QAction("Salir", self)
        act_quit.triggered.connect(self.close)
        file_menu.addAction(act_quit)

        tools_menu = self.menuBar().addMenu("&Herramientas")
        act_stop_all = QAction("Detener todos los scrcpy", self)
        act_stop_all.triggered.connect(self.stop_all_scrcpy)
        tools_menu.addAction(act_stop_all)

        help_menu = self.menuBar().addMenu("A&yuda")
        act_about = QAction("Acerca de", self)
        act_about.triggered.connect(self._show_about)
        help_menu.addAction(act_about)

    def _build_ui(self) -> None:
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        title = QLabel("Android Control Center")
        title.setObjectName("titleLabel")
        layout.addWidget(title)

        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMinimumHeight(160)

        body = QHBoxLayout()
        body.addWidget(self._build_devices_panel(), stretch=2)
        body.addWidget(self._build_tabs(), stretch=3)
        layout.addLayout(body, stretch=1)

        layout.addWidget(QLabel("Salida / logcat"))
        layout.addWidget(self.log_output)

        self.setCentralWidget(root)
        self.setStatusBar(QStatusBar())

    def _build_devices_panel(self) -> QWidget:
        box = QGroupBox("Dispositivos ADB")
        v = QVBoxLayout(box)

        self.device_list = QListWidget()
        self.device_list.setSelectionMode(QListWidget.SingleSelection)
        self.device_list.currentItemChanged.connect(self._on_device_selected)
        v.addWidget(self.device_list, stretch=1)

        row = QHBoxLayout()
        self.btn_refresh = QPushButton("Actualizar")
        self.btn_refresh.clicked.connect(self.refresh_devices)
        self.chk_auto = QPushButton("Auto: ON")
        self.chk_auto.setCheckable(True)
        self.chk_auto.setChecked(True)
        self.chk_auto.clicked.connect(self._toggle_auto_refresh)
        row.addWidget(self.btn_refresh)
        row.addWidget(self.chk_auto)
        v.addLayout(row)
        return box

    def _build_tabs(self) -> QTabWidget:
        tabs = QTabWidget()
        tabs.addTab(self._build_mirror_tab(), "Espejo (scrcpy)")
        tabs.addTab(self._build_sales_tab(), "Live / Ventas")
        tabs.addTab(self._build_files_tab(), "Archivos / APK")
        tabs.addTab(self._build_logs_tab(), "Logs / Sistema")
        tabs.addTab(self._build_network_tab(), "Red / Wi‑Fi")
        return tabs

    def _build_mirror_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("Control de espejo de pantalla con scrcpy (QProcess)."))

        grid = QGridLayout()
        self.btn_scrcpy = QPushButton("Abrir scrcpy")
        self.btn_scrcpy.setObjectName("primaryButton")
        self.btn_scrcpy.clicked.connect(self.launch_scrcpy)

        self.btn_stop_scrcpy = QPushButton("Cerrar scrcpy")
        self.btn_stop_scrcpy.setObjectName("dangerButton")
        self.btn_stop_scrcpy.clicked.connect(self.stop_scrcpy)

        self.btn_scrcpy_all = QPushButton("Abrir scrcpy en todos")
        self.btn_scrcpy_all.clicked.connect(self.launch_scrcpy_all)

        self.btn_stop_all = QPushButton("Cerrar todos")
        self.btn_stop_all.clicked.connect(self.stop_all_scrcpy)

        grid.addWidget(self.btn_scrcpy, 0, 0)
        grid.addWidget(self.btn_stop_scrcpy, 0, 1)
        grid.addWidget(self.btn_scrcpy_all, 1, 0)
        grid.addWidget(self.btn_stop_all, 1, 1)
        layout.addLayout(grid)

        form = QFormLayout()
        self.spin_max_size = QSpinBox()
        self.spin_max_size.setRange(480, 4096)
        self.spin_max_size.setValue(self.config.scrcpy.max_size)
        self.edit_bitrate = QLineEdit(self.config.scrcpy.bit_rate)
        form.addRow("Max size", self.spin_max_size)
        form.addRow("Bitrate", self.edit_bitrate)
        layout.addLayout(form)

        apply = QPushButton("Aplicar opciones scrcpy")
        apply.clicked.connect(self._apply_scrcpy_options)
        layout.addWidget(apply)
        layout.addStretch(1)
        return page

    def _build_sales_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        hint = QLabel(
            "Acoplamiento con el backend de ventas. Declará un LIVE para obtener "
            "el enlace de WhatsApp (capture_url) y pegarlo en TikTok."
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        form = QFormLayout()
        self.edit_backend_url = QLineEdit(self.config.sales.backend_url)
        self.edit_backend_url.setPlaceholderText(DEFAULT_BACKEND_URL)
        self.edit_farm_key = QLineEdit(self.config.sales.farm_api_key)
        self.edit_tiktok_user = QLineEdit()
        self.edit_tiktok_user.setPlaceholderText("ej. mitienda.bo")
        self.edit_tiktok_user.textEdited.connect(self._remember_tiktok_user)
        self.edit_product_sku = QLineEdit()
        self.edit_product_sku.setPlaceholderText("SKU opcional, ej. POL-NEG-M")
        form.addRow("Backend", self.edit_backend_url)
        form.addRow("Farm API key", self.edit_farm_key)
        form.addRow("Cuenta TikTok", self.edit_tiktok_user)
        form.addRow("Producto en foco", self.edit_product_sku)
        layout.addLayout(form)

        save = QPushButton("Guardar conexión al backend")
        save.clicked.connect(self._save_sales_config)
        layout.addWidget(save)

        grid = QGridLayout()
        self.btn_live_start = QPushButton("Declarar LIVE")
        self.btn_live_start.setObjectName("successButton")
        self.btn_live_start.clicked.connect(self.start_live)
        self.btn_live_stop = QPushButton("Cerrar LIVE")
        self.btn_live_stop.setObjectName("dangerButton")
        self.btn_live_stop.clicked.connect(self.stop_live)
        self.btn_copy_url = QPushButton("Copiar enlace WhatsApp")
        self.btn_copy_url.clicked.connect(self.copy_capture_url)
        grid.addWidget(self.btn_live_start, 0, 0)
        grid.addWidget(self.btn_live_stop, 0, 1)
        grid.addWidget(self.btn_copy_url, 1, 0, 1, 2)
        layout.addLayout(grid)

        self.lbl_live_code = QLabel("Sin live declarado")
        self.lbl_live_code.setWordWrap(True)
        layout.addWidget(self.lbl_live_code)
        self.edit_capture_url = QLineEdit()
        self.edit_capture_url.setReadOnly(True)
        self.edit_capture_url.setPlaceholderText("El enlace wa.me aparecerá aquí")
        layout.addWidget(self.edit_capture_url)
        layout.addStretch(1)
        return page

    def _build_files_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        self.btn_push = QPushButton("Enviar archivo (push)")
        self.btn_pull = QPushButton("Recibir archivo (pull)")
        self.btn_install = QPushButton("Instalar APK")
        self.btn_push.clicked.connect(self.push_file)
        self.btn_pull.clicked.connect(self.pull_file)
        self.btn_install.clicked.connect(self.install_apk)

        for btn in (self.btn_push, self.btn_pull, self.btn_install):
            layout.addWidget(btn)

        hint = QLabel(
            f"Destino remoto por defecto: {self.config.remote_default_dir}/<nombre>"
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addStretch(1)
        return page

    def _build_logs_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        self.btn_logcat = QPushButton("Ver logcat (dump)")
        self.btn_logcat.setObjectName("primaryButton")
        self.btn_logcat.clicked.connect(self.show_logcat)

        self.btn_clear_log_view = QPushButton("Limpiar panel")
        self.btn_clear_log_view.clicked.connect(self.log_output.clear)

        self.btn_reboot = QPushButton("Reiniciar dispositivo")
        self.btn_reboot.setObjectName("dangerButton")
        self.btn_reboot.clicked.connect(self.reboot_device)

        layout.addWidget(self.btn_logcat)
        layout.addWidget(self.btn_clear_log_view)
        layout.addWidget(self.btn_reboot)
        layout.addStretch(1)
        return page

    def _build_network_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        form = QFormLayout()
        self.edit_wifi_ip = QLineEdit()
        self.edit_wifi_ip.setPlaceholderText("192.168.1.50")
        self.spin_wifi_port = QSpinBox()
        self.spin_wifi_port.setRange(1, 65535)
        self.spin_wifi_port.setValue(5555)
        form.addRow("IP del dispositivo", self.edit_wifi_ip)
        form.addRow("Puerto", self.spin_wifi_port)
        layout.addLayout(form)

        self.btn_tcpip = QPushButton("Activar ADB TCP/IP (usb)")
        self.btn_connect = QPushButton("Conectar por Wi‑Fi")
        self.btn_disconnect = QPushButton("Desconectar Wi‑Fi")
        self.btn_tcpip.clicked.connect(self.enable_tcpip)
        self.btn_connect.clicked.connect(self.connect_wifi)
        self.btn_disconnect.clicked.connect(self.disconnect_wifi)

        layout.addWidget(self.btn_tcpip)
        layout.addWidget(self.btn_connect)
        layout.addWidget(self.btn_disconnect)
        note = QLabel(
            "Flujo típico: USB → Activar TCP/IP → desconectar USB → Conectar por Wi‑Fi."
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch(1)
        return page

    # --------------------------------------------------------------- helpers
    def _init_adb(self) -> None:
        try:
            self.adb = AdbClient(self.config.adb_path)
            self.statusBar().showMessage(f"ADB: {self.adb.adb_path}")
            self._append_log(f"ADB detectado: {self.adb.adb_path}")
        except AdbError as exc:
            self.adb = None
            self.statusBar().showMessage(str(exc))
            self._append_log(f"ERROR ADB: {exc}")

        if self.scrcpy.is_available():
            self._append_log(f"scrcpy detectado: {self.scrcpy.scrcpy_path}")
        else:
            self._append_log(
                "AVISO: scrcpy no está en PATH. Configurá scrcpy_path en config.json."
            )

    def _setup_auto_refresh(self) -> None:
        self.refresh_timer = QTimer(self)
        self.refresh_timer.setInterval(max(2, self.config.auto_refresh_seconds) * 1000)
        self.refresh_timer.timeout.connect(self.refresh_devices)
        self.refresh_timer.start()

    def _toggle_auto_refresh(self) -> None:
        if self.chk_auto.isChecked():
            self.chk_auto.setText("Auto: ON")
            self.refresh_timer.start()
        else:
            self.chk_auto.setText("Auto: OFF")
            self.refresh_timer.stop()

    def _append_log(self, message: str) -> None:
        self.log_output.append(message)

    def _require_adb(self) -> AdbClient | None:
        if self.adb:
            return self.adb
        self._init_adb()
        if not self.adb:
            QMessageBox.warning(self, "ADB", "ADB no disponible.")
        return self.adb

    def get_selected_device(self, warn: bool = True) -> str | None:
        item = self.device_list.currentItem()
        if item:
            return item.data(Qt.UserRole)
        if warn:
            QMessageBox.warning(self, "Advertencia", "Selecciona un dispositivo.")
        return None

    def _apply_scrcpy_options(self) -> None:
        self.config.scrcpy.max_size = self.spin_max_size.value()
        self.config.scrcpy.bit_rate = self.edit_bitrate.text().strip() or "4M"
        self.scrcpy.options = self.config.scrcpy
        self.config.save()
        self._append_log(
            f"Opciones scrcpy: max-size={self.config.scrcpy.max_size}, "
            f"bitrate={self.config.scrcpy.bit_rate}"
        )

    # -------------------------------------------------------------- devices
    def refresh_devices(self) -> None:
        selected = self.get_selected_device(warn=False)
        adb = self._require_adb()
        if not adb:
            return

        try:
            devices = adb.devices()
        except AdbError as exc:
            self._append_log(f"Error ADB: {exc}")
            return

        self._devices_cache = devices
        self.device_list.blockSignals(True)
        self.device_list.clear()
        for device in devices:
            self._add_device_item(device)
        if selected:
            for i in range(self.device_list.count()):
                item = self.device_list.item(i)
                if item.data(Qt.UserRole) == selected:
                    self.device_list.setCurrentItem(item)
                    break
        self.device_list.blockSignals(False)

        ready = sum(1 for d in devices if d.is_ready)
        live_n = len(self._farm_lives)
        self.statusBar().showMessage(
            f"{len(devices)} dispositivo(s), {ready} listo(s) · "
            f"scrcpy activos: {len(self.scrcpy.active_serials())} · "
            f"lives: {live_n}"
        )
        self._sync_farm(devices)

    def _add_device_item(self, device: AdbDevice) -> None:
        item = QListWidgetItem(self._device_item_text(device))
        item.setData(Qt.UserRole, device.serial)
        if not device.is_ready:
            item.setFlags(item.flags() & ~Qt.ItemIsEnabled)
        self.device_list.addItem(item)

    def _device_item_text(self, device: AdbDevice) -> str:
        suffix = ""
        if self.scrcpy.is_running(device.serial):
            suffix += "  · scrcpy ON"
        live = self._farm_lives.get(device.serial) or {}
        if live:
            suffix += f"  · LIVE {live.get('public_code', '')}".rstrip()
        return device.label + suffix

    # --------------------------------------------------------------- scrcpy
    def launch_scrcpy(self) -> None:
        serial = self.get_selected_device()
        if not serial:
            return
        self._apply_scrcpy_options()
        try:
            self.scrcpy.start(serial)
        except ScrcpyError as exc:
            QMessageBox.warning(self, "scrcpy", str(exc))
            self._append_log(f"ERROR scrcpy: {exc}")

    def launch_scrcpy_all(self) -> None:
        adb = self._require_adb()
        if not adb:
            return
        self._apply_scrcpy_options()
        for serial in adb.serials(ready_only=True):
            if self.scrcpy.is_running(serial):
                continue
            try:
                self.scrcpy.start(serial)
            except ScrcpyError as exc:
                self._append_log(f"ERROR scrcpy {serial}: {exc}")

    def stop_scrcpy(self) -> None:
        serial = self.get_selected_device()
        if not serial:
            return
        self.scrcpy.stop(serial)
        self._append_log(f"scrcpy: señal de cierre enviada a {serial}")

    def stop_all_scrcpy(self) -> None:
        self.scrcpy.stop_all()
        self._append_log("scrcpy: deteniendo todas las sesiones")

    def _on_scrcpy_started(self, serial: str) -> None:
        self._append_log(f"scrcpy iniciado → {serial}")
        self.refresh_devices()

    def _on_scrcpy_stopped(self, serial: str, code: int) -> None:
        self._append_log(f"scrcpy cerrado ← {serial} (código {code})")
        self.refresh_devices()

    def _on_scrcpy_failed(self, serial: str, detail: str) -> None:
        self._append_log(f"scrcpy falló ({serial}): {detail}")
        QMessageBox.warning(self, "scrcpy", f"{serial}: {detail}")

    # ---------------------------------------------------------------- files
    def push_file(self) -> None:
        adb = self._require_adb()
        serial = self.get_selected_device()
        if not adb or not serial:
            return

        file_path, _ = QFileDialog.getOpenFileName(self, "Seleccionar archivo a enviar")
        if not file_path:
            return

        remote_name = Path(file_path).name
        default_remote = f"{self.config.remote_default_dir.rstrip('/')}/{remote_name}"
        remote_path, ok = QInputDialog.getText(
            self,
            "Ruta remota",
            "Destino en el dispositivo:",
            text=default_remote,
        )
        if not ok or not remote_path.strip():
            return

        try:
            out = adb.push(serial, file_path, remote_path.strip())
            self._append_log(f"PUSH OK → {remote_path.strip()}\n{out}")
            QMessageBox.information(self, "Push", f"Archivo enviado a:\n{remote_path}")
        except AdbError as exc:
            QMessageBox.critical(self, "Error push", str(exc))

    def pull_file(self) -> None:
        adb = self._require_adb()
        serial = self.get_selected_device()
        if not adb or not serial:
            return

        remote_path, ok = QInputDialog.getText(
            self,
            "Descargar archivo",
            "Ruta remota en el dispositivo:",
            text=self.config.remote_default_dir + "/",
        )
        if not ok or not remote_path.strip():
            return

        local_dir = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta destino")
        if not local_dir:
            return

        try:
            out = adb.pull(serial, remote_path.strip(), local_dir)
            self._append_log(f"PULL OK → {local_dir}\n{out}")
            QMessageBox.information(self, "Pull", f"Archivo descargado en:\n{local_dir}")
        except AdbError as exc:
            QMessageBox.critical(self, "Error pull", str(exc))

    def install_apk(self) -> None:
        adb = self._require_adb()
        serial = self.get_selected_device()
        if not adb or not serial:
            return

        apk_path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar APK", filter="Archivos APK (*.apk)"
        )
        if not apk_path:
            return

        try:
            out = adb.install(serial, apk_path)
            self._append_log(f"INSTALL OK\n{out}")
            QMessageBox.information(self, "APK", "APK instalado correctamente.")
        except AdbError as exc:
            QMessageBox.critical(self, "Error install", str(exc))

    # ----------------------------------------------------------------- logs
    def show_logcat(self) -> None:
        adb = self._require_adb()
        serial = self.get_selected_device()
        if not adb or not serial:
            return
        try:
            text = adb.logcat_dump(serial)
            self.log_output.clear()
            self.log_output.setPlainText(text or "(logcat vacío)")
            self.statusBar().showMessage(f"logcat de {serial} cargado")
        except AdbError as exc:
            self._append_log(f"Error logcat: {exc}")

    def reboot_device(self) -> None:
        adb = self._require_adb()
        serial = self.get_selected_device()
        if not adb or not serial:
            return
        confirm = QMessageBox.question(
            self,
            "Reiniciar",
            f"¿Reiniciar el dispositivo {serial}?",
        )
        if confirm != QMessageBox.Yes:
            return
        try:
            adb.reboot(serial)
            self._append_log(f"Reboot enviado a {serial}")
        except AdbError as exc:
            QMessageBox.critical(self, "Error reboot", str(exc))

    # -------------------------------------------------------------- network
    def enable_tcpip(self) -> None:
        adb = self._require_adb()
        serial = self.get_selected_device()
        if not adb or not serial:
            return
        port = self.spin_wifi_port.value()
        try:
            out = adb.enable_tcpip(serial, port)
            self._append_log(f"TCP/IP :{port} en {serial}\n{out}")
            QMessageBox.information(
                self,
                "TCP/IP",
                f"ADB escuchando en puerto {port}.\n"
                "Ahora podés desconectar el USB y usar Conectar por Wi‑Fi.",
            )
        except AdbError as exc:
            QMessageBox.critical(self, "Error tcpip", str(exc))

    def connect_wifi(self) -> None:
        adb = self._require_adb()
        if not adb:
            return
        ip = self.edit_wifi_ip.text().strip()
        if not ip:
            QMessageBox.warning(self, "Wi‑Fi", "Indicá la IP del dispositivo.")
            return
        target = f"{ip}:{self.spin_wifi_port.value()}"
        try:
            out = adb.connect(target)
            self._append_log(f"connect {target}\n{out}")
            self.refresh_devices()
        except AdbError as exc:
            QMessageBox.critical(self, "Error connect", str(exc))

    def disconnect_wifi(self) -> None:
        adb = self._require_adb()
        if not adb:
            return
        ip = self.edit_wifi_ip.text().strip()
        target = f"{ip}:{self.spin_wifi_port.value()}" if ip else None
        try:
            out = adb.disconnect(target)
            self._append_log(f"disconnect {target or 'all'}\n{out}")
            self.refresh_devices()
        except AdbError as exc:
            QMessageBox.critical(self, "Error disconnect", str(exc))

    # ---------------------------------------------------------------- misc
    def _show_about(self) -> None:
        QMessageBox.information(
            self,
            "Acerca de",
            "Android Control Center\n"
            "Panel local para administrar dispositivos Android propios\n"
            "mediante ADB + scrcpy, acoplado al backend de ventas.",
        )

    def _save_sales_config(self) -> None:
        self.config.sales.backend_url = self.edit_backend_url.text().strip() or DEFAULT_BACKEND_URL
        self.config.sales.farm_api_key = self.edit_farm_key.text().strip() or "farm-dev-key"
        self.config.sales.enabled = True
        serial = self.get_selected_device(warn=False)
        if serial:
            user = self.edit_tiktok_user.text().strip()
            if user:
                self.config.sales.tiktok_usernames[serial] = user
        self.config.save()
        self.farm.configure(
            self.config.sales.backend_url,
            self.config.sales.farm_api_key,
            self.config.sales.enabled,
        )
        self._append_log(f"Backend de ventas: {self.config.sales.backend_url}")

    def _remember_tiktok_user(self, text: str) -> None:
        serial = self.get_selected_device(warn=False)
        if serial:
            self.config.sales.tiktok_usernames[serial] = text.strip()

    def _on_device_selected(self, *_args) -> None:
        serial = self.get_selected_device(warn=False)
        if not serial or serial == self._selected_serial:
            return
        self._selected_serial = serial
        if not self.edit_tiktok_user.hasFocus():
            self.edit_tiktok_user.setText(self.config.sales.tiktok_usernames.get(serial, ""))
        self._show_live_for(serial)

    def _show_live_for(self, serial: str) -> None:
        live = self._farm_lives.get(serial) or {}
        if not live:
            self.lbl_live_code.setText("Sin live declarado en este dispositivo")
            self.edit_capture_url.clear()
            return
        self.lbl_live_code.setText(
            f"LIVE {live.get('public_code', '')}  ·  @{live.get('tiktok_username') or 'sin cuenta'}"
        )
        self.edit_capture_url.setText(live.get("capture_url") or "")

    def _sync_farm(self, devices: list[AdbDevice]) -> None:
        selected = self.get_selected_device(warn=False)
        payload = []
        for device in devices:
            username = self.config.sales.tiktok_usernames.get(device.serial, "")
            if selected == device.serial:
                typed = self.edit_tiktok_user.text().strip()
                if typed:
                    username = typed
            payload.append(
                {
                    "serial": device.serial,
                    "state": device.state,
                    "model": device.model,
                    "product": device.product,
                    "tiktok_username": username,
                    "scrcpy_active": self.scrcpy.is_running(device.serial),
                    "transport_id": device.transport_id,
                }
            )
        self.farm.sync_devices(payload)

    def start_live(self) -> None:
        serial = self.get_selected_device()
        if not serial:
            return
        self._save_sales_config()
        self.farm.start_live(
            serial,
            self.edit_tiktok_user.text().strip(),
            self.edit_product_sku.text().strip(),
        )
        self._append_log(f"Declarando LIVE en {serial}…")

    def stop_live(self) -> None:
        serial = self.get_selected_device()
        if not serial:
            return
        self.farm.stop_live(serial)

    def copy_capture_url(self) -> None:
        url = self.edit_capture_url.text().strip()
        if not url:
            QMessageBox.information(self, "Live", "No hay enlace para copiar. Declará un LIVE primero.")
            return
        QApplication.clipboard().setText(url)
        self.statusBar().showMessage("Enlace de WhatsApp copiado")

    def _on_farm_synced(self, data: dict) -> None:
        self._farm_lives = data.get("lives") or {}
        by_serial = {d.serial: d for d in self._devices_cache}
        for i in range(self.device_list.count()):
            item = self.device_list.item(i)
            serial = item.data(Qt.UserRole)
            device = by_serial.get(serial)
            if device:
                item.setText(self._device_item_text(device))
        selected = self.get_selected_device(warn=False)
        if selected and not self.edit_tiktok_user.hasFocus():
            self._show_live_for(selected)

    def _on_farm_live_ready(self, data: dict) -> None:
        live = data.get("live") or {}
        serial = live.get("device_serial")
        if serial:
            self._farm_lives[serial] = live
        self._append_log(
            f"LIVE {live.get('public_code')} listo. Pegá este enlace en TikTok:\n"
            f"{live.get('capture_url')}"
        )
        self.edit_capture_url.setText(live.get("capture_url") or "")
        self.lbl_live_code.setText(f"LIVE {live.get('public_code', '')}")
        if live.get("capture_url"):
            QApplication.clipboard().setText(live["capture_url"])
            self.statusBar().showMessage("LIVE declarado · enlace copiado al portapapeles")

    def _on_farm_live_stopped(self, data: dict) -> None:
        live = data.get("live") or {}
        serial = live.get("device_serial")
        if serial:
            self._farm_lives.pop(serial, None)
        self.edit_capture_url.clear()
        self.lbl_live_code.setText("Live cerrado")
        self._append_log(f"LIVE cerrado {live.get('public_code') or ''}".strip())

    def _on_backend_changed(self, url: str) -> None:
        self.config.sales.backend_url = url
        self.config.save()
        if hasattr(self, "edit_backend_url"):
            self.edit_backend_url.setText(url)
        self._append_log(
            f"No había backend local en el puerto 8000. Usando {url}. "
            "Podés cambiarlo en Live / Ventas."
        )

    def _on_farm_failed(self, message: str) -> None:
        import time

        now = time.time()
        if now - self._last_farm_fail_log < 30:
            return
        self._last_farm_fail_log = now
        self._append_log(f"Backend ventas: {message}")

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        self.refresh_timer.stop()
        self.scrcpy.stop_all()
        self.config.save()
        super().closeEvent(event)
