import json
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QFileDialog,
)

from adb_tools import run_command


class FlashDeckWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FlashDeck")
        self.setMinimumSize(1100, 700)
        self._build_layout()
        self._load_rom_database()

    def _build_layout(self):
        main_layout = QHBoxLayout(self)
        main_layout.setSpacing(16)

        device_panel = self._build_device_panel()
        action_panel = self._build_action_panel()

        main_layout.addWidget(device_panel, 1)
        main_layout.addWidget(action_panel, 2)

    def _build_device_panel(self) -> QFrame:
        panel = QFrame()
        panel.setFrameShape(QFrame.Shape.StyledPanel)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setSpacing(12)

        header = QLabel("Device Panel")
        header.setStyleSheet("font-size: 18px; font-weight: bold;")
        panel_layout.addWidget(header)

        self.device_status_label = QLabel("Connect device to see details.")
        self.device_status_label.setWordWrap(True)
        self.device_status_label.setStyleSheet("color: #888;")
        panel_layout.addWidget(self.device_status_label)

        info_group = QGroupBox("Device Information")
        info_layout = QFormLayout(info_group)
        self.device_model_label = QLabel("-")
        self.device_codename_label = QLabel("-")
        self.android_version_label = QLabel("-")
        self.bootloader_status_label = QLabel("-")
        self.connection_status_label = QLabel("Disconnected")

        info_layout.addRow("Device Model:", self.device_model_label)
        info_layout.addRow("Device Codename:", self.device_codename_label)
        info_layout.addRow("Android Version:", self.android_version_label)
        info_layout.addRow("Bootloader Status:", self.bootloader_status_label)
        info_layout.addRow("Connection Status:", self.connection_status_label)
        panel_layout.addWidget(info_group)

        button_group = QGroupBox("Device Actions")
        button_layout = QVBoxLayout(button_group)
        self.detect_button = QPushButton("Detect Device")
        self.detect_button.clicked.connect(self.confirm_device_detection)
        self.reboot_bootloader_button = QPushButton("Reboot to Bootloader")
        self.reboot_bootloader_button.clicked.connect(
            lambda: self.confirm_and_run("adb reboot bootloader")
        )
        self.reboot_recovery_button = QPushButton("Reboot to Recovery")
        self.reboot_recovery_button.clicked.connect(
            lambda: self.confirm_and_run("adb reboot recovery")
        )
        self.reboot_fastbootd_button = QPushButton("Reboot to Fastbootd")
        self.reboot_fastbootd_button.clicked.connect(
            lambda: self.confirm_and_run("adb reboot fastboot")
        )

        button_layout.addWidget(self.detect_button)
        button_layout.addWidget(self.reboot_bootloader_button)
        button_layout.addWidget(self.reboot_recovery_button)
        button_layout.addWidget(self.reboot_fastbootd_button)
        panel_layout.addWidget(button_group)
        panel_layout.addStretch()
        return panel

    def _build_action_panel(self) -> QFrame:
        panel = QFrame()
        panel.setFrameShape(QFrame.Shape.StyledPanel)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setSpacing(14)

        header = QLabel("Action Panel")
        header.setStyleSheet("font-size: 18px; font-weight: bold;")
        panel_layout.addWidget(header)

        panel_layout.addWidget(self._build_rom_viewer())
        panel_layout.addWidget(self._build_flash_builder())
        panel_layout.addWidget(self._build_ai_placeholder())
        panel_layout.addStretch()
        return panel

    def _build_rom_viewer(self) -> QGroupBox:
        group = QGroupBox("ROM Database Viewer")
        layout = QVBoxLayout(group)

        self.rom_list = QListWidget()
        self.rom_list.setMinimumHeight(220)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(self.rom_list)

        layout.addWidget(scroll_area)
        return group

    def _build_flash_builder(self) -> QGroupBox:
        group = QGroupBox("Flash Command Builder")
        layout = QVBoxLayout(group)

        file_layout = QHBoxLayout()
        self.file_path_input = QLineEdit()
        self.file_path_input.setPlaceholderText("Select image or zip")
        browse_button = QPushButton("Browse")
        browse_button.clicked.connect(self.select_file)
        file_layout.addWidget(self.file_path_input)
        file_layout.addWidget(browse_button)

        partition_layout = QHBoxLayout()
        self.partition_combo = QComboBox()
        self.partition_combo.addItems(
            [
                "boot",
                "system",
                "vendor",
                "product",
                "recovery",
                "dtbo",
                "vbmeta",
            ]
        )
        partition_layout.addWidget(QLabel("Partition:"))
        partition_layout.addWidget(self.partition_combo)

        self.command_preview = QTextEdit()
        self.command_preview.setReadOnly(True)
        self.command_preview.setFixedHeight(80)

        build_button = QPushButton("Build Command")
        build_button.clicked.connect(self.build_command)
        run_button = QPushButton("Confirm & Run")
        run_button.clicked.connect(self.run_flash_command)

        layout.addLayout(file_layout)
        layout.addLayout(partition_layout)
        layout.addWidget(QLabel("Command Preview:"))
        layout.addWidget(self.command_preview)
        layout.addWidget(build_button)
        layout.addWidget(run_button)
        return group

    def _build_ai_placeholder(self) -> QGroupBox:
        group = QGroupBox("AI Assistant Panel (Placeholder)")
        layout = QVBoxLayout(group)
        self.ai_message = QTextEdit()
        self.ai_message.setReadOnly(True)
        self.ai_message.setText(
            "Safety Notice:\n"
            "- FlashDeck never auto-flashes or runs commands without confirmation.\n"
            "- Always verify firmware compatibility and backup your data.\n\n"
            "System Message:\n"
            "This panel will host guided explanations and warnings in a future release."
        )
        layout.addWidget(self.ai_message)
        return group

    def _load_rom_database(self):
        rom_path = Path(__file__).parent / "rom_database.json"
        if not rom_path.exists():
            self.rom_list.addItem("ROM database not found.")
            return
        try:
            data = json.loads(rom_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            self.rom_list.addItem("ROM database is invalid.")
            return

        for entry in data.get("roms", []):
            name = entry.get("name", "Unknown ROM")
            version = entry.get("android_version", "N/A")
            source = entry.get("official_source", "Unknown")
            firmware = entry.get("required_firmware", "Unknown")
            notes = entry.get("stability_notes", "")
            text = (
                f"{name} | Android {version}\n"
                f"Source: {source}\n"
                f"Firmware: {firmware}\n"
                f"Notes: {notes}"
            )
            item = QListWidgetItem(text)
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            self.rom_list.addItem(item)

    def select_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select image or zip", "", "Images or ZIP (*.img *.zip);;All Files (*)"
        )
        if file_path:
            self.file_path_input.setText(file_path)

    def build_command(self):
        file_path = self.file_path_input.text().strip()
        partition = self.partition_combo.currentText()
        if not file_path:
            self.command_preview.setText("Select a file to build the command.")
            return
        command = f"fastboot flash {partition} \"{file_path}\""
        self.command_preview.setText(command)

    def run_flash_command(self):
        command = self.command_preview.toPlainText().strip()
        if not command:
            QMessageBox.warning(self, "Missing Command", "Build a command first.")
            return
        self.confirm_and_run(command)

    def confirm_and_run(self, command: str):
        warning = (
            "This command will be executed on your device.\n"
            "Double-check it before proceeding."
        )
        if any(keyword in command for keyword in ["erase", "format", "flash"]):
            warning += "\n\nWarning: This command may modify or erase partitions."
        result = QMessageBox.question(
            self,
            "Confirm Command",
            f"Command Preview:\n{command}\n\n{warning}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if result == QMessageBox.StandardButton.Yes:
            output = run_command(command)
            QMessageBox.information(
                self,
                "Command Output",
                output.output or "Command completed with no output.",
            )

    def confirm_device_detection(self):
        commands = [
            "adb devices",
            "adb shell getprop ro.product.model",
            "adb shell getprop ro.product.device",
            "adb shell getprop ro.build.version.release",
            "fastboot getvar unlocked",
        ]
        warning = (
            "Device detection runs read-only ADB and Fastboot commands.\n"
            "Make sure your device is connected and authorized."
        )
        result = QMessageBox.question(
            self,
            "Confirm Device Detection",
            "Commands to run:\n" + "\n".join(commands) + f"\n\n{warning}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if result == QMessageBox.StandardButton.Yes:
            self.handle_detect_device()

    def handle_detect_device(self):
        devices_result = run_command("adb devices")
        if "\tdevice" not in devices_result.output:
            self._set_disconnected_state()
            return

        model = run_command("adb shell getprop ro.product.model").output
        codename = run_command("adb shell getprop ro.product.device").output
        android_version = run_command("adb shell getprop ro.build.version.release").output
        bootloader_status = run_command("fastboot getvar unlocked").output

        unlocked_value = "Unknown"
        for line in bootloader_status.splitlines():
            if "unlocked" in line:
                unlocked_value = line.split(":")[-1].strip()
                break

        self.device_model_label.setText(model or "Unknown")
        self.device_codename_label.setText(codename or "Unknown")
        self.android_version_label.setText(android_version or "Unknown")
        if unlocked_value.lower() == "yes":
            boot_status = "Unlocked"
        elif unlocked_value.lower() == "no":
            boot_status = "Locked"
        else:
            boot_status = "Unknown"
        self.bootloader_status_label.setText(boot_status)
        self.connection_status_label.setText("Connected")
        self.device_status_label.setText("Device detected and ready.")
        self.device_status_label.setStyleSheet("color: #4caf50;")

    def _set_disconnected_state(self):
        self.device_model_label.setText("-")
        self.device_codename_label.setText("-")
        self.android_version_label.setText("-")
        self.bootloader_status_label.setText("-")
        self.connection_status_label.setText("Disconnected")
        self.device_status_label.setText("Connect device to see details.")
        self.device_status_label.setStyleSheet("color: #888;")
