import os
from qt.core import (
    QCheckBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QWidget,
)
from calibre.utils.config import JSONConfig, config_dir

DEFAULT_DICT_PATH = os.path.join(config_dir, "kokoro_pronunciations.json")

prefs = JSONConfig("plugins/Kokoro Pronunciations")
prefs.defaults["dict_path"] = DEFAULT_DICT_PATH
prefs.defaults["enabled"] = False
prefs.defaults["host"] = ""
prefs.defaults["port"] = 8880
prefs.defaults["timeout"] = 15.0

class ConfigWidget(QWidget):
    def __init__(self):
        super().__init__()
        layout = QFormLayout(self)

        # Local dictionary path + Browse button
        dict_row = QHBoxLayout()
        self.dict_edit = QLineEdit(self)
        self.dict_edit.setText(prefs["dict_path"])
        self.dict_edit.setPlaceholderText(DEFAULT_DICT_PATH)
        browse_btn = QPushButton("Browse...", self)
        browse_btn.clicked.connect(self._browse_dict)
        dict_row.addWidget(self.dict_edit)
        dict_row.addWidget(browse_btn)
        layout.addRow("Local Dictionary Path:", dict_row)

        # Remote GPU server offload settings
        self.enabled_cb = QCheckBox("Enable remote GPU TTS server offload")
        self.enabled_cb.setChecked(prefs["enabled"])
        layout.addRow(self.enabled_cb)

        self.host_edit = QLineEdit(self)
        self.host_edit.setText(prefs["host"])
        self.host_edit.setPlaceholderText("e.g. 192.168.0.24 or hostname")
        layout.addRow("Remote Host / IP:", self.host_edit)

        self.port_spin = QSpinBox(self)
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(prefs["port"])
        layout.addRow("Remote Port:", self.port_spin)

        self.timeout_spin = QDoubleSpinBox(self)
        self.timeout_spin.setRange(0.5, 60.0)
        self.timeout_spin.setSingleStep(0.5)
        self.timeout_spin.setDecimals(1)
        self.timeout_spin.setSuffix(" s")
        self.timeout_spin.setValue(prefs["timeout"])
        layout.addRow("Fallback Timeout:", self.timeout_spin)

    def _browse_dict(self):
        start_dir = os.path.dirname(self.dict_edit.text().strip() or DEFAULT_DICT_PATH)
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Kokoro Pronunciations JSON",
            start_dir,
            "JSON Files (*.json);;All Files (*)",
        )
        if path:
            self.dict_edit.setText(path)

    def save_settings(self):
        prefs["dict_path"] = self.dict_edit.text().strip() or DEFAULT_DICT_PATH
        prefs["enabled"] = self.enabled_cb.isChecked()
        prefs["host"] = self.host_edit.text().strip()
        prefs["port"] = self.port_spin.value()
        prefs["timeout"] = self.timeout_spin.value()
        try:
            from calibre.utils.tts import kokoro
            kokoro.load_lexicon.cache_clear()
        except Exception:
            pass
