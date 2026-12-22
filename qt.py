"""Production uses PySide6. A Qt 5 fallback supports local source previews only."""
try:
    from PySide6.QtCore import Qt, QPointF, QRectF, QSize, QThread, Signal, QTimer, QUrl
    from PySide6.QtGui import (QColor, QPen, QPainter, QPainterPath, QLinearGradient,
                              QRadialGradient, QPixmap, QImage, QFont, QIcon, QDesktopServices)
    from PySide6.QtWidgets import (QApplication,QDialog,QWidget,QLabel,QLineEdit,QPushButton,QVBoxLayout,
                                  QHBoxLayout,QListWidget,QListWidgetItem,QFrame,QMessageBox,
                                  QStackedWidget,QSizePolicy,QFileDialog,QAbstractItemView)
except ImportError:
    from PyQt5.QtCore import Qt, QPointF, QRectF, QSize, QThread, pyqtSignal as Signal, QTimer, QUrl
    from PyQt5.QtGui import (QColor, QPen, QPainter, QPainterPath, QLinearGradient,
                             QRadialGradient, QPixmap, QImage, QFont, QIcon, QDesktopServices)
    from PyQt5.QtWidgets import (QApplication,QDialog,QWidget,QLabel,QLineEdit,QPushButton,QVBoxLayout,
                                 QHBoxLayout,QListWidget,QListWidgetItem,QFrame,QMessageBox,
                                 QStackedWidget,QSizePolicy,QFileDialog,QAbstractItemView)
