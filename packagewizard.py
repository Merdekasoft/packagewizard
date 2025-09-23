#!/usr/bin/env python3
# Copyright (c) 2025 Merdekasoft, contributors, and respective authors.
# All rights reserved.
#
# This file is part of Package Wizard.
# See accompanying LICENSE file for details.

import sys
import os
import tarfile
import subprocess
import tempfile
import shutil
import re
from pathlib import Path
import gzip, bz2, lzma, zstandard as zstd

from PySide6.QtWidgets import (
    QApplication, QWizard, QWizardPage, QVBoxLayout, QLabel,
    QPlainTextEdit, QListWidget, QMessageBox, QProgressBar, QListWidgetItem, QPushButton, QWidget, QHBoxLayout, QSpacerItem, QSizePolicy
)
from PySide6.QtGui import QFont, QIcon, QPainter, QColor, QPen, QPalette, QPixmap
from PySide6.QtCore import Qt, QProcess, QRectF
from PySide6.QtCore import QTimer

def compress_xdeb(data, method):
    if method == "gzip":
        compressed = gzip.compress(data)
    elif method == "bzip2":
        compressed = bz2.compress(data)
    elif method == "lzma":
        compressed = lzma.compress(data)
    elif method == "zstd":
        cctx = zstd.ZstdCompressor()
        compressed = cctx.compress(data)
    else:
        raise ValueError("Unknown compression")
    header = b"XDEB\x00" + method.encode().ljust(8, b"\x00")
    return header + compressed

def decompress_xdeb(xdeb_bytes):
    if not xdeb_bytes.startswith(b"XDEB\x00"):
        raise ValueError("Not an xdeb file")
    method = xdeb_bytes[5:13].rstrip(b"\x00").decode()
    payload = xdeb_bytes[13:]
    if method == "gzip":
        return gzip.decompress(payload)
    elif method == "bzip2":
        return bz2.decompress(payload)
    elif method == "lzma":
        return lzma.decompress(payload)
    elif method == "zstd":
        dctx = zstd.ZstdDecompressor()
        return dctx.decompress(payload)
    else:
        raise ValueError("Unknown compression")

class WelcomePage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("Welcome. Today, you're about to experience something truly remarkable.")
        self.setSubTitle("We're here to make installing packages not just easy, but magical.")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 10)
        layout.setSpacing(16)

        label = QLabel(
            "<b>Package Wizard</b> isn't just a tool. It's a new way to empower your system.<br><br>"
            "Click <b>Next</b> and let's make something extraordinary together."
        )
        label.setWordWrap(True)
        label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        label.setStyleSheet("font-size: 13px;")
        layout.addWidget(label)

        layout.addStretch(1)
        watermark = QLabel("Package Wizard © 2025")
        watermark.setAlignment(Qt.AlignRight | Qt.AlignBottom)
        watermark.setStyleSheet("color: #888; font-size: 10px; margin-top: 0px;")
        layout.addWidget(watermark)

