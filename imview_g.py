import sys
import os

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QFileDialog,
    QListWidget, QListWidgetItem, QLabel, QPushButton,
    QVBoxLayout, QWidget, QLineEdit,
    QAction, QSplitter, QShortcut,
    QAbstractItemView, QScrollArea,
    QSizePolicy
)
from PyQt5.QtGui import QPixmap, QIcon, QKeySequence
from PyQt5.QtCore import Qt, QSize, QMimeData, QUrl, QEvent


class ImageBrowser(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Imview : GB")
        self.resize(1400, 800)

        self.image_paths = []
        self.current_pixmap = None
        self.zoom_factor = 1.0
        self.list_zoom_factor = 1.0
        self.current_folder_name = ""

        self.create_ui()

    def create_ui(self):

        toolbar = self.addToolBar("Toolbar")

        # Add a uniquely styled title inside the application
        title_label = QLabel("Imview : GB")
        title_label.setStyleSheet("""
            font-family: 'Segoe UI', 'Roboto', 'Ubuntu',  sans-serif;
            font-size: 10pt;
            font-weight: bold;
            color: #3daee9;
            padding: 0px 20px 0px 5px;
        """)
        toolbar.addWidget(title_label)

        open_action = QAction("Open Folder", self)
        open_action.triggered.connect(self.open_folder)
        toolbar.addAction(open_action)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Filter Files...")
        self.search_box.textChanged.connect(self.filter_images)
        toolbar.addWidget(self.search_box)

        self.dark_button = QPushButton("Dark Mode")
        self.dark_button.setCheckable(True)
        self.dark_button.toggled.connect(self.toggle_dark_mode)
        toolbar.addWidget(self.dark_button)

        # Add an expanding spacer to push the next widgets to the right
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        toolbar.addWidget(spacer)

        # Add the folder name label
        self.folder_label = QLabel("No folder opened")
        self.folder_label.setStyleSheet("color: #a0a0a0; padding-right: 15px; font-style: italic;")
        toolbar.addWidget(self.folder_label)

        splitter = QSplitter()

        self.list_widget = QListWidget()
        self.list_widget.setViewMode(QListWidget.IconMode)
        self.list_widget.setResizeMode(QListWidget.Adjust)
        self.list_widget.setIconSize(QSize(180, 180))
        self.list_widget.setGridSize(QSize(200, 220))
        self.list_widget.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list_widget.currentItemChanged.connect(self.on_current_item_changed)
        self.list_widget.viewport().installEventFilter(self)

        self.preview_label = QLabel("Select an image")
        self.preview_label.setAlignment(Qt.AlignCenter)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setWidget(self.preview_label)
        self.scroll_area.viewport().installEventFilter(self)

        splitter.addWidget(self.list_widget)
        splitter.addWidget(self.scroll_area)

        splitter.setSizes([800, 600])

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.addWidget(splitter)

        self.setCentralWidget(container)

        self.cut_shortcut = QShortcut(QKeySequence("Ctrl+X"), self)
        self.cut_shortcut.activated.connect(self.cut_image)
        
    def toggle_dark_mode(self, checked):
        if checked:
            self.dark_button.setText("Default Mode")
            self.setStyleSheet("""
                QWidget {
                    background-color: #2b2b2b;
                    color: #eeeeee;
                }
                QListWidget, QScrollArea {
                    background-color: #1e1e1e;
                    border: 1px solid #3a3a3a;
                }
                QLineEdit {
                    background-color: #1e1e1e;
                    border: 1px solid #555;
                    padding: 4px;
                }
                QPushButton {
                    background-color: #3a3a3a;
                    border: 1px solid #555;
                    padding: 4px 12px;
                }
                QPushButton:hover {
                    background-color: #4a4a4a;
                }
                QPushButton:checked {
                    background-color: #5a5a5a;
                }
            """)
        else:
            self.dark_button.setText("Dark Mode")
            self.setStyleSheet("")

    def open_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select Folder"
        )

        if not folder:
            return

        self.load_images(folder)

    def load_images(self, folder):

        self.list_widget.clear()
        self.image_paths.clear()

        # Get just the folder name from the full path
        self.current_folder_name = os.path.basename(os.path.normpath(folder))
        if not self.current_folder_name:  # Fallback for root drives (like 'C:\' or '/')
            self.current_folder_name = folder

        extensions = ('.jpg', '.jpeg', '.png', '.bmp', '.webp')

        for file in sorted(os.listdir(folder)):
            if file.lower().endswith(extensions):

                path = os.path.join(folder, file)

                pixmap = QPixmap(path)

                icon = QIcon(
                    pixmap.scaled(
                        256, 256,  # Increased base resolution for sharper zooming
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation
                    )
                )

                item = QListWidgetItem(icon, file)
                item.setData(Qt.UserRole, path)

                self.list_widget.addItem(item)
                self.image_paths.append(path)

        self.update_folder_label()

    def update_folder_label(self):
        if not self.current_folder_name:
            self.folder_label.setText("No folder opened")
        else:
            total = len(self.image_paths)
            self.folder_label.setText(f"Folder: {self.current_folder_name} | {total} images")

    def on_current_item_changed(self, current, previous):
        if current is not None:
            self.show_image(current)

    def show_image(self, item):

        path = item.data(Qt.UserRole)
        self.current_pixmap = QPixmap(path)
        self.zoom_factor = 1.0
        self.update_preview()

    def update_preview(self):
        if not self.current_pixmap or self.current_pixmap.isNull():
            return
            
        base_size = self.scroll_area.size() - QSize(2, 2)
        if base_size.width() <= 0 or base_size.height() <= 0:
            return
            
        new_size = QSize(
            int(base_size.width() * self.zoom_factor),
            int(base_size.height() * self.zoom_factor)
        )
        
        scaled_pixmap = self.current_pixmap.scaled(
            new_size, Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        self.preview_label.setPixmap(scaled_pixmap)

    def eventFilter(self, source, event):
        if source == self.scroll_area.viewport() and event.type() == QEvent.Wheel:
            if self.current_pixmap and not self.current_pixmap.isNull():
                if event.angleDelta().y() > 0:
                    self.zoom_factor *= 1.15  # Zoom in
                else:
                    self.zoom_factor /= 1.15  # Zoom out
                self.zoom_factor = max(0.1, min(self.zoom_factor, 10.0))  # Clamp scaling bounds
                self.update_preview()
                return True
        elif source == self.list_widget.viewport() and event.type() == QEvent.Wheel:
            if QApplication.keyboardModifiers() == Qt.ControlModifier:
                if event.angleDelta().y() > 0:
                    self.list_zoom_factor *= 1.15  # Zoom in thumbnails
                else:
                    self.list_zoom_factor /= 1.15  # Zoom out thumbnails
                self.list_zoom_factor = max(0.2, min(self.list_zoom_factor, 3.0))  # Clamp list zoom bounds
                
                icon_size = int(180 * self.list_zoom_factor)
                self.list_widget.setIconSize(QSize(icon_size, icon_size))
                self.list_widget.setGridSize(QSize(icon_size + 20, icon_size + 40))
                return True
        return super().eventFilter(source, event)

    def filter_images(self):

        text = self.search_box.text().lower()

        for i in range(self.list_widget.count()):

            item = self.list_widget.item(i)

            item.setHidden(
                text not in item.text().lower()
            )

    def cut_image(self):
        
        items = self.list_widget.selectedItems()
        if not items:
            return

        urls = []
        gnome_urls = []
        items_to_remove = []

        for item in items:
            path = item.data(Qt.UserRole)
            items_to_remove.append((item, path))
            
            url = QUrl.fromLocalFile(path)
            urls.append(url)
            gnome_urls.append(url.toEncoded())

        # Copy the file to the clipboard so it can be pasted in a file explorer
        clipboard = QApplication.clipboard()
        mime_data = QMimeData()
        mime_data.setUrls(urls)

        # Set OS-specific clipboard data to indicate a "cut" (move) instead of a copy
        # Windows:
        mime_data.setData("Preferred DropEffect", b'\x02\x00\x00\x00')
        # Linux (GNOME/KDE):
        gnome_data = b"cut\n" + b"\n".join(gnome_urls)
        mime_data.setData("x-special/gnome-copied-files", gnome_data)

        clipboard.setMimeData(mime_data)

        # Remove from UI
        for item, path in items_to_remove:
            self.list_widget.takeItem(self.list_widget.row(item))
            if path in self.image_paths:
                self.image_paths.remove(path)

        self.preview_label.clear()
        self.preview_label.setText("Select an image")
        self.current_pixmap = None
        self.zoom_factor = 1.0
        self.update_folder_label()
        
        # NOTE: If you wanted to physically delete the file from the disk, you could add:
        # os.remove(path)

if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = ImageBrowser()
    window.show()

    sys.exit(app.exec_())