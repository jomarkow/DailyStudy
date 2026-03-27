"""Calendar logic and day representation layout."""

from PySide6.QtWidgets import (
    QWidget, QFrame, QVBoxLayout, QHBoxLayout, 
    QLabel, QScrollArea, QApplication, QSizePolicy
)
from PySide6.QtCore import Qt, QDate, Signal, QTimer
# Use components import space
from components.pill_widgets import PillWidget, MiniPillWidget


class DayWidget(QFrame):
    """Visual frame representing a single day in the infinite calendar.

    Args:
        date (QDate): The specific Qt date bound to this widget.
        main_window (MainWindow, optional): The main app controller instance containing cache definitions.
        parent (QWidget, optional): The parent widget. Defaults to None.
    """

    def __init__(self, date: QDate, main_window=None, parent=None):
        super().__init__(parent)
        self.date = date
        self.main_window = main_window
        self.setFrameShape(QFrame.NoFrame)
        self.setMinimumHeight(120)

        self.is_dominant = None
        self.is_today = self.date == QDate.currentDate()

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(5, 5, 5, 5)
        self.layout.setAlignment(Qt.AlignTop)

        self.lbl_day = QLabel(str(date.day()))
        self.lbl_day.setAlignment(Qt.AlignCenter)

        self.layout.addWidget(self.lbl_day, alignment=Qt.AlignHCenter)
        
        self.pills_container = QWidget()
        self.pills_container.setStyleSheet("background-color: transparent;")
        self.pills_layout = QVBoxLayout(self.pills_container)
        self.pills_layout.setContentsMargins(0, 0, 0, 0)
        self.pills_layout.setSpacing(2)
        self.pills_layout.setAlignment(Qt.AlignTop)
        
        self.layout.addWidget(self.pills_container)
        self.layout.addStretch()

    def update_pills(self):
        """Cleans current layout and retrieves the subject notes corresponding to this day from the cache."""
        while self.pills_layout.count():
            item = self.pills_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
                
        if not self.main_window or not hasattr(self.main_window, 'cache'):
            return
            
        date_str = self.date.toString("dd/MM/yy")
        if date_str in self.main_window.cache:
            items = self.main_window.cache[date_str]
            colors = self.main_window.load_subject_colors()
            
            # Displays up to two elements fully formatted, then shifts to 'overflow' dot formatting to save space.
            if len(items) <= 2:
                for item in items:
                    subject = item["subject"]
                    bg_color = colors.get(subject, "#FFFFFF")
                    pill = PillWidget(subject, item["text"], date_str, bg_color)
                    pill.clicked.connect(self.main_window.on_pill_clicked)
                    self.pills_layout.addWidget(pill)
            else:
                overflow_container = QWidget()
                overflow_container.setStyleSheet("background-color: transparent;")
                overflow_container.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Maximum)
                flow_layout = QHBoxLayout(overflow_container)
                flow_layout.setContentsMargins(0, 0, 0, 0)
                flow_layout.setSpacing(4)
                
                for item in items:
                    subject = item["subject"]
                    bg_color = colors.get(subject, "#FFFFFF")
                    mini_pill = MiniPillWidget(subject, item["text"], date_str, bg_color)
                    mini_pill.clicked.connect(self.main_window.on_pill_clicked)
                    flow_layout.addWidget(mini_pill)
                    
                flow_layout.addStretch()
                self.pills_layout.addWidget(overflow_container, alignment=Qt.AlignCenter)

    def update_theme(self, dominant_month: int):
        """Configures the aesthetic theme of the day depending on the mostly visible month on the viewport.
        
        Args:
            dominant_month (int): Values from 1 to 12.
        """
        currently_dominant = self.date.month() == dominant_month

        if self.is_dominant == currently_dominant:
            return

        self.is_dominant = currently_dominant

        bg_color = "#2E2E2E" if currently_dominant else "#151515"
        text_color = "#FFFFFF" if currently_dominant else "#555555"

        frame_style = f"""
            DayWidget {{
                background-color: {bg_color};
                border: 1px solid #3A3A3A;
                border-radius: 4px;
            }}
        """

        if self.is_today:
            label_style = """
                QLabel {
                    color: black;
                    background-color: white;
                    border-radius: 14px;
                    min-width: 28px;
                    max-width: 28px;
                    min-height: 28px;
                    max-height: 28px;
                    font-size: 14px;
                    font-weight: bold;
                }
            """
        else:
            label_style = f"""
                QLabel {{
                    color: {text_color};
                    font-size: 14px;
                    font-weight: bold;
                    background: transparent;
                    border: none;
                }}
            """

        self.setStyleSheet(frame_style + label_style)
        self.update_pills()


