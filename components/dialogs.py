"""Dialog components for the DailyStudy application."""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QColorDialog
)
from PySide6.QtGui import QColor
from PySide6.QtCore import Qt


class AddSubjectDialog(QDialog):
    """Dialog for creating or editing a Markdown subject.

    Args:
        existing_subjects (list of str): Names of currently existing subjects to prevent duplicates.
        edit_mode (bool, optional): If True, configures the dialog for editing an existing subject. Defaults to False.
        initial_name (str, optional): The starting name in the input field. Defaults to "".
        initial_color (str, optional): The starting hex color for the subject. Defaults to "#FF5555".
        parent (QWidget, optional): Parent widget for the dialog.
    """

    def __init__(self, existing_subjects, edit_mode=False, initial_name="", initial_color="#FF5555", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Editar Tema" if edit_mode else "Nuevo Tema")
        self.existing_subjects = existing_subjects
        self.edit_mode = edit_mode
        self.initial_name = initial_name
        self.current_color = initial_color

        self.setStyleSheet(
            "background-color: #1A1A1A; color: #FFFFFF; font-family: 'Segoe UI';"
        )

        layout = QVBoxLayout(self)

        self.label = QLabel("Nombre del tema:")
        layout.addWidget(self.label)

        self.input_name = QLineEdit(self.initial_name)
        self.input_name.setStyleSheet(
            "background-color: #2D2D2D; border: 1px solid #3A3A3A; padding: 5px; border-radius: 4px;"
        )
        layout.addWidget(self.input_name)

        color_layout = QHBoxLayout()
        color_label = QLabel("Color representativo:")
        self.btn_color = QPushButton()
        self.btn_color.setFixedSize(30, 30)
        self.btn_color.setCursor(Qt.PointingHandCursor)
        self.update_color_button_style()
        self.btn_color.clicked.connect(self.choose_color)

        color_layout.addWidget(color_label)
        color_layout.addWidget(self.btn_color)
        color_layout.addStretch()
        layout.addLayout(color_layout)

        self.lbl_warning = QLabel("")
        self.lbl_warning.setStyleSheet("color: #FF5555; font-size: 12px;")
        self.lbl_warning.hide()
        layout.addWidget(self.lbl_warning)

        btn_layout = QHBoxLayout()
        self.btn_confirm = QPushButton("Guardar" if self.edit_mode else "Crear")
        self.btn_confirm.setStyleSheet(
            "QPushButton { background-color: #2D2D2D; border: 1px solid #3E3E42; border-radius: 4px; padding: 6px 12px; } "
            "QPushButton:hover { background-color: #3E3E42; } "
            "QPushButton:disabled { background-color: #222222; color: #555555; }"
        )
        self.btn_confirm.setDisabled(not self.edit_mode)
        self.btn_confirm.clicked.connect(self.accept)

        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.setStyleSheet(self.btn_confirm.styleSheet())
        self.btn_cancel.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addWidget(self.btn_confirm)
        layout.addLayout(btn_layout)

        self.input_name.textChanged.connect(self.validate_text)

    def update_color_button_style(self):
        """Updates the visual style of the color selection button to match the current selected color."""
        self.btn_color.setStyleSheet(
            f"background-color: {self.current_color}; border: 1px solid #FFFFFF; border-radius: 15px;"
        )

    def choose_color(self):
        """Opens a QColorDialog to allow the user to select a new representing color."""
        color = QColorDialog.getColor(QColor(self.current_color), self, "Seleccionar Color")
        if color.isValid():
            self.current_color = color.name()
            self.update_color_button_style()

    def validate_text(self, text):
        """Validates the subject name input to ensure it is not empty and does not conflict with existing files.
        
        Args:
            text (str): The current text in the input field.
        """
        clean_text = text.strip()
        if not clean_text:
            self.lbl_warning.hide()
            self.btn_confirm.setDisabled(True)
            return

        if clean_text in self.existing_subjects and clean_text != self.initial_name:
            self.lbl_warning.setText(f"Ya existe un archivo llamado '{clean_text}'")
            self.lbl_warning.show()
            self.btn_confirm.setDisabled(True)
        else:
            self.lbl_warning.hide()
            self.btn_confirm.setDisabled(False)

    def get_subject_name(self):
        """Retrieves the cleaned subject name from the input field.
        
        Returns:
            str: The stripped input string.
        """
        return self.input_name.text().strip()

    def get_subject_color(self):
        """Retrieves the currently selected subject color.
        
        Returns:
            str: The hex color code (e.g., '#FF5555').
        """
        return self.current_color