class ReadmePage(QWizardPage):
    def __init__(self, readme_content):
        super().__init__()
        self.setProperty("class", "packagewizard")
        self.setTitle("README: The Story Behind the Package")
        self.setSubTitle("Take a moment to discover what's inside. Every detail matters.")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 10)
        layout.setSpacing(12)

        def is_dark_mode():
            pal = QApplication.instance().palette()
            return pal.color(QPalette.Window).value() < 128
        dark_mode = is_dark_mode()

        lines = readme_content.splitlines()
        if lines and lines[0].strip() == "":
            lines = lines[1:]

        from PySide6.QtWidgets import QTextEdit
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setFont(QFont("Monospace", 6))
        text_edit.setLineWrapMode(QTextEdit.WidgetWidth)
        if dark_mode:
            bg = "#232629"
            fg = "#e0e0e0"
            border = "#444"
            hr_dark = "#666"
            hr_light = "#888"
        else:
            bg = "#fafbfc"
            fg = "#222"
            border = "#d0d0d0"
            hr_dark = "#888"
            hr_light = "#bbb"
        text_edit.setStyleSheet(f"""
            QTextEdit {{
                background: {bg};
                color: {fg};
                border: 1px solid {border};
                border-radius: 6px;
                padding: 4px 6px 4px 6px;
                margin: 0;
                font-size: 9pt;
                scrollbar-policy: auto;
            }}
            QTextEdit QScrollBar:vertical,
            QTextEdit QScrollBar:horizontal {{
                width: 7px;
                height: 7px;
                background: transparent;
                margin: 0px;
                opacity: 0;
                transition: opacity 0.2s;
            }}
            QTextEdit:hover QScrollBar:vertical,
            QTextEdit:hover QScrollBar:horizontal {{
                opacity: 1;
            }}
            QTextEdit QScrollBar::handle:vertical {{
                background: #bbb;
                min-height: 20px;
                border-radius: 3px;
            }}
            QTextEdit QScrollBar::add-line:vertical,
            QTextEdit QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            QTextEdit QScrollBar::handle:horizontal {{
                background: #bbb;
                min-width: 20px;
                border-radius: 3px;
            }}
            QTextEdit QScrollBar::add-line:horizontal,
            QTextEdit QScrollBar::sub-line:horizontal {{
                width: 0px;
            }}
        """)

        html_lines = []
        for idx, line in enumerate(lines):
            if re.fullmatch(r"\s*={3,}\s*", line):
                continue
            elif re.fullmatch(r"\s*-{3,}\s*", line):
                html_lines.append(f"<div style='margin:6px 0 6px 0'><hr style='margin:0;border:0;border-top:1px dashed {hr_light};'></div>")
            elif (
                idx > 0 and idx < len(lines) - 1 and
                (
                    (re.fullmatch(r"\s*={3,}\s*", lines[idx-1]) and re.fullmatch(r"\s*={3,}\s*", lines[idx+1])) or
                    (re.fullmatch(r"\s*-{3,}\s*", lines[idx-1]) and re.fullmatch(r"\s*-{3,}\s*", lines[idx+1]))
                )
            ):
                safe_line = (
                    line.replace("&", "&amp;")
                        .replace("<", "&lt;")
                        .replace(">", "&gt;")
                )
                html_lines.append(f"<div align='center'><span style='font-weight:bold;font-size:9pt;color:{fg}'>{safe_line}</span></div>")
            elif re.fullmatch(r"[A-Z0-9 .:_-]{3,}", line.strip()) and line.strip() == line.strip().upper():
                safe_line = (
                    line.replace("&", "&amp;")
                        .replace("<", "&lt;")
                        .replace(">", "&gt;")
                )
                html_lines.append(f"<span style='font-weight:bold;font-size:8.5pt;text-align:center;display:block;color:{fg}'>{safe_line}</span><br>")
            else:
                safe_line = (
                    line.replace("&", "&amp;")
                        .replace("<", "&lt;")
                        .replace(">", "&gt;")
                )
                html_lines.append(f"<span style='color:{fg}'>{safe_line}</span><br>")
        html = (
            f"<div style='font-family:monospace;font-size:9pt;line-height:1.18;margin:0;padding:0;color:{fg};background:{bg};'>"
            + "".join(html_lines) +
            "</div>"
        )
        text_edit.setHtml(html)

        label = QLabel("Here's your backstage pass. Dive in:")
        label.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(label)
        layout.addWidget(text_edit, stretch=1)
        text_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        watermark = QLabel("Package Wizard © 2025")
        watermark.setAlignment(Qt.AlignRight | Qt.AlignBottom)
        watermark.setStyleSheet("color: #888; font-size: 10px; margin-top: 0px;")
        layout.addWidget(watermark)

