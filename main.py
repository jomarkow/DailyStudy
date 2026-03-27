"""Entry point for the DailyStudy application.

This initializes the PySide6 global application object and displays the main window instance.
It is completely decoupled from any business logic.
"""

import sys
from PySide6.QtWidgets import QApplication

# Import the root MainWindow element from its new extracted location
from main_window import MainWindow


def main():
    """Initializes and runs the Qt Application loop."""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
