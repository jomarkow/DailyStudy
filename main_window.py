"""Main application window and general controller module."""

import sys
import json
import re
from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QListWidget, QStackedWidget,
    QSizePolicy, QListWidgetItem, QMenu, QMessageBox
)
from PySide6.QtGui import QCursor, QColor, QPixmap, QPainter, QBrush, QIcon
from PySide6.QtCore import Qt, QDate

from components.dialogs import AddSubjectDialog
from components.markdown_editor import ObsidianCloneEditor
from components.calendar_widgets import InfiniteCalendar


class MainWindow(QMainWindow):
    """The central application window managing the workspace transition between the calendar and editors.
    
    This class controls the sidebar, user subjects, global caching, and the screen manager.
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle("DailyStudy")
        self.resize(1200, 700)
        self.setStyleSheet("background-color: #121212;")

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # -----------------------------------------
        # 1. LEFT SIDEBAR CONFIGURATION
        # -----------------------------------------
        self.sidebar_widget = QWidget()
        self.sidebar_widget.setFixedWidth(250)
        self.sidebar_widget.setStyleSheet(
            "background-color: #1A1A1A; border-right: 1px solid #2A2A2A;"
        )

        sidebar_layout = QVBoxLayout(self.sidebar_widget)
        sidebar_layout.setContentsMargins(10, 20, 10, 10)

        sidebar_title = QLabel("Markdown Subjects")
        sidebar_title.setStyleSheet(
            "color: #FFFFFF; font-size: 16px; font-weight: bold; border: none;"
        )
        sidebar_layout.addWidget(sidebar_title)

        self.btn_new_subject = QPushButton("+ Nuevo Tema")
        self.btn_new_subject.setCursor(Qt.PointingHandCursor)
        self.btn_new_subject.setStyleSheet(
            """
            QPushButton { background-color: #2D2D2D; color: #FFFFFF; border: 1px solid #3A3A3A; border-radius: 6px; padding: 8px; margin-top: 10px; margin-bottom: 10px; }
            QPushButton:hover { background-color: #3E3E42; }
            """
        )
        self.btn_new_subject.clicked.connect(self.on_new_subject)
        sidebar_layout.addWidget(self.btn_new_subject)

        self.subject_list = QListWidget()
        self.subject_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.subject_list.customContextMenuRequested.connect(self.show_context_menu)
        self.subject_list.setStyleSheet(
            """
            QListWidget { border: none; background-color: transparent; outline: none; }
            QListWidget::item { color: #AAAAAA; padding: 10px; border-radius: 6px; margin-top: 5px; }
            QListWidget::item:hover { background-color: #2A2A2A; color: #FFFFFF; }
            QListWidget::item:selected { background-color: #3A3A3A; color: #FFFFFF; font-weight: bold; }
        """
        )
        self.subject_list.itemClicked.connect(self.on_subject_clicked)
        sidebar_layout.addWidget(self.subject_list)

        self.populate_subjects()
        main_layout.addWidget(self.sidebar_widget)

        # -----------------------------------------
        # 2. RIGHT CALENDAR CONFIGURATION
        # -----------------------------------------
        calendar_container = QWidget()
        calendar_layout = QVBoxLayout(calendar_container)
        calendar_layout.setContentsMargins(10, 10, 10, 10)

        top_bar_layout = QHBoxLayout()
        
        self.toggle_btn = QPushButton("<")
        self.toggle_btn.setFixedSize(40, 40)
        self.toggle_btn.setCursor(Qt.PointingHandCursor)
        self.toggle_btn.setStyleSheet(
            """
            QPushButton { background-color: #1E1E1E; color: #FFFFFF; font-size: 18px; border-radius: 8px; border: 1px solid #3A3A3A; }
            QPushButton:hover { background-color: #2E2E2E; }
        """
        )
        self.toggle_btn.clicked.connect(self.toggle_sidebar)
        top_bar_layout.addWidget(self.toggle_btn)

        self.month_header = QLabel("Cargando...")
        self.month_header.setAlignment(Qt.AlignCenter)
        self.month_header.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.month_header.setStyleSheet(
            """
            color: #FFFFFF; font-size: 24px; font-weight: bold; padding: 10px; background-color: #1E1E1E; border-radius: 8px;
        """
        )
        top_bar_layout.addWidget(self.month_header)
        calendar_layout.addLayout(top_bar_layout)

        days_widget = QWidget()
        days_layout = QHBoxLayout(days_widget)
        days_layout.setContentsMargins(10, 0, 10, 0)
        days_layout.setSpacing(5)

        nombres_dias = [
            "Lunes", "Martes", "Miércoles", "Jueves",
            "Viernes", "Sábado", "Domingo",
        ]
        
        current_day_index = QDate.currentDate().dayOfWeek() - 1

        for i, nombre in enumerate(nombres_dias):
            lbl_day = QLabel(nombre)
            lbl_day.setAlignment(Qt.AlignCenter)
            if i == current_day_index:
                lbl_day.setStyleSheet(
                    "color: #FFFFFF; font-weight: bold; font-size: 14px; padding: 5px;"
                )
            else:
                lbl_day.setStyleSheet("color: #666666; font-size: 14px; padding: 5px;")
            days_layout.addWidget(lbl_day)

        calendar_layout.addWidget(days_widget)

        self.calendar = InfiniteCalendar(self)
        self.calendar.dominant_month_changed.connect(self.update_header)
        calendar_layout.addWidget(self.calendar)

        # -----------------------------------------
        # 3. SCREEN MANAGER (Calendar vs Editor)
        # -----------------------------------------
        self.screen_manager = QStackedWidget()
        main_layout.addWidget(self.screen_manager)
        
        self.calendar_view_widget = QWidget()
        calendar_view_layout = QVBoxLayout(self.calendar_view_widget)
        calendar_view_layout.setContentsMargins(0, 0, 0, 0)
        calendar_view_layout.addWidget(calendar_container)
        
        self.screen_manager.addWidget(self.calendar_view_widget)
        
        self.current_editor = None
        self.cache = {}
        self.build_cache()

    def load_subject_colors(self):
        """Loads subject configuration mappings from the local database file.
        
        Returns:
            dict: Containing {subject_name: hex_color} formatted strings.
        """
        meta_path = Path("Subjects") / "subjects_meta.json"
        if meta_path.exists():
            try:
                with open(meta_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def save_subject_color(self, name, color):
        """Updates and serializes the local subject configuration database.
        
        Args:
            name (str): The subject name.
            color (str): The hex color assigning value.
        """
        colors = self.load_subject_colors()
        colors[name] = color
        
        meta_path = Path("Subjects") / "subjects_meta.json"
        meta_path.parent.mkdir(exist_ok=True)
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(colors, f, indent=4)

    def on_new_subject(self):
        """Callback to execute the standard subject creation dialog flow."""
        existing = [self.subject_list.item(i).text() for i in range(self.subject_list.count())]
        dialog = AddSubjectDialog(existing, edit_mode=False, parent=self)
        
        if dialog.exec() == QDialog.Accepted:
            subject_name = dialog.get_subject_name()
            subject_color = dialog.get_subject_color()
            
            if subject_name:
                file_path = Path("Subjects") / f"{subject_name}.md"
                file_path.parent.mkdir(exist_ok=True)
                file_path.touch()
                
                self.save_subject_color(subject_name, subject_color)
                self.populate_subjects()
                self.build_cache()
                
                items = self.subject_list.findItems(subject_name, Qt.MatchExactly)
                if items:
                    self.subject_list.setCurrentItem(items[0])
                    self.on_subject_clicked(items[0])

    def show_context_menu(self, position):
        """Builds and displays the context menu inside the sidebar's item list.
        
        Args:
            position (QPoint): Viewport localized coordinate triggered.
        """
        item = self.subject_list.itemAt(position)
        if not item:
            return

        menu = QMenu()
        menu.setStyleSheet("QMenu { background-color: #2D2D2D; color: white; border: 1px solid #3A3A3A; }"
                           "QMenu::item:selected { background-color: #3E3E42; }")
        
        edit_action = menu.addAction("Editar Tema")
        delete_action = menu.addAction("Eliminar")
        
        action = menu.exec(self.subject_list.mapToGlobal(position))
        
        if action == edit_action:
            self.edit_subject(item)
        elif action == delete_action:
            self.delete_subject(item)

    def edit_subject(self, item):
        """Allows renaming or recoloring an existing subject modifying local resources."""
        old_name = item.text()
        existing = [self.subject_list.item(i).text() for i in range(self.subject_list.count())]
        current_colors = self.load_subject_colors()
        old_color = current_colors.get(old_name, "#FFFFFF")
        
        dialog = AddSubjectDialog(existing, edit_mode=True, initial_name=old_name, initial_color=old_color, parent=self)
        
        if dialog.exec() == QDialog.Accepted:
            new_name = dialog.get_subject_name()
            new_color = dialog.get_subject_color()
            
            # TODO: Improve file renaming safety or migrate to a better local DB structure instead of raw directories.
            if new_name != old_name:
                old_path = Path("Subjects") / f"{old_name}.md"
                new_path = Path("Subjects") / f"{new_name}.md"
                try:
                    old_path.rename(new_path)
                except Exception as e:
                    QMessageBox.warning(self, "Error", f"No se pudo renombrar el archivo: {e}")
                    return
            
            current_colors = self.load_subject_colors()
            if old_name in current_colors and new_name != old_name:
                del current_colors[old_name]
            current_colors[new_name] = new_color
            
            meta_path = Path("Subjects") / "subjects_meta.json"
            meta_path.parent.mkdir(exist_ok=True)
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(current_colors, f, indent=4)
                
            self.populate_subjects()
            self.build_cache()
                
    def delete_subject(self, item):
        """Permanently deletes the specified subject record after user approval."""
        name = item.text()
        reply = QMessageBox.question(self, "Eliminar Tema", f"¿Estás seguro de que deseas eliminar '{name}'?\nEsta acción no se puede deshacer.",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            file_path = Path("Subjects") / f"{name}.md"
            try:
                if file_path.exists():
                    file_path.unlink()
                    
                colors = self.load_subject_colors()
                if name in colors:
                    del colors[name]
                    with open(Path("Subjects") / "subjects_meta.json", "w", encoding="utf-8") as f:
                        json.dump(colors, f, indent=4)
                        
                self.populate_subjects()
                self.build_cache()
            except Exception as e:
                QMessageBox.warning(self, "Error", f"No se pudo eliminar: {e}")

    def populate_subjects(self):
        """Scans the designated subject directory to sync the sidebar list model."""
        folder_path = Path("Subjects")
        folder_path.mkdir(exist_ok=True)
        self.subject_list.clear()
        
        colors = self.load_subject_colors()
        
        for md_file in folder_path.glob("*.md"):
            subject_name = md_file.stem
            color_hex = colors.get(subject_name, "#FFFFFF")
            
            pixmap = QPixmap(16, 16)
            pixmap.fill(Qt.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setBrush(QBrush(QColor(color_hex)))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(2, 2, 12, 12)
            painter.end()
            
            item = QListWidgetItem(QIcon(pixmap), subject_name)
            self.subject_list.addItem(item)

    def build_cache(self):
        """Reconstructs memory caches linking formatted dates found statically in all text files to display metrics.
        
        Complex parsing operations are grouped here to speed up scroll area layout calculations.
        """
        self.cache = {}
        date_pattern = re.compile(r'\b\d{2}/\d{2}/\d{2}\b')
        folder_path = Path("Subjects")
        
        if not folder_path.exists():
            return
            
        for md_file in folder_path.glob("*.md"):
            subject = md_file.stem
            try:
                with open(md_file, "r", encoding="utf-8") as f:
                    lines = f.readlines()
            except Exception:
                continue
                
            for i, line in enumerate(lines):
                match = date_pattern.search(line)
                if match:
                    date_str = match.group()
                    next_line_text = ""
                    # Automatically captures the line directly succeeding a date as the 'preview payload'
                    if i + 1 < len(lines):
                        next_line_text = lines[i+1].strip()
                    
                    if date_str not in self.cache:
                        self.cache[date_str] = []
                    
                    self.cache[date_str].append({
                        "subject": subject,
                        "text": next_line_text
                    })
        
        self.calendar.update_all_themes()
        self.calendar.update_all_pills()

    def toggle_sidebar(self):
        """Toggles sidebar visibility across application views and syncs buttons."""
        is_visible = self.sidebar_widget.isVisible()
        new_text = ">" if is_visible else "<"
        self.toggle_btn.setText(new_text)
        
        if self.current_editor:
            self.current_editor.btn_toggle_sidebar.setText(new_text)
            
        self.sidebar_widget.setVisible(not is_visible)

    def on_pill_clicked(self, subject, date_str):
        """Receives custom clicked signals sent by pills inside the calendar grid."""
        items = self.subject_list.findItems(subject, Qt.MatchExactly)
        if items:
            self.subject_list.setCurrentItem(items[0])
            self.on_subject_clicked(items[0], date_str)

    def on_subject_clicked(self, item, date_str=None):
        """Transfers interface controller focus heavily prioritizing the markdown viewer."""
        subject_name = item.text()
        file_path = Path("Subjects") / f"{subject_name}.md"

        self.current_editor = ObsidianCloneEditor(str(file_path.absolute()))
        self.current_editor.back_requested.connect(self.close_editor)
        self.current_editor.jump_to_date_requested.connect(self.jump_to_calendar_date)
        self.current_editor.toggle_sidebar_requested.connect(self.toggle_sidebar)
        
        current_sidebar_state = "<" if self.sidebar_widget.isVisible() else ">"
        self.current_editor.btn_toggle_sidebar.setText(current_sidebar_state)

        self.screen_manager.addWidget(self.current_editor)
        self.screen_manager.setCurrentWidget(self.current_editor)
        
        if date_str:
            self.current_editor.scroll_to_text(date_str)

    def jump_to_calendar_date(self, date_str):
        """Interprets custom string date formatting directly switching the view back to the calendar."""
        self.close_editor()
        parts = date_str.split('/')
        
        if len(parts) == 3:
            day, month, year = int(parts[0]), int(parts[1]), 2000 + int(parts[2])
            target_date = QDate(year, month, day)
            self.calendar.ensure_date_rendered(target_date)
            
            for day_widget in self.calendar.all_days:
                if day_widget.date == target_date:
                    pos_in_content = day_widget.mapTo(self.calendar.content_widget, day_widget.rect().topLeft())
                    center_val = pos_in_content.y() - self.calendar.viewport().height() // 2 + day_widget.height() // 2
                    self.calendar.verticalScrollBar().setValue(max(0, center_val))
                    break

    def close_editor(self):
        """Releases the editor controller reverting the layout pointer completely to the calendar layer."""
        self.screen_manager.setCurrentWidget(self.calendar_view_widget)

        if self.current_editor:
            self.screen_manager.removeWidget(self.current_editor)
            self.current_editor.deleteLater()
            self.current_editor = None
            
        self.build_cache()

    def update_header(self, month, year):
        """Propagates main visual cues linking to current navigation month targets."""
        meses = [
            "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
            "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
        ]
        self.month_header.setText(f"{meses[month-1]} {year}")