class PackagePage(QWizardPage):
    def __init__(self, deb_dir):
        super().__init__()
        self.setTitle("Package Discovery")
        self.setSubTitle("Here's what we've uncovered for you—each package, crafted for excellence.")
        self.deb_dir = deb_dir
        self.packages = {}
        self.depends = {}
        self.parents = []
        self.deb_files_to_install = []
        self.metadata = {}

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 10)
        main_layout.setSpacing(12)

        h_layout = QHBoxLayout()
        h_layout.setSpacing(24)  # lebih lebar jarak antar kolom

        self.result_list = QListWidget()
        self.result_list.setStyleSheet("""
            font-size: 12px;
            margin-right: 0px;
        """)
        self.result_list.setMinimumWidth(220)
        self.result_list.setMaximumWidth(320)
        h_layout.addWidget(self.result_list, stretch=1)

        # Ganti QLabel dengan QTextEdit agar metadata lebih rapi
        from PySide6.QtWidgets import QTextEdit
        self.meta_view = QTextEdit()
        self.meta_view.setReadOnly(True)
        self.meta_view.setFont(QFont("Monospace", 10))
        self.meta_view.setStyleSheet("""
            QTextEdit {
                background: #fafbfc;
                color: #222;
                border: 1px solid #d0d0d0;
                border-radius: 6px;
                padding: 10px 14px 10px 14px;
                margin-left: 0px;
                font-size: 10pt;
            }
        """)
        self.meta_view.setMinimumWidth(320)
        self.meta_view.setMaximumWidth(600)
        self.meta_view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        h_layout.addWidget(self.meta_view, stretch=2)

        main_layout.addWidget(QLabel("Packages ready to transform your experience:"))
        main_layout.addLayout(h_layout)

        watermark = QLabel("Package Wizard © 2025")
        watermark.setAlignment(Qt.AlignRight | Qt.AlignBottom)
        watermark.setStyleSheet("color: #888; font-size: 10px;")
        main_layout.addWidget(watermark)

        self.result_list.currentItemChanged.connect(self.show_metadata)

    def initializePage(self):
        self.result_list.clear()
        self.meta_view.clear()
        if not self.deb_dir or not os.path.exists(self.deb_dir):
            self.setFinalPage(True)
            self.setTitle("Error")
            self.setSubTitle("DEBS folder not found.")
            return

        deb_files = [f for f in os.listdir(self.deb_dir) if f.endswith(".deb")]

        if not deb_files:
            self.setFinalPage(True)
            self.setTitle("Error")
            self.setSubTitle("No .deb files found in DEBS folder.")
            return

        self.packages.clear()
        self.depends.clear()
        self.parents.clear()
        self.deb_files_to_install.clear()
        self.metadata.clear()

        for deb_filename in deb_files:
            path = os.path.join(self.deb_dir, deb_filename)
            self.deb_files_to_install.append(path)
            try:
                fields = ["Package", "Version", "Architecture", "Maintainer", "Description", "Depends"]
                pkg_info = {}
                for field in fields:
                    try:
                        value = subprocess.check_output(
                            ["dpkg-deb", "-f", path, field], text=True
                        ).strip()
                        pkg_info[field] = value
                    except Exception:
                        pkg_info[field] = ""
                pkg = pkg_info.get("Package", "Unknown")
                dep_str = pkg_info.get("Depends", "")
                dep_list = [d.split()[0].strip() for d in dep_str.replace("(", "").replace(")", "").split(",")] if dep_str else []
                self.packages[pkg] = deb_filename
                self.depends[pkg] = dep_list
                self.metadata[pkg] = pkg_info
            except Exception as e:
                QMessageBox.warning(self, "Scan Error", f"Error scanning {deb_filename}: {e}")

        all_deps = {d for lst in self.depends.values() for d in lst}
        self.parents = [p for p in self.packages if p not in all_deps]

        for pkg, filename in self.packages.items():
            item_text = f"{pkg}"
            item = QListWidgetItem(item_text)
            self.result_list.addItem(item)

        if self.result_list.count() > 0:
            self.result_list.setCurrentRow(0)

    def show_metadata(self, current, previous):
        if not current:
            self.meta_view.clear()
            return
        pkg = current.text()
        meta = self.metadata.get(pkg, {})
        desc = meta.get("Description", "")
        # Format metadata dengan HTML agar lebih rapi
        info = (
            f"<b>Package:</b> <span style='color:#0078d7'>{meta.get('Package','')}</span><br>"
            f"<b>Version:</b> <span style='color:#444'>{meta.get('Version','')}</span><br>"
            f"<b>Architecture:</b> <span style='color:#444'>{meta.get('Architecture','')}</span><br>"
            f"<b>Maintainer:</b> <span style='color:#444'>{meta.get('Maintainer','')}</span><br>"
            f"<b>Depends:</b> <span style='color:#444'>{meta.get('Depends','').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')}</span><br>"
            f"<b>Description:</b> <span style='color:#444'>{desc.replace(chr(10), '<br>')}</span>"
        )
        self.meta_view.setHtml(info)

class CircularProgressBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._value = 0
        self._min = 0
        self._max = 100
        self._thickness = 8
        self._color = QColor("#0078d7")
        self._bg_color = QColor("#e0e0e0")
        self._text_color = QColor("#222")
        self.setFixedSize(200, 200)

    def setRange(self, minval, maxval):
        self._min = minval
        self._max = maxval
        self.update()

    def setValue(self, val):
        self._value = val
        self.update()

    def value(self):
        return self._value

    def setStyleSheet(self, style):
        pass

    def paintEvent(self, event):
        size = min(self.width(), self.height())
        margin = self._thickness // 2 + 10
        rect = QRectF(margin, margin, self.width() - 2*margin, self.width() - 2*margin)
        start_angle = 90 * 16
        span_angle = -int(360 * 16 * (self._value - self._min) / (self._max - self._min))

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        pen = QPen(self._bg_color, self._thickness)
        painter.setPen(pen)
        painter.drawEllipse(rect)
        pen.setColor(self._color)
        painter.setPen(pen)
        painter.drawArc(rect, start_angle, span_angle)
        painter.setPen(self._text_color)
        painter.setFont(QFont("Arial", 32, QFont.Bold))
        percent = int((self._value - self._min) / (self._max - self._min) * 100)
        painter.drawText(rect, Qt.AlignCenter, f"{percent}%")

