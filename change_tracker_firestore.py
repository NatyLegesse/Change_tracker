import sys
import csv
import firebase_admin
from firebase_admin import credentials, firestore
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QFormLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QHBoxLayout, QInputDialog, QFileDialog
)
from PyQt5.QtGui import QFont, QColor, QPalette
from PyQt5.QtCore import Qt


cred = credentials.Certificate("xxxx.json")  # Make sure this file is in the same folder
firebase_admin.initialize_app(cred)
db = firestore.client()

RESET_PASSWORD = "SMT321"

class InputForm(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Change Entry Form")
        self.resize(600, 500)
        self.setFont(QFont("Arial", 20))

        layout = QVBoxLayout()
        description_label = QLabel("MA VS SMT\nMachine parameter change tracker")
        description_label.setFont(QFont("Arial", 20, QFont.Bold))
        description_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(description_label)

        form_layout = QFormLayout()
        self.inputs = {}
        self.input_fields = []
        self.fields = ["Line", "Machine", "Date", "VS Code", "W/O", "Reason", "Change", "Result", "PIC Name"]
        for field in self.fields:
            line_edit = QLineEdit()
            self.inputs[field] = line_edit
            self.input_fields.append(line_edit)
            form_layout.addRow(QLabel(field + ":"), line_edit)

        for i, line_edit in enumerate(self.input_fields[:-1]):
            line_edit.returnPressed.connect(self.input_fields[i+1].setFocus)
        layout.addLayout(form_layout)

        button_layout = QHBoxLayout()
        self.add_button = QPushButton("ADD CHANGE")
        self.add_button.clicked.connect(self.save_data)
        button_layout.addWidget(self.add_button)

        self.view_button = QPushButton("SHOW ALL CHANGES")
        self.view_button.clicked.connect(self.show_table)
        button_layout.addWidget(self.view_button)

        self.reset_button = QPushButton("RESET DATABASE")
        self.reset_button.setStyleSheet("background-color: red; color: white; font-size: 30px")
        self.reset_button.clicked.connect(self.reset_database)
        button_layout.addWidget(self.reset_button)

        layout.addLayout(button_layout)

        warning_label = QLabel("⚠️ Only admin should use RESET DATABASE!")
        warning_label.setStyleSheet("color: red; font-size: 18px; font-weight: bold;")
        layout.addWidget(warning_label)

        author_label = QLabel("\nAuthor: Natnael Genore\nVS SMT PRODUCTION PART")
        author_label.setAlignment(Qt.AlignRight)
        author_label.setFont(QFont("Comic Sans MS", 18, QFont.Bold))
        layout.addWidget(author_label)

        self.setLayout(layout)
        self.apply_styles()

    def apply_styles(self):
        palette = self.palette()
        palette.setColor(QPalette.Window, QColor("#f0f4f7"))
        self.setPalette(palette)

    def save_data(self):
        data = [self.inputs[field].text().strip() for field in self.fields]
        data_dict = dict(zip(
            ["line", "machine", "date", "vscode", "work_order", "reason", "change", "result", "pic_name"],
            data
        ))
        db.collection("changes").add(data_dict)
        QMessageBox.information(self, "Success", "Change saved to Firestore.")
        for field in self.inputs.values():
            field.clear()

    def show_table(self):
        self.table_window = TableWindow()
        self.table_window.show()

    def reset_database(self):
        password, ok = QInputDialog.getText(self, "Confirm Reset", "Enter Password:", QLineEdit.Password)
        if ok and password == RESET_PASSWORD:
            docs = db.collection("changes").stream()
            for doc in docs:
                db.collection("changes").document(doc.id).delete()
            QMessageBox.information(self, "Reset", "Firestore database reset successfully.")
        else:
            QMessageBox.critical(self, "Error", "Incorrect password.")

class TableWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("All Changes")
        self.resize(2500, 1000)
        layout = QVBoxLayout()
        self.table = QTableWidget()
        self.headers = ["Line", "Machine", "Date", "VS Code", "W/O", "Reason", "Change", "Result", "PIC Name"]
        self.table.setColumnCount(len(self.headers))
        self.table.setHorizontalHeaderLabels(self.headers)
        self.table.horizontalHeader().setFont(QFont("Arial", 18))
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSortingEnabled(True)
        layout.addWidget(self.table)

        self.search_inputs = []
        search_layout = QHBoxLayout()
        for i in range(10):
            search_input = QLineEdit()
            search_input.setPlaceholderText(self.headers[i])
            search_input.textChanged.connect(self.filter_table)
            search_layout.addWidget(search_input)
            self.search_inputs.append(search_input)
        layout.addLayout(search_layout)

        export_btn = QPushButton("Export to CSV")
        export_btn.clicked.connect(self.export_to_csv)
        layout.addWidget(export_btn)

        self.setLayout(layout)
        self.load_data()

    def load_data(self):
        docs = db.collection("changes").stream()
        records = []
        field_keys = ["line", "machine", "date", "vscode", "work_order", "reason", "change", "result", "pic_name"]
        for doc in docs:
            data = doc.to_dict()
            row = [data.get(key, "") for key in field_keys]
            records.append(row)

        self.table.setRowCount(len(records))
        for row_idx, row_data in enumerate(records):
            for col_idx, value in enumerate(row_data):
                self.table.setItem(row_idx, col_idx, QTableWidgetItem(str(value)))

    def filter_table(self):
        for row in range(self.table.rowCount()):
            match = True
            for col, search_input in enumerate(self.search_inputs):
                text = search_input.text().lower()
                item = self.table.item(row, col)
                if text and (item is None or text not in item.text().lower()):
                    match = False
                    break
            self.table.setRowHidden(row, not match)

    def export_to_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export to CSV", "", "CSV Files (*.csv)")
        if not path:
            return
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(self.headers)
            for row in range(self.table.rowCount()):
                if self.table.isRowHidden(row):
                    continue
                row_data = [self.table.item(row, col).text() if self.table.item(row, col) else "" for col in range(self.table.columnCount())]
                writer.writerow(row_data)
        QMessageBox.information(self, "Export", f"Exported to {path}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    form = InputForm()
    form.show()
    sys.exit(app.exec_())