from datetime import datetime
from PyQt6.QtCore import pyqtSignal, QObject

class LogSignal(QObject):
    """Сигнали за нишково-безопасен лог."""
    log_signal = pyqtSignal(str)
    stats_signal = pyqtSignal(int, int, int, int)
    status_signal = pyqtSignal(str, bool)

class CallbackAdapter:
    """Адаптер за UI сигнали към SimulationEngine."""
    def __init__(self, signals):
        self.signals = signals
        
    def log(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        log_entry = f"[{timestamp}] {message}"
        self.signals.log_signal.emit(log_entry)
        
    def update_stats(self, total, dropped, delayed, corrupted):
        self.signals.stats_signal.emit(total, dropped, delayed, corrupted)
        
    def set_status(self, status, is_running):
        self.signals.status_signal.emit(status, is_running)