class InstallPage(QWizardPage):
    def __init__(self, deb_files_getter):
        super().__init__()
        self.setTitle("Installation: The Next Leap")
        self.setSubTitle("We're bringing your vision to life. This step needs your trust—administrator privileges required.")
        self.deb_files_getter = deb_files_getter

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 10)
        main_layout.setSpacing(12)

        self.center_widget = QWidget()
        center_layout = QVBoxLayout(self.center_widget)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(12)

        self.progress_wrapper = QWidget()
        progress_wrapper_layout = QVBoxLayout(self.progress_wrapper)
        progress_wrapper_layout.setContentsMargins(0, 0, 0, 0)
        progress_wrapper_layout.setSpacing(0)
        self.progress = CircularProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        progress_wrapper_layout.addWidget(self.progress, alignment=Qt.AlignHCenter)
        progress_wrapper_layout.addStretch(1)
        self.progress_wrapper.setMaximumHeight(260)
        self.progress_wrapper.setMinimumHeight(220)

        self.log_viewer = QPlainTextEdit()
        self.log_viewer.setReadOnly(True)
        self.log_viewer.setFont(QFont("Monospace", 9))
        self.log_viewer.setVisible(False)
        self.log_viewer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.log_viewer.setMinimumHeight(220)
        self.log_viewer.setMaximumHeight(320)

        center_layout.addWidget(self.progress_wrapper, alignment=Qt.AlignVCenter)
        center_layout.addWidget(self.log_viewer, stretch=1)

        main_layout.addWidget(self.center_widget, stretch=1)

        bottom_widget = QWidget()
        bottom_layout = QHBoxLayout(bottom_widget)
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        bottom_layout.setSpacing(0)

        bottom_layout.addItem(QSpacerItem(40, 20, QSizePolicy.Expanding, QSizePolicy.Minimum))

        self.toggle_log_btn = QPushButton("Show Terminal Output")
        self.toggle_log_btn.setCheckable(True)
        self.toggle_log_btn.setChecked(False)
        self.toggle_log_btn.clicked.connect(self.toggle_log_viewer)
        bottom_layout.addWidget(self.toggle_log_btn, alignment=Qt.AlignRight)

        self.fixrun_btn = QPushButton("FixRun")
        self.fixrun_btn.setVisible(False)
        self.fixrun_btn.clicked.connect(self.run_fixrun)
        bottom_layout.addWidget(self.fixrun_btn, alignment=Qt.AlignRight)

        main_layout.addWidget(bottom_widget)
        main_layout.setStretch(0, 1)
        main_layout.setStretch(1, 0)

        self.proc = None
        self._is_complete = False

    def toggle_log_viewer(self):
        visible = self.toggle_log_btn.isChecked()
        self.log_viewer.setVisible(visible)
        self.progress_wrapper.setVisible(not visible)
        if visible:
            self.log_viewer.setMaximumHeight(16777215)
        else:
            self.log_viewer.setMaximumHeight(320)
        self.toggle_log_btn.setText("Hide Terminal Output" if visible else "Show Terminal Output")

    def initializePage(self):
        back_btn = self.wizard().button(QWizard.BackButton)
        if back_btn:
            back_btn.setEnabled(False)
            back_btn.hide()

        self.progress_wrapper.setVisible(True)
        self.progress.setValue(0)
        self.log_viewer.clear()
        self._is_complete = False

        for btn in [QWizard.NextButton, QWizard.FinishButton, QWizard.BackButton, QWizard.CancelButton]:
            self.wizard().button(btn).setEnabled(False)

        cancel_btn = self.wizard().button(QWizard.CancelButton)
        if cancel_btn:
            cancel_btn.setEnabled(False)
            cancel_btn.setVisible(False)

        self.log_viewer.setVisible(False)
        self.progress_wrapper.setVisible(True)
        self.toggle_log_btn.setChecked(False)
        self.toggle_log_btn.setText("Show Terminal Output")

        deb_files = self.deb_files_getter()
        if not deb_files:
            self.log_viewer.setPlainText("No .deb files were found to install.")
            self.progress.setVisible(False)
            self._is_complete = True
            return

        # Tampilkan wizard dulu, lalu mulai proses mount+dpkg setelah UI benar-benar tampil
        QTimer.singleShot(1, lambda: self.start_mount_and_dpkg(deb_files))

    def start_mount_and_dpkg(self, deb_files):
        deb_dir = None
        if deb_files:
            deb_dirs = set(os.path.dirname(f) for f in deb_files)
            if len(deb_dirs) == 1:
                deb_dir = deb_dirs.pop()
            else:
                deb_dir = os.path.dirname(deb_files[0])

        mount_point = "/mnt/pkgwiz-debs"
        deb_files_in_mount = [os.path.join(mount_point, os.path.basename(f)) for f in deb_files]

        # Jangan clear log di sini, cukup tambahkan log baru
        self.log_viewer.insertPlainText("Preparing installation...\n")
        self.log_viewer.insertPlainText(f"Running installation script with pkexec (password will be asked once):\n")
        QApplication.processEvents()

        # Ganti dpkg -i menjadi dpkg -i --refuse-downgrade
        script_content = f"""#!/bin/bash
set -e
mkdir -p "{mount_point}"
umount "{mount_point}" 2>/dev/null || true
mount --bind "{deb_dir}" "{mount_point}"
dpkg -i --refuse-downgrade {' '.join(f'"{f}"' for f in deb_files_in_mount)}
umount "{mount_point}"
"""
        fd, script_path = tempfile.mkstemp(suffix=".sh", prefix="pkgwiz-install-")
        with os.fdopen(fd, "w") as f:
            f.write(script_content)
        os.chmod(script_path, 0o755)

        self.log_viewer.insertPlainText(f"pkexec bash {script_path}\n")
        QApplication.processEvents()

        self.proc = QProcess(self)
        self.proc.setProcessChannelMode(QProcess.MergedChannels)
        self.proc.readyReadStandardOutput.connect(self.on_ready_read)
        self.proc.readyReadStandardError.connect(self.on_ready_read)
        self.proc.finished.connect(lambda code, status: self.on_process_finished_cleanup_script(code, status, script_path))
        self.proc.start("pkexec", ["bash", script_path])

    def on_ready_read(self):
        if self.proc:
            data = self.proc.readAllStandardOutput().data().decode(errors="ignore")
            if not data:
                data = self.proc.readAllStandardError().data().decode(errors="ignore")
            self.log_viewer.insertPlainText(data)
            QApplication.processEvents()
            last_progress = None
            for line in data.splitlines():
                m = re.search(r"Progress:\s*(\d{1,3})%", line)
                if m:
                    last_progress = int(m.group(1))
                else:
                    m2 = re.match(r"^\s*(\d{1,3})%", line)
                    if m2:
                        last_progress = int(m2.group(1))
                if "Unpacking" in line or "Setting up" in line:
                    if "Unpacking" in line:
                        last_progress = min(50, self.progress.value() + 10)
                    elif "Setting up" in line:
                        last_progress = min(100, self.progress.value() + 50)
            if last_progress is not None:
                self.progress.setValue(last_progress)
            else:
                cur = self.progress.value()
                if cur < 99:
                    self.progress.setValue(cur + 1)
            QApplication.processEvents()

    def on_process_finished_cleanup_script(self, exit_code, exit_status, script_path):
        try:
            os.remove(script_path)
        except Exception:
            pass
        self.on_process_finished(exit_code, exit_status)

    def on_process_finished(self, exit_code, exit_status):
        self._is_complete = True

        self.wizard()._disable_close = False

        back_btn = self.wizard().button(QWizard.BackButton)
        if back_btn:
            back_btn.setEnabled(False)
            back_btn.hide()

        cancel_btn = self.wizard().button(QWizard.CancelButton)
        if cancel_btn:
            cancel_btn.setEnabled(False)
            cancel_btn.setVisible(False)

        if exit_code == 0:
            self.progress.setValue(100)
            self.log_viewer.appendPlainText("\n--- Installation successful! ---")
            self.setFinalPage(True)
            self.wizard()._disable_all_buttons()
            QTimer.singleShot(500, self.wizard()._enable_finish_only)
            QTimer.singleShot(600, self.wizard().next)
            self.fixrun_btn.setVisible(False)
        else:
            self.progress.setStyleSheet("QProgressBar::chunk { background-color: #d9534f; }")
            self.log_viewer.appendPlainText(f"\n--- Installation failed (Exit Code: {exit_code}) ---")
            self.wizard().button(QWizard.NextButton).setEnabled(False)
            self.wizard().button(QWizard.FinishButton).setEnabled(False)
            self.fixrun_btn.setVisible(True)

    def run_fixrun(self):
        try:
            subprocess.Popen(["fixrun"])
        except Exception as e:
            QMessageBox.warning(self, "FixRun Error", f"Could not launch fixrun: {e}")

    def isComplete(self):
        return self._is_complete

