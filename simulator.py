import os
import json
import ctypes
from datetime import datetime
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QFrame, QSizePolicy, QFileDialog
from PyQt6.QtCore import Qt
from qfluentwidgets import (
    TitleLabel, FluentIcon, InfoBar, InfoBarPosition
)
from network import engine
from .signals import LogSignal, CallbackAdapter
from .components import ConfigCard, AnomalyCard, ControlCard, LogCard, StatsCard

class NetworkAnomalySimulator(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("networkAnomalySimulator")
        
        # UI Сигнали
        self.signals = LogSignal()
        self.signals.log_signal.connect(self._append_log)
        self.signals.stats_signal.connect(self._update_stats_ui)
        self.signals.status_signal.connect(self._update_status_ui)
        
        # Памет за лог записи
        self.log_entries = []
        
        # Файл за настройки
        self.config_file = "config.json"
        
        # Симулационен двигател
        self.engine = engine.SimulationEngine(CallbackAdapter(self.signals))
        
        self.setup_ui()
        self.load_settings()
        self.check_admin_rights()
        
        # Първоначален лог запис
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        msg = f"[{timestamp}] Приложението стартирано: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        self._append_log(msg)
    
    def setup_ui(self):
        """Изгражда потребителския интерфейс."""
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(12)
        main_layout.setContentsMargins(20, 15, 20, 15)
        
        # Заглавие
        title = TitleLabel("Симулатор на Мрежови Аномалии")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title)
        
        # Основно съдържание (две колони)
        content_frame = QFrame()
        content_frame.setStyleSheet("background: transparent;")
        h_layout = QHBoxLayout(content_frame)
        h_layout.setSpacing(12)
        h_layout.setContentsMargins(0, 0, 0, 0)
        
        # Лява колона
        left_column = QVBoxLayout()
        left_column.setSpacing(12)
        
        # Карта за конфигурация
        self.config_card = ConfigCard()
        left_column.addWidget(self.config_card)
        
        # Карта за аномалии
        self.anomaly_card = AnomalyCard()
        left_column.addWidget(self.anomaly_card)
        
        # Карта за управление
        self.control_card = ControlCard()
        left_column.addWidget(self.control_card)
        
        # Дясна колона - Лог
        right_column = QVBoxLayout()
        right_column.setSpacing(12)
        
        self.log_card = LogCard()
        self.log_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        right_column.addWidget(self.log_card)
        
        h_layout.addLayout(left_column, 4)
        h_layout.addLayout(right_column, 6)
        
        main_layout.addWidget(content_frame, 1)
        
        # Статистика най-отдолу
        self.stats_card = StatsCard()
        main_layout.addWidget(self.stats_card)
        
        # Свързване на сигнали
        self.control_card.start_btn.clicked.connect(self.start_simulation)
        self.control_card.stop_btn.clicked.connect(self.stop_simulation)
        self.stats_card.reset_btn.clicked.connect(self.reset_stats)
        self.log_card.clear_btn.clicked.connect(self.clear_log)
        self.log_card.export_btn.clicked.connect(self.export_log)
    
    def check_admin_rights(self):
        """Проверява за администраторски права."""
        try:
            is_admin = os.getuid() == 0
        except AttributeError:
            is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
        
        if not is_admin:
            InfoBar.warning(
                title="Няма администраторски права",
                content="Приложението изисква администраторски права за прихващане на мрежов трафик!\n"
                        "Моля, стартирайте отново като Администратор.",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=8000,
                parent=self
            )
    
    def _append_log(self, text):
        """Добавя текст към лога (в основната нишка)."""
        self.log_card.log_text.appendPlainText(text)
        # Записваме и в паметта
        if text not in self.log_entries:
            self.log_entries.append(text)
    
    def _update_stats_ui(self, total, dropped, delayed, corrupted):
        """Обновяване на статистиката в UI."""
        self.stats_card.total_label.setText(f"Общо пакети: {total}")
        self.stats_card.dropped_label.setText(f"Изпуснати: {dropped}")
        self.stats_card.delayed_label.setText(f"Забавени: {delayed}")
        self.stats_card.corrupted_label.setText(f"Повредени: {corrupted}")
    
    def _update_status_ui(self, status, is_running):
        """Обновяване на статуса и бутоните."""
        self.control_card.status_label.setText(status)
        self.control_card.start_btn.setEnabled(not is_running)
        self.control_card.stop_btn.setEnabled(is_running)
    
    def reset_stats(self):
        """Нулиране на статистиката."""
        self.engine.reset_stats()
    
    def clear_log(self):
        """Изчистване на лога."""
        self.log_card.log_text.clear()
        self.log_entries.clear()
        
        # Нов запис след изчистване
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        msg = f"[{timestamp}] Журналът е изчистен."
        self._append_log(msg)

    def export_log(self):
        """Експорт на лога във файл."""
        if not self.log_entries:
            InfoBar.warning(
                title="Празен журнал",
                content="Няма събития за експортиране.",
                orient=Qt.Orientation.Horizontal,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Запазване на журнала",
            f"network_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            "Text Files (*.txt);;All Files (*)"
        )
        
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write("\n".join(self.log_entries))
                
                InfoBar.success(
                    title="Успешен експорт",
                    content=f"Журналът е записан в:\n{file_path}",
                    orient=Qt.Orientation.Horizontal,
                    position=InfoBarPosition.TOP,
                    duration=5000,
                    parent=self
                )
            except Exception as e:
                InfoBar.error(
                    title="Грешка при експорт",
                    content=str(e),
                    orient=Qt.Orientation.Horizontal,
                    position=InfoBarPosition.TOP,
                    duration=5000,
                    parent=self
                )

    def build_filter_string(self):
        """Създава WinDivert филтър от настройките."""
        conditions = []
        
        # 1. Филтър по интерфейс
        if self.config_card.interface_combo.currentIndex() > 0:
            if_idx = self.config_card.interface_combo.currentData()
            conditions.append(f"ifIdx == {if_idx}")

        # 2. Филтър по посока
        direction = self.config_card.direction_combo.currentText()
        if direction == "Входящ (Inbound)":
            conditions.append("inbound")
        elif direction == "Изходящ (Outbound)":
            conditions.append("outbound")
        
        # 3. Протокол и Портове (WinDivert синтаксис)
        protocol = self.config_card.protocol_combo.currentText()
        port_text = self.config_card.port_edit.text().strip()
        ports = [p.strip() for p in port_text.split(',') if p.strip().isdigit()]

        if ports:
            port_conditions = []
            if protocol in ["Всички", "TCP"]:
                tcp_ports = " or ".join([f"tcp.SrcPort == {p} or tcp.DstPort == {p}" for p in ports])
                port_conditions.append(f"(tcp and ({tcp_ports}))")
            
            if protocol in ["Всички", "UDP"]:
                udp_ports = " or ".join([f"udp.SrcPort == {p} or udp.DstPort == {p}" for p in ports])
                port_conditions.append(f"(udp and ({udp_ports}))")
            
            if port_conditions:
                conditions.append(f"({' or '.join(port_conditions)})")
        else:
            if protocol == "TCP":
                conditions.append("tcp")
            elif protocol == "UDP":
                conditions.append("udp")
            elif protocol == "ICMP":
                conditions.append("icmp")
        
        if conditions:
            return " and ".join(conditions)
        return "true"

    def get_current_config(self):
        """Връща речник с текущите настройки."""
        return {
            "packet_loss": self.anomaly_card.packet_loss_slider.value(),
            "latency": self.anomaly_card.latency_spin.value(),
            "jitter": self.anomaly_card.jitter_spin.value(),
            "corruption": self.anomaly_card.corruption_slider.value(),
            "ip_filter": self.config_card.ip_filter_edit.text().strip()
        }

    def start_simulation(self):
        """Стартиране на симулацията."""
        filter_str = self.build_filter_string()
        self.engine.start(
            filter_str, 
            self.get_current_config,
            self.config_card.interface_combo.currentText()
        )
        
        InfoBar.success(
            title="Стартирано",
            content="Симулацията е активна",
            orient=Qt.Orientation.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP,
            duration=3000,
            parent=self
        )
    
    def stop_simulation(self):
        """Спиране на симулацията."""
        self.engine.stop()
        self.save_settings()
        
        InfoBar.info(
            title="Спряно",
            content="Симулацията е спряна",
            orient=Qt.Orientation.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP,
            duration=3000,
            parent=self
        )

    def save_settings(self):
        """Запис на настройките във файл."""
        settings = self.get_current_config()
        settings["port"] = self.config_card.port_edit.text()
        settings["protocol"] = self.config_card.protocol_combo.currentText()
        settings["direction"] = self.config_card.direction_combo.currentText()
        settings["interface"] = self.config_card.interface_combo.currentText()
        
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=4)
        except Exception:
            pass

    def load_settings(self):
        """Зареждане на настройките от файл."""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, "r", encoding="utf-8") as f:
                    settings = json.load(f)
                
                self.config_card.ip_filter_edit.setText(settings.get("ip_filter", settings.get("ip", "")))
                self.config_card.port_edit.setText(settings.get("port", ""))
                self.config_card.protocol_combo.setCurrentText(settings.get("protocol", "Всички"))
                self.config_card.direction_combo.setCurrentText(settings.get("direction", "Всички (In/Out)"))
                self.config_card.interface_combo.setCurrentText(settings.get("interface", "Всички интерфейси"))
                
                self.anomaly_card.packet_loss_slider.setValue(settings.get("packet_loss", 0))
                self.anomaly_card.latency_spin.setValue(settings.get("latency", 0))
                self.anomaly_card.jitter_spin.setValue(settings.get("jitter", 0))
                self.anomaly_card.corruption_slider.setValue(settings.get("corruption", 0))
        except Exception:
            pass
