from PyQt6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QGridLayout, QSizePolicy
)
from PyQt6.QtCore import Qt
from qfluentwidgets import (
    SubtitleLabel, BodyLabel, CaptionLabel, LineEdit, ComboBox, 
    Slider, SpinBox, PushButton, PrimaryPushButton, SimpleCardWidget, 
    PlainTextEdit, FluentIcon
)
from network import interfaces

class ConfigCard(SimpleCardWidget):
    """Карта за мрежови настройки."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("configCard")
        
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(12, 12, 12, 12)
        
        # Заглавие и шаблони
        header_layout = QHBoxLayout()
        title = SubtitleLabel("Конфигурация")
        header_layout.addWidget(title)
        header_layout.addStretch()
        
        self.preset_combo = ComboBox()
        self.preset_combo.addItems(["По подразбиране (Всички)", "Web (80, 443)", "Ping (ICMP)", "Локален тест (Loopback)"])
        self.preset_combo.setPlaceholderText("Бързи настройки")
        header_layout.addWidget(self.preset_combo)
        
        layout.addLayout(header_layout)
        
        # Основни настройки
        grid = QGridLayout()
        grid.setSpacing(12)
        
        # Интерфейс
        grid.addWidget(BodyLabel("Мрежов интерфейс:"), 0, 0)
        self.interface_combo = ComboBox()
        self.interface_combo.addItems(["Всички интерфейси"])
        grid.addWidget(self.interface_combo, 0, 1)
        
        # IP филтър
        grid.addWidget(BodyLabel("IP адрес:"), 1, 0)
        self.ip_filter_edit = LineEdit()
        self.ip_filter_edit.setPlaceholderText("напр. 192.168.1.100")
        self.ip_filter_edit.setClearButtonEnabled(True)
        grid.addWidget(self.ip_filter_edit, 1, 1)
        
        # Порт филтър
        grid.addWidget(BodyLabel("Порт:"), 2, 0)
        self.port_edit = LineEdit()
        self.port_edit.setPlaceholderText("напр. 80, 443")
        self.port_edit.setClearButtonEnabled(True)
        grid.addWidget(self.port_edit, 2, 1)
        
        # Протокол
        grid.addWidget(BodyLabel("Протокол:"), 3, 0)
        self.protocol_combo = ComboBox()
        self.protocol_combo.addItems(["Всички", "TCP", "UDP", "ICMP"])
        grid.addWidget(self.protocol_combo, 3, 1)

        # Посока
        grid.addWidget(BodyLabel("Посока:"), 4, 0)
        self.direction_combo = ComboBox()
        self.direction_combo.addItems(["Всички (In/Out)", "Входящ (Inbound)", "Изходящ (Outbound)"])
        grid.addWidget(self.direction_combo, 4, 1)
        
        layout.addLayout(grid)
        
        # IP адреси на интерфейсите
        self.refresh_interfaces()
        self.interface_combo.currentIndexChanged.connect(self._on_interface_changed)
        self.preset_combo.currentIndexChanged.connect(self._apply_preset)

    def _on_interface_changed(self, index):
        """Обновява IP според интерфейса."""
        if index == 0:
            self.ip_filter_edit.clear()
        else:
            if_idx = self.interface_combo.currentData()
            ip = self.interface_ips.get(if_idx, "")
            self.ip_filter_edit.setText(ip)

    def refresh_interfaces(self):
        """Зарежда мрежовите интерфейси."""
        self.interface_ips, interface_list = interfaces.get_interfaces_data()
        
        for item in interface_list:
            name = item.get("Name", "Unknown")
            idx = item.get("ifIndex", 0)
            self.interface_combo.addItem(f"{name} (ID: {idx})")
            last_idx = self.interface_combo.count() - 1
            self.interface_combo.setItemData(last_idx, idx)

    def _apply_preset(self, index):
        if index == 1: # Web
            self.port_edit.setText("80, 443")
            self.protocol_combo.setCurrentText("TCP")
        elif index == 2: # Ping
            self.protocol_combo.setCurrentText("ICMP")
            self.port_edit.clear()
        else: # Default
            self.port_edit.clear()
            self.ip_filter_edit.clear()
            self.protocol_combo.setCurrentIndex(0)
            self.direction_combo.setCurrentIndex(0)


class AnomalyCard(SimpleCardWidget):
    """Настройки за симулация на аномалии."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("anomalyCard")
        
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(12, 12, 12, 12)
        
        # Заглавие
        title = SubtitleLabel("Симулация на аномалии")
        layout.addWidget(title)
        
        # Решетка за настройки
        grid = QGridLayout()
        grid.setSpacing(12)
        
        # Загуба на пакети
        grid.addWidget(BodyLabel("Загуба на пакети (%):"), 0, 0)
        
        loss_layout = QHBoxLayout()
        self.packet_loss_slider = Slider(Qt.Orientation.Horizontal)
        self.packet_loss_slider.setRange(0, 100)
        self.packet_loss_slider.setValue(0)
        self.packet_loss_slider.setFixedWidth(250)
        
        self.loss_label = BodyLabel("0%")
        self.loss_label.setFixedWidth(50)
        self.packet_loss_slider.valueChanged.connect(
            lambda v: self.loss_label.setText(f"{v}%")
        )
        
        loss_layout.addWidget(self.packet_loss_slider)
        loss_layout.addWidget(self.loss_label)
        loss_layout.addStretch()
        grid.addLayout(loss_layout, 0, 1)
        
        # Закъснение
        grid.addWidget(BodyLabel("Закъснение (ms):"), 1, 0)
        self.latency_spin = SpinBox()
        self.latency_spin.setRange(0, 10000)
        self.latency_spin.setValue(0)
        self.latency_spin.setFixedWidth(150)
        grid.addWidget(self.latency_spin, 1, 1)
        
        # Jitter
        grid.addWidget(BodyLabel("Jitter (±ms):"), 2, 0)
        self.jitter_spin = SpinBox()
        self.jitter_spin.setRange(0, 5000)
        self.jitter_spin.setValue(0)
        self.jitter_spin.setFixedWidth(150)
        grid.addWidget(self.jitter_spin, 2, 1)
        
        hint3 = CaptionLabel("Вариация около базовото закъснение")
        hint3.setStyleSheet("color: gray;")
        grid.addWidget(hint3, 3, 1)

        # Повреда на данни
        grid.addWidget(BodyLabel("Повреда на данни (%):"), 4, 0)
        
        corruption_layout = QHBoxLayout()
        self.corruption_slider = Slider(Qt.Orientation.Horizontal)
        self.corruption_slider.setRange(0, 100)
        self.corruption_slider.setValue(0)
        self.corruption_slider.setFixedWidth(250)
        
        self.corruption_label = BodyLabel("0%")
        self.corruption_label.setFixedWidth(50)
        self.corruption_slider.valueChanged.connect(
            lambda v: self.corruption_label.setText(f"{v}%")
        )
        
        corruption_layout.addWidget(self.corruption_slider)
        corruption_layout.addWidget(self.corruption_label)
        corruption_layout.addStretch()
        grid.addLayout(corruption_layout, 4, 1)
        
        layout.addLayout(grid)