class FinishPage(QWizardPage):
    def __init__(self):
        super().__init__()
        self.setTitle("You Did It. Welcome to the Future.")
        self.setSubTitle("Every selected package is now part of your system. Excellence, delivered.")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 10)
        layout.setSpacing(16)

        label = QLabel(
            "<b>Congratulations!</b><br><br>"
            "You've just made your system better than ever.<br>"
            "Go ahead—close this wizard and enjoy what's next."
        )
        label.setWordWrap(True)
        label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        label.setStyleSheet("font-size: 13px;")
        layout.addWidget(label)

        layout.addStretch(1)
        watermark = QLabel("Package Wizard © 2025")
        watermark.setAlignment(Qt.AlignRight | Qt.AlignBottom)
        watermark.setStyleSheet("color: #888; font-size: 10px; margin-top: 0px;")
        layout.addWidget(watermark)

class ScanWizard(QWizard):
    def __init__(self, archive_path):
        super().__init__()
        self.archive_path = archive_path
        self.tmpdir = tempfile.mkdtemp(prefix="pkgwiz-")
        self.deb_dir = None
        self.readme_content = "README file not found in the archive."

        self.setWindowTitle("Package Wizard")
        icon_path = Path(__file__).parent / "icon.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))
        else:
            kde_icon = QIcon.fromTheme("application-x-deb")
            if not kde_icon.isNull():
                self.setWindowIcon(kde_icon)

        self.icon_path = None
        self.banner_path = None
        self.logo_path = None
        self.watermark_path = None
        self._extract_archive_and_assets()

        self._package_page = PackagePage(self.deb_dir)
        self.addPage(WelcomePage())
        self.addPage(ReadmePage(self.readme_content))
        self.addPage(self._package_page)
        self._install_page = InstallPage(lambda: self._package_page.deb_files_to_install)
        self.addPage(self._install_page)
        self._finish_page = FinishPage()
        self.addPage(self._finish_page)

        self.resize(700, 520)

        # Disable maximize on X11 and Wayland
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, False)
        self.setMaximumSize(self.width(), self.height())

        screen = QApplication.primaryScreen()
        if screen:
            screen_geometry = screen.availableGeometry()
            x = screen_geometry.x() + (screen_geometry.width() - self.width()) // 2
            y = screen_geometry.y() + (screen_geometry.height() - self.height()) // 2
            self.move(x, y)

        self._disable_close = False

        self.setOption(QWizard.NoBackButtonOnStartPage, True)
        self.setOption(QWizard.NoBackButtonOnLastPage, True)
        self.setOption(QWizard.DisabledBackButtonOnLastPage, True)

        back_btn = self.button(QWizard.BackButton)
        if back_btn:
            back_btn.setEnabled(False)
            back_btn.hide()

        self.setWizardStyle(QWizard.ModernStyle)
        if self.banner_path and os.path.exists(self.banner_path):
            self.setPixmap(QWizard.BannerPixmap, QPixmap(self.banner_path))
        if self.logo_path and os.path.exists(self.logo_path):
            self.setPixmap(QWizard.LogoPixmap, QPixmap(self.logo_path))
        if self.watermark_path and os.path.exists(self.watermark_path):
            self.setPixmap(QWizard.WatermarkPixmap, QPixmap(self.watermark_path))

        if self.icon_path and os.path.exists(self.icon_path):
            self.setWindowIcon(QIcon(self.icon_path))
        elif self.banner_path and os.path.exists(self.banner_path):
            self.setWindowIcon(QIcon(self.banner_path))

    def _extract_archive_and_assets(self):
        try:
            with tarfile.open(self.archive_path, "r:gz") as tar:
                for member in tar.getmembers():
                    name = os.path.basename(member.name).lower()
                    if "readme" in name and member.isfile():
                        fileobj = tar.extractfile(member)
                        if fileobj:
                            self.readme_content = fileobj.read().decode("utf-8", errors="ignore")
                        break
                for member in tar.getmembers():
                    lower_name = os.path.basename(member.name).lower()
                    if lower_name in ("icon.png", "icon.jpg", "icon.jpeg", "icon.svg"):
                        tar.extract(member, path=self.tmpdir)
                        self.icon_path = os.path.join(self.tmpdir, member.name)
                    elif lower_name in ("banner.png", "banner.jpg", "banner.jpeg"):
                        tar.extract(member, path=self.tmpdir)
                        self.banner_path = os.path.join(self.tmpdir, member.name)
                    elif lower_name in ("logo.png", "logo.jpg", "logo.jpeg"):
                        tar.extract(member, path=self.tmpdir)
                        self.logo_path = os.path.join(self.tmpdir, member.name)
                    elif lower_name in ("watermark.png", "watermark.jpg", "watermark.jpeg"):
                        tar.extract(member, path=self.tmpdir)
                        self.watermark_path = os.path.join(self.tmpdir, member.name)
                for member in tar.getmembers():
                    if "DEBS/" in member.name:
                        tar.extract(member, path=self.tmpdir)
                for root, dirs, _ in os.walk(self.tmpdir):
                    if "DEBS" in dirs:
                        self.deb_dir = os.path.join(root, "DEBS")
                        break

        except FileNotFoundError:
            self.readme_content = f"Error: Archive file not found at {self.archive_path}"
        except tarfile.TarError as e:
            self.readme_content = f"Error: Could not read archive file. It might be corrupted.\n\nDetails: {e}"
        except Exception as e:
            self.readme_content = f"An unexpected error occurred during extraction: {e}"

    def closeEvent(self, event):
        if getattr(self, "_disable_close", False):
            event.ignore()
        else:
            self.cleanup()
            event.accept()

    def cleanup(self):
        if self.tmpdir and os.path.exists(self.tmpdir):
            shutil.rmtree(self.tmpdir)

    def reject(self):
        if getattr(self, "_disable_close", False):
            return
        self.cleanup()
        super().reject()

    def _center_window(self):
        screen = self.window().screen() or QApplication.primaryScreen()
        if screen:
            screen_geometry = screen.availableGeometry()
            x = screen_geometry.x() + (screen_geometry.width() - self.width()) // 2
            y = screen_geometry.y() + (screen_geometry.height() - self.height()) // 2
            self.move(x, y)

    def nextId(self):
        current_page = self.currentPage()
        if isinstance(current_page, InstallPage) and not current_page._is_complete:
            return -1
        return super().nextId()

    def _disable_all_buttons(self):
        for btn in [QWizard.NextButton, QWizard.FinishButton, QWizard.BackButton, QWizard.CancelButton]:
            button = self.button(btn)
            if button:
                button.setEnabled(False)
                button.setVisible(True)

    def _enable_finish_only(self):
        self._disable_all_buttons()
        btn = self.button(QWizard.FinishButton)
        if btn:
            btn.setEnabled(True)
            btn.setVisible(True)