class InfiniteCalendar(QScrollArea):
    """An infinitely scrollable calendar simulating endless time navigation by generating weeks dynamically.

    Signals:
        dominant_month_changed (int, int): Triggered when most of the screen transitions to a new month.
            Provides month and year.
            
    Args:
        main_window (MainWindow, optional): Referencing window instance. Defaults to None.
        parent (QWidget, optional): Parent widget.
    """

    dominant_month_changed = Signal(int, int)

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)

        self.setStyleSheet(
            """
            QScrollArea { border: none; background-color: #121212; }
            QScrollBar:vertical { border: none; background: #121212; width: 10px; margin: 0px 0px 0px 0px; }
            QScrollBar::handle:vertical { background: #3A3A3A; min-height: 30px; border-radius: 5px; }
            QScrollBar::handle:vertical:hover { background: #555555; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { border: none; background: none; height: 0px; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
        """
        )

        self.content_widget = QWidget()
        self.content_widget.setStyleSheet("background-color: #121212;")
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setSpacing(5)
        self.content_layout.setContentsMargins(10, 10, 10, 10)
        self.setWidget(self.content_widget)

        self.all_days = []
        self.current_dominant_month = -1

        today = QDate.currentDate()
        self.top_date = today.addDays(-today.dayOfWeek() + 1)
        self.bottom_date = self.top_date

        self.add_weeks_bottom(20)
        self.add_weeks_top(10)

        self.scroll_timer = QTimer(self)
        self.scroll_timer.setSingleShot(True)
        self.scroll_timer.timeout.connect(self.process_heavy_scroll_tasks)

        self.verticalScrollBar().valueChanged.connect(self.on_scroll)
        QTimer.singleShot(100, self.update_dominant_month)
        QTimer.singleShot(300, self.jump_to_today)

    def jump_to_today(self):
        """Scrolls the calendar vertically until the current day is perfectly centered in user vision."""
        target_date = QDate.currentDate()
        self.ensure_date_rendered(target_date)
        for day_widget in self.all_days:
            if day_widget.date == target_date:
                pos_in_content = day_widget.mapTo(self.content_widget, day_widget.rect().topLeft())
                center_val = pos_in_content.y() - self.viewport().height() // 2 + day_widget.height() // 2
                self.verticalScrollBar().setValue(max(0, center_val))
                break

    def _create_week_widget(self, start_date):
        """Assembles a horizontal layout encompassing a full 7-day week.
        
        Args:
            start_date (QDate): Date starting exactly on a Monday.
            
        Returns:
            tuple: (QWidget containing the week container, QDate of the start of the next week)
        """
        week_widget = QWidget()
        week_layout = QHBoxLayout(week_widget)
        week_layout.setSpacing(5)
        week_layout.setContentsMargins(0, 0, 0, 0)

        current_date = start_date
        for _ in range(7):
            day_widget = DayWidget(current_date, self.main_window)
            week_layout.addWidget(day_widget)
            self.all_days.append(day_widget)
            current_date = current_date.addDays(1)

        return week_widget, current_date

    def add_weeks_bottom(self, num_weeks):
        """Appends future weeks descending in the viewport.
        
        Args:
            num_weeks (int): Amount of weeks to calculate.
        """
        for _ in range(num_weeks):
            week_widget, next_date = self._create_week_widget(self.bottom_date)
            self.content_layout.addWidget(week_widget)
            self.bottom_date = next_date

    def add_weeks_top(self, num_weeks):
        """Prepends past weeks ascending in the viewport, modifying the scroll to prevent visual displacement.
        
        Args:
            num_weeks (int): Amount of weeks to calculate backwards.
        """
        old_height = self.content_widget.sizeHint().height()

        for _ in range(num_weeks):
            self.top_date = self.top_date.addDays(-7)
            week_widget, _ = self._create_week_widget(self.top_date)
            self.content_layout.insertWidget(0, week_widget)

        # Requires process events to update geometries completely after DOM injection
        QApplication.processEvents()
        new_height = self.content_widget.sizeHint().height()
        delta = new_height - old_height

        # Automatically translate scroll downwards slightly to offset the size increase on top perfectly
        scroll_bar = self.verticalScrollBar()
        scroll_bar.setValue(scroll_bar.value() + delta)

    def on_scroll(self, value):
        """Delegates heavy layout computations behind a trailing timer."""
        self.scroll_timer.start(50)

    def process_heavy_scroll_tasks(self):
        """Conditionally generates more weeks offscreen when approaching layout bounds."""
        scroll_bar = self.verticalScrollBar()
        value = scroll_bar.value()

        if value >= scroll_bar.maximum() - 200:
            self.add_weeks_bottom(10)
            self.update_all_themes()
        elif value <= 200:
            self.add_weeks_top(10)
            self.update_all_themes()

        self.update_dominant_month()

    def ensure_date_rendered(self, target_date):
        """Loops rendering expansions arbitrarily wide enough to ensure the desired date fits within memory bounds.
        
        Args:
            target_date (QDate): Target to ensure is loaded.
        """
        while target_date < self.top_date:
            self.add_weeks_top(4)
        while target_date > self.bottom_date:
            self.add_weeks_bottom(4)
        if target_date < self.top_date or target_date > self.bottom_date:
            self.update_all_themes()
            self.update_dominant_month()

    def update_dominant_month(self):
        """Scans viewport to compute which month occupies the most geometric area. Updates headers to follow."""
        viewport_center_y = self.verticalScrollBar().value() + (
            self.viewport().height() / 2
        )

        dominant_date = None
        for day in self.all_days:
            pos_in_content = day.mapTo(self.content_widget, day.rect().topLeft())
            y_pos = pos_in_content.y()

            if (y_pos - 5) <= viewport_center_y <= (y_pos + day.height() + 5):
                dominant_date = day.date
                break

        if dominant_date and dominant_date.month() != self.current_dominant_month:
            self.current_dominant_month = dominant_date.month()
            self.update_all_themes()
            self.dominant_month_changed.emit(
                dominant_date.month(), dominant_date.year()
            )

    def update_all_themes(self):
        """Commands every rendered day widget to sync its theme with the current master month."""
        for day in self.all_days:
            day.update_theme(self.current_dominant_month)
            
    def update_all_pills(self):
        """Issues immediate teardown and rebuilding instructions for every single subject pill currently drawn."""
        for day in self.all_days:
            day.update_pills()