class ControlCard(SimpleCardWidget):
    """Бутони за управление."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("controlCard")
        
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(12, 12, 12, 12)
        
        # Заглавие
        title = SubtitleLabel("Управление")
        layout.addWidget(title)
        
        # Бутони за управление
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(16)
        
        self.start_btn = PrimaryPushButton(FluentIcon.PLAY, "СТАРТИРАНЕ")
        self.start_btn.setFixedWidth(180)
        self.start_btn.setFixedHeight(40)
        
        self.stop_btn = PushButton(FluentIcon.PAUSE, "СПИРАНЕ")
        self.stop_btn.setFixedWidth(180)
        self.stop_btn.setFixedHeight(40)
        self.stop_btn.setEnabled(False)
        
        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.stop_btn)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
        # Статус
        status_layout = QHBoxLayout()
        status_layout.addWidget(BodyLabel("Статус:"))
        self.status_label = BodyLabel("Готово")
        self.status_label.setStyleSheet("font-weight: bold;")
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()
        layout.addLayout(status_layout)


class LogCard(SimpleCardWidget):
    """Журнал на събитията."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("logCard")
        
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(12, 12, 12, 12)
        
        # Заглавие и бутони за лога
        header_layout = QHBoxLayout()
        title = SubtitleLabel("Журнал на събитията")
        header_layout.addWidget(title)
        header_layout.addStretch()
        
        self.clear_btn = PushButton(FluentIcon.DELETE, "Изчисти")
        self.clear_btn.setFixedWidth(100)
        header_layout.addWidget(self.clear_btn)

        self.export_btn = PushButton(FluentIcon.DOWNLOAD, "Експорт")
        self.export_btn.setFixedWidth(100)
        header_layout.addWidget(self.export_btn)
        
        layout.addLayout(header_layout)
        
        # Текстово поле за лог
        self.log_text = PlainTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMinimumHeight(200)
        self.log_text.setStyleSheet("""
            PlainTextEdit {
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
            }
        """)
        layout.addWidget(self.log_text)


class StatsCard(SimpleCardWidget):
    """Статистика."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("statsCard")
        
        layout = QHBoxLayout(self)
        layout.setSpacing(30)
        layout.setContentsMargins(15, 12, 15, 12)
        
        # Променливи за статистика
        self.total_label = BodyLabel("Общо пакети: 0")
        self.dropped_label = BodyLabel("Изпуснати: 0")
        self.delayed_label = BodyLabel("Забавени: 0")
        self.corrupted_label = BodyLabel("Повредени: 0")
        
        self.reset_btn = PushButton(FluentIcon.SYNC, "Нулиране")
        
        layout.addWidget(self.total_label)
        layout.addWidget(self.dropped_label)
        layout.addWidget(self.delayed_label)
        layout.addWidget(self.corrupted_label)
        layout.addStretch()
        layout.addWidget(self.reset_btn)