def main():
    if len(sys.argv) < 2:
        print("Usage: packagewizard <path_to_package.xdeb>")
        sys.exit(1)

    app = QApplication(sys.argv)
    app.setApplicationName("Package Wizard")
    app.setDesktopFileName("packagewizard")
    try:
        from PySide6.QtWidgets import QStyleFactory
        system_style = QApplication.style().objectName()
        if system_style:
            app.setStyle(QStyleFactory.create(system_style))
    except Exception:
        pass
    try:
        import ctypes
        ctypes.pythonapi.PyCapsule_GetPointer
        from PySide6.QtWidgets import QWidget
        QWidget().winId()
        app.setProperty("windowClass", "packagewizard")
    except Exception:
        pass

    icon_path = Path(__file__).parent / "icon.png"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))
    else:
        kde_icon = QIcon.fromTheme("application-x-deb")
        if not kde_icon.isNull():
            app.setWindowIcon(kde_icon)

    archive_path = sys.argv[1]
    if not os.path.exists(archive_path):
        if QApplication.instance() is None:
            _app = QApplication(sys.argv)
        QMessageBox.critical(None, "Error", f"File not found: {archive_path}")
        sys.exit(1)

    wizard = ScanWizard(archive_path)
    icon_path = Path(__file__).parent / "icon.png"
    if icon_path.exists():
        icon = QIcon(str(icon_path))
    else:
        icon = QIcon.fromTheme("application-x-deb")
    wizard.setWindowIcon(icon)

    wizard.show()
    QTimer.singleShot(0, wizard._center_window)
    ret = app.exec()
    wizard.cleanup()
    sys.exit(ret)

if __name__ == "__main__":
    main()
