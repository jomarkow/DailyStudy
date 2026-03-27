"""Markdown editor and viewer component."""

import os
import re
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QStackedWidget, QTextEdit, QTextBrowser, QMessageBox
)
from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtCore import Qt, Signal, QEvent


class ObsidianCloneEditor(QWidget):
    """A dual-mode editor simulating Obsidian, allowing both Markdown writing and preview reading.

    Signals:
        back_requested: Emitted when the user attempts to return to the calendar view.
        jump_to_date_requested (str): Emitted with the date string when a date is clicked on the viewer.
        toggle_sidebar_requested: Emitted to toggle the main sidebar visibility.
        
    Args:
        file_path (str): The absolute path to the Markdown file being edited.
        parent (QWidget, optional): Parent widget.
    """
    
    back_requested = Signal()
    jump_to_date_requested = Signal(str)
    toggle_sidebar_requested = Signal()

    def __init__(self, file_path, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.init_ui()
        self.load_file()

        self.viewer.viewport().installEventFilter(self)
        self.editor.viewport().installEventFilter(self)

    def eventFilter(self, obj, event):
        """Intercepts mouse clicks to detect embedded date patterns (dd/MM/yy).
        
        This overrides default click behaviors to execute date-jumping logic.
        
        Args:
            obj (QObject): The object that received the event.
            event (QEvent): The event itself.
            
        Returns:
            bool: True if the event was handled intercepting standard behavior, False otherwise.
        """
        if event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
            if obj == self.viewer.viewport() or obj == self.editor.viewport():
                if obj == self.editor.viewport() and event.modifiers() != Qt.ControlModifier:
                    return super().eventFilter(obj, event)
                
                widget = self.viewer if obj == self.viewer.viewport() else self.editor
                cursor = widget.cursorForPosition(event.pos())
                block = cursor.block()
                text = block.text()
                pos_in_block = cursor.positionInBlock()
                
                date_pattern = re.compile(r'\b\d{2}/\d{2}/\d{2}\b')
                for match in date_pattern.finditer(text):
                    if match.start() <= pos_in_block <= match.end():
                        self.jump_to_date_requested.emit(match.group())
                        return True
                        
        return super().eventFilter(obj, event)

    def scroll_to_text(self, text):
        """Finds and scrolls the editor and viewer to the given text.
        
        Args:
            text (str): The text target to search.
        """
        self.editor.moveCursor(QTextCursor.Start)
        self.editor.find(text)
        self.viewer.moveCursor(QTextCursor.Start)
        self.viewer.find(text)

    def init_ui(self):
        """Initializes all the user interface layouts and widgets for the editor."""
        self.setStyleSheet(
            """
            QWidget { background-color: #1e1e1e; color: #d4d4d4; font-family: 'Segoe UI', Arial, sans-serif; }
            QPushButton { background-color: #2d2d2d; border: 1px solid #3e3e42; border-radius: 4px; padding: 6px 12px; }
            QPushButton:hover { background-color: #3e3e42; }
            QTextEdit, QTextBrowser { background-color: #1e1e1e; border: none; padding: 20px; selection-background-color: #264f78; }
            QScrollBar:vertical { border: none; background: #121212; width: 10px; margin: 0px 0px 0px 0px; }
            QScrollBar::handle:vertical { background: #3A3A3A; min-height: 30px; border-radius: 5px; }
            QScrollBar::handle:vertical:hover { background: #555555; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { border: none; background: none; height: 0px; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
        """
        )

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # TODO: Optimize top bar hierarchy into a distinct custom widget to improve reuse potential.
        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(10, 10, 10, 0)
        
        self.btn_toggle_sidebar = QPushButton("<")
        self.btn_toggle_sidebar.setFixedSize(40, 40)
        self.btn_toggle_sidebar.setCursor(Qt.PointingHandCursor)
        self.btn_toggle_sidebar.setStyleSheet(
            "QPushButton { background-color: #1E1E1E; color: #FFFFFF; font-size: 18px; border-radius: 8px; border: 1px solid #3A3A3A; }"
            "QPushButton:hover { background-color: #2E2E2E; }"
        )

        self.btn_back = QPushButton("Regresar al Calendario")
        self.btn_back.setCursor(Qt.PointingHandCursor)
        self.btn_back.setFixedHeight(40)
        
        self.btn_help = QPushButton("?")
        self.btn_help.setFixedSize(40, 40)
        self.btn_help.setCursor(Qt.PointingHandCursor)
        self.btn_help.clicked.connect(self.show_markdown_help)
        
        self.btn_toggle_view = QPushButton("Switch to Reading View")
        self.btn_toggle_view.setCursor(Qt.PointingHandCursor)
        self.btn_toggle_view.setFixedHeight(40)

        top_bar.addWidget(self.btn_toggle_sidebar)
        top_bar.addWidget(self.btn_back)
        top_bar.addStretch()
        top_bar.addWidget(self.btn_help)
        top_bar.addWidget(self.btn_toggle_view)

        self.editor_stack = QStackedWidget()
        self.editor = QTextEdit()
        self.editor.setFont(QFont("Consolas", 11))
        self.editor.setPlaceholderText("Empieza a escribir aquí...")

        self.viewer = QTextBrowser()
        self.viewer.setOpenExternalLinks(True)
        self.viewer.setFont(QFont("Segoe UI", 11))

        self.editor_stack.addWidget(self.editor)
        self.editor_stack.addWidget(self.viewer)

        main_layout.addLayout(top_bar)
        main_layout.addWidget(self.editor_stack)

        self.btn_back.clicked.connect(self.back_requested.emit)
        self.btn_toggle_view.clicked.connect(self.toggle_view)
        self.btn_toggle_sidebar.clicked.connect(self.toggle_sidebar_requested.emit)
        self.editor.textChanged.connect(self.save_and_update_file)

    def load_file(self):
        """Loads the associated markdown file content into the editor and previewer."""
        if os.path.exists(self.file_path):
            with open(self.file_path, "r", encoding="utf-8") as f:
                content = f.read()
                self.editor.blockSignals(True)
                self.editor.setPlainText(content)
                
                self.viewer.setMarkdown(content.replace("\n", "  \n"))
                self.editor.blockSignals(False)

    def save_and_update_file(self):
        """Saves current editor content to disk and updates the markdown viewer inline."""
        content = self.editor.toPlainText()
        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
        with open(self.file_path, "w", encoding="utf-8") as f:
            f.write(content)
        self.viewer.setMarkdown(content.replace("\n", "  \n"))

    def toggle_view(self):
        """Alternates between raw editor mode and formatted reader mode."""
        if self.editor_stack.currentIndex() == 0:
            self.editor_stack.setCurrentIndex(1)
            self.btn_toggle_view.setText("Switch to Editing Mode")
        else:
            self.editor_stack.setCurrentIndex(0)
            self.btn_toggle_view.setText("Switch to Reading View")

    def show_markdown_help(self):
        """Displays a quick guide dialog on supported markdown syntax."""
        help_text = (
            "<h3>Guía rápida de Markdown</h3>"
            "<ul>"
            "<li><b>**Negrita**</b>: Textos importantes</li>"
            "<li><b>*Cursiva*</b>: Énfasis</li>"
            "<li><b># Título 1</b>, <b>## Título 2</b>: Cabeceras</li>"
            "<li><b>- Elemento</b> o <b>* Elemento</b>: Listas</li>"
            "<li><b>> Cita</b>: Bloques de cita</li>"
            "<li><b>Fechas (ej. 27/03/26)</b>: Se enlazan al calendario</li>"
            "</ul>"
        )
        QMessageBox.information(self, "Ayuda Markdown", help_text)
