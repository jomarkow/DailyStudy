"""Reusable pill UI components for the calendar."""

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QSizePolicy
from PySide6.QtGui import QColor, QFontMetrics, QPainter
from PySide6.QtCore import Qt, Signal


class ElidedLabel(QLabel):
    """A QLabel subclass that automatically elides (adds '...') to text that is too long.

    This prevents layout stretching when the textual content exceeds the available widget space.
    
    Args:
        text (str, optional): The initial string to display. Defaults to "".
        parent (QWidget, optional): The parent widget. Defaults to None.
    """

    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self.setText(text)
        
        # Ignored size policy permits horizontal shrinking natively across complex layouts
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setMinimumWidth(20)

    def paintEvent(self, event):
        """Paints the text using standard elision mechanics."""
        painter = QPainter(self)
        metrics = QFontMetrics(self.font())
        elided = metrics.elidedText(self.text(), Qt.ElideRight, self.width())
        painter.drawText(self.rect(), self.alignment(), elided)


class PillWidget(QFrame):
    """A visual pill representing a subject and its preview note for a given day.

    Signals:
        clicked (str, str): Emitted when the user clicks the pill. The parameters
            provided are `subject_name` and `date_str`.
            
    Args:
        subject (str): The name of the subject.
        text (str): A preview snippet of the markdown note.
        date_str (str): The specific formatted date string.
        bg_color (str, optional): The hex color applied for the background. Defaults to "#FFFFFF".
        parent (QWidget, optional): The parent widget. Defaults to None.
    """

    clicked = Signal(str, str)

    def __init__(self, subject, text, date_str, bg_color="#FFFFFF", parent=None):
        super().__init__(parent)
        self.subject = subject
        self.text_content = text
        self.date_str = date_str
        self.bg_color = bg_color
        
        self.setCursor(Qt.PointingHandCursor)
        self.setObjectName("PillWidget")
        
        color = QColor(self.bg_color)
        yiq = ((color.red() * 299) + (color.green() * 587) + (color.blue() * 114)) / 1000
        
        # Select best contrasting text color based on the YIQ method
        self.text_color = "#000000" if yiq >= 128 else "#FFFFFF"
        self.subtext_color = "#333333" if yiq >= 128 else "#DDDDDD"
        
        dh, ds, dl, da = color.getHslF()
        hover_color = QColor.fromHslF(dh, ds, max(0, dl - 0.1), da).name()
        
        self.setStyleSheet(f"""
            PillWidget {{ background-color: transparent; }}
            #PillWidget {{ background-color: {self.bg_color}; border-radius: 6px; padding: 4px; }}
            #PillWidget:hover {{ background-color: {hover_color}; }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)
        
        lbl_subject = ElidedLabel(self.subject)
        lbl_subject.setStyleSheet(f"color: {self.text_color}; font-weight: bold; font-size: 11px;")
        layout.addWidget(lbl_subject)
        
        if self.text_content:
            lbl_text = ElidedLabel(self.text_content)
            lbl_text.setStyleSheet(f"color: {self.subtext_color}; font-size: 10px;")
            layout.addWidget(lbl_text)
            self.setToolTip(f"<b>{self.subject}</b><br>{self.text_content}")
        else:
            self.setToolTip(self.subject)
            
    def mousePressEvent(self, event):
        """Intercepts click events to emit the custom `clicked` signal.
        
        Args:
            event (QEvent): The mouse click event.
        """
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.subject, self.date_str)


class MiniPillWidget(QFrame):
    """A condensed miniature version of a PillWidget represented as a small dot.
    
    Used when multiple elements cause vertical overflow in a single day container.

    Signals:
        clicked (str, str): Emitted when the user clicks the mini pill. The parameters
            provided are `subject_name` and `date_str`.
            
    Args:
        subject (str): The name of the subject.
        text (str): A preview snippet of the markdown note.
        date_str (str): The specific formatted date string.
        bg_color (str, optional): The hex color applied for the background. Defaults to "#FFFFFF".
        parent (QWidget, optional): The parent widget. Defaults to None.
    """

    clicked = Signal(str, str)

    def __init__(self, subject, text, date_str, bg_color="#FFFFFF", parent=None):
        super().__init__(parent)
        self.subject = subject
        self.text_content = text
        self.date_str = date_str
        self.bg_color = bg_color
        
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(14, 14)
        
        color = QColor(self.bg_color)
        dh, ds, dl, da = color.getHslF()
        hover_color = QColor.fromHslF(dh, ds, max(0, dl - 0.1), da).name()
        
        self.setObjectName("MiniPillWidget")
        self.setStyleSheet(f"""
            MiniPillWidget {{ background-color: transparent; }}
            #MiniPillWidget {{
                background-color: {self.bg_color};
                border-radius: 7px;
            }}
            #MiniPillWidget:hover {{
                background-color: {hover_color};
                border: 1px solid #FFFFFF;
            }}
        """)
        
        if self.text_content:
            self.setToolTip(f"<b>{self.subject}</b><br>{self.text_content}")
        else:
            self.setToolTip(self.subject)
            
    def mousePressEvent(self, event):
        """Intercepts click events to emit the custom `clicked` signal.
        
        Args:
            event (QEvent): The mouse click event.
        """
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.subject, self.date_str)
