from PyQt6.QtWidgets import QApplication
from qfluentwidgets import FluentWindow, FluentIcon
from .simulator import NetworkAnomalySimulator

class MainWindow(FluentWindow):
    """Главен прозорец на приложението."""
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("Мрежов Симулатор на Аномалии v1.0")
        self.resize(1150, 780)
        
        # Създаване на основния интерфейс
        self.simulator = NetworkAnomalySimulator(self)
        
        # Добавяне към навигацията
        self.addSubInterface(
            self.simulator,
            FluentIcon.WIFI,
            "Симулатор"
        )
        
        # Центриране на прозореца
        screen = QApplication.primaryScreen().geometry()
        x = (screen.width() - self.width()) // 2
        y = (screen.height() - self.height()) // 2
        self.move(x, y)
