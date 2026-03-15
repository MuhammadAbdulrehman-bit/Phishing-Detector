import sys
import threading
import time
from PyQt6.QtWidgets import QApplication, QWidget, QPushButton, QLabel, QTextEdit, QVBoxLayout, QHBoxLayout, QMessageBox, QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtCore import QTimer, QThread, pyqtSignal, Qt

from PyQt6.QtWidgets import (
    QApplication, QWidget, QPushButton, QLabel, QTextEdit,
    QVBoxLayout, QHBoxLayout, QMessageBox, QSystemTrayIcon, QMenu
)
from PyQt6.QtGui import QFont, QPalette, QBrush, QPixmap, QAction

from PyQt6.QtGui import QFont, QPalette, QBrush, QPixmap, QIcon
from PyQt6.QtCore import Qt, QTimer

from predict_email import predict_email  # Import the prediction function
from gmail_service import get_latest_emails
from email_processor import clean_email_text

class PhishingDetectorApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Phishing Detector")
        self.setFixedSize(1280, 680)
        self.tray_icon = None
        self.background_thread = None
        self.running = False
        self.phishing_subjects = []
        self.initUI()
        self.initSystemTray()

    def initUI(self):
        background = QPixmap("phishing.webp")
        scaled_bg = background.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation
        )
        palette = QPalette()
        palette.setBrush(QPalette.ColorRole.Window, QBrush(scaled_bg))
        self.setPalette(palette)
        self.setAutoFillBackground(True)

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(40, 30, 40, 30)
        main_layout.setSpacing(20)

        title_label = QLabel("Phishing Detector")
        title_label.setFont(QFont("Arial", 24, QFont.Weight.Bold))
        title_label.setStyleSheet("color: cyan;")
        title_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        main_layout.addWidget(title_label)
        main_layout.addSpacing(10)

        buttons_container = QWidget()
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        button_texts = ["Explain with LIME", "Turn On", "Phishing Subjects"]

        for i, text in enumerate(button_texts):
            btn = QPushButton(text)
            btn.setStyleSheet(
                "background-color: #3498db; color: white; padding: 8px 16px; border-radius: 8px;"
            )
            btn.setFont(QFont("Arial", 12))
            btn.setFixedWidth(158)

            if i == 0:
                btn.clicked.connect(self.explain_with_lime)
            elif i == 1:
                btn.clicked.connect(self.toggle_background_monitoring)
            elif i == 2:
                btn.clicked.connect(self.show_phishing_subjects)

            button_layout.addWidget(btn)

        buttons_container.setLayout(button_layout)
        main_layout.addWidget(buttons_container, alignment=Qt.AlignmentFlag.AlignHCenter)
        main_layout.addSpacing(20)

        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("Type email body here...")
        self.text_edit.setFixedSize(400, 400)
        self.text_edit.setStyleSheet(
            """
            background-color: #a6b4bf;
            border: 6px solid #353d45;
            font-size: 14px;
            border-radius: 10px;
            """
        )
        main_layout.addWidget(self.text_edit, alignment=Qt.AlignmentFlag.AlignHCenter)
        main_layout.addSpacing(10)

        self.check_button = QPushButton("Check Phishing")
        self.check_button.setStyleSheet(
            "background-color: #3498db; color: white; padding: 10px 24px; border-radius: 8px;"
        )
        self.check_button.setFont(QFont("Arial", 12))
        self.check_button.setFixedWidth(200)
        self.check_button.clicked.connect(self.run_phishing_detection)
        main_layout.addWidget(self.check_button, alignment=Qt.AlignmentFlag.AlignHCenter)

        self.setLayout(main_layout)

    def explain_with_lime(self):
        from LIME import explain_email_with_lime

        email_text = self.text_edit.toPlainText()
        if not email_text.strip():
            QMessageBox.warning(self, "Empty Input", "Please enter an email to explain.")
            return

        word_weights = explain_email_with_lime(email_text, num_features=5)
        abs_weights = [abs(w) for _, w in word_weights]
        total = sum(abs_weights)

        message_lines = ["📊 LIME Explanation — Word Contributions to PHISHING:\n"]

        for word, weight in sorted(word_weights, key=lambda x: abs(x[1]), reverse=True):
            contribution = abs(weight) / total * 100
            if weight > 0:
                strength = "🟢 Strong PHISHING" if contribution >= 50 else ("🟡 Moderate PHISHING" if contribution >= 20 else "🔴 Weak PHISHING")
            else:
                strength = "🟢 Strong LEGIT" if contribution >= 50 else ("🟡 Moderate LEGIT" if contribution >= 20 else "🔴 Weak LEGIT")
            message_lines.append(f"{word:20} → {contribution:6.2f}% ({strength})")

        message = "\n".join(message_lines)
        QMessageBox.information(self, "LIME Explanation", message)

    def run_phishing_detection(self):
        email_body = self.text_edit.toPlainText()
        if not email_body.strip():
            QMessageBox.warning(self, "Input Required", "Please enter the email body to check.")
            return

        result = predict_email(email_body)
        QMessageBox.information(self, "Phishing Check Result", f"Result: {result}")

    def background_email_monitor(self):
        while self.running:
            count = 0
            phishing_subjects = []
            emails = get_latest_emails(max_results=10)
            for email in emails:
                subject = email["subject"]
                raw_body = email["body"]
                clean_subject = clean_email_text(subject)
                cleaned_text = clean_email_text(raw_body)
                combined_text = clean_subject + "\n" + cleaned_text
                predictions = predict_email(combined_text)
                if "Phishing" in predictions:
                    count += 1
                    phishing_subjects.append(subject)
            if count > 0:
                self.phishing_subjects = phishing_subjects  # Save them for Button 4
                self.tray_icon.showMessage(
                    "🚨 Phishing Alert",
                    f"{count} phishing emails detected in last check!",
                    QSystemTrayIcon.MessageIcon.Critical
                )
            time.sleep(30)  # 10 minutes

    def show_phishing_subjects(self):
        if not self.phishing_subjects:
            QMessageBox.information(self, "No Phishing Found", "No phishing emails were detected recently.")
            return

        subject_window = QWidget()
        subject_window.setWindowTitle("Detected Phishing Emails")
        subject_window.setGeometry(200, 200, 500, 400)

        layout = QVBoxLayout()
        label = QLabel("Phishing Email Subjects:")
        label.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        layout.addWidget(label)

        subject_text = QTextEdit()
        subject_text.setReadOnly(True)
        subject_text.setStyleSheet("background-color: #f2dede; color: black;")
        subject_text.setFont(QFont("Courier", 10))

        # Format with numbering
        content = "\n\n".join([f"{i+1}) Subject: {subject}" for i, subject in enumerate(self.phishing_subjects)])
        subject_text.setText(content)

        layout.addWidget(subject_text)
        subject_window.setLayout(layout)
        subject_window.show()
        self.subject_window = subject_window  # Save reference to prevent garbage collection


    def toggle_background_monitoring(self):
        sender = self.sender()  # This gets the button that triggered the slot
        if not self.running:
            self.running = True
            self.background_thread = threading.Thread(target=self.background_email_monitor, daemon=True)
            self.background_thread.start()
            sender.setText("Turn Off")
            QMessageBox.information(self, "Background Monitor", "Email monitoring started in the background.")
        else:
            self.running = False
            sender.setText("Turn On")
            QMessageBox.information(self, "Background Monitor", "Email monitoring has been stopped.")


    def initSystemTray(self):
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(QIcon("logo.png"))  # Use a valid 32x32 icon

        # Menu for tray icon
        tray_menu = QMenu(self)  # Parent should be self

        show_action = QAction("Show", self)
        quit_action = QAction("Exit", self)

        show_action.triggered.connect(self.show_window_from_tray)
        quit_action.triggered.connect(self.exit_app)

        tray_menu.addAction(show_action)
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.setToolTip("Phishing Detector is running")
        self.tray_icon.show()

        # Optional: Double-click to restore
        self.tray_icon.activated.connect(self.on_tray_icon_activated)

    def show_window_from_tray(self):
        self.showNormal()
        self.activateWindow()

    def on_tray_icon_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:  # Single click
            self.show_window_from_tray()

    def closeEvent(self, event):
        event.ignore()
        self.hide()
        self.tray_icon.showMessage(
            "Phishing Detector",
            "App minimized to tray. Right-click the tray icon to exit or reopen.",
            QSystemTrayIcon.MessageIcon.Information,
            3000
        )


    def exit_app(self):
        QApplication.quit()



if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PhishingDetectorApp()
    window.show()
    sys.exit(app.exec())
