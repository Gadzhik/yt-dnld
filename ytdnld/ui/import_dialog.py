"""Import folders that were already downloaded."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
                               QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)

from .. import archive as arch
from ..config import Settings
from ..i18n import tr
from ..importer import SCRIPT_EXT, ImportResult, scan, walk_files
from ..project import DATA_DIR, Project
from .project_dialog import ProjectDialog


def looks_like_project(folder: Path) -> bool:
    if Project.exists_in(folder):
        return True
    for f in walk_files(folder, max_depth=2):
        if f.suffix.lower() in SCRIPT_EXT or (f.suffix.lower() == ".txt" and arch.is_archive_file(f)):
            return True
    return False


class ImportDialog(QDialog):
    def __init__(self, settings: Settings, known: set[str], parent=None):
        super().__init__(parent)
        self.settings = settings
        self.known = known
        self.results: list[ImportResult] = []
        self.setWindowTitle(tr("Import downloaded projects"))
        self.resize(1100, 520)
        lay = QVBoxLayout(self)
        info = QLabel(tr("Add folders with downloaded channels/playlists. yt-dnld finds URLs, yt-dlp archive files, "
                         "the file name template and the update script (also in sub-folders). Review and fix if "
                         "needed (double-click a row)."))
        info.setWordWrap(True)
        lay.addWidget(info)
        row = QHBoxLayout()
        for text, slot in ((tr("Add folder…"), self._add_folder), (tr("Find projects inside a folder…"),
                                                                   self._scan_parent),
                           (tr("Edit…"), self._edit), (tr("Remove from list"), self._remove)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addStretch()
        lay.addLayout(row)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([tr("Import"), tr("Name"), tr("Folder"), tr("Downloads by"),
                                              tr("Sources / archives"), tr("Notes")])
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setWordWrap(True)
        self.table.cellDoubleClicked.connect(lambda *_: self._edit())
        lay.addWidget(self.table)

        bb = QDialogButtonBox()
        ok = bb.addButton(tr("Import checked"), QDialogButtonBox.ButtonRole.AcceptRole)
        bb.addButton(QDialogButtonBox.StandardButton.Cancel)
        ok.clicked.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def add_paths(self, paths: list[Path]) -> None:
        for p in paths:
            p = p.resolve()
            if any(Path(r.project.folder) == p for r in self.results):
                continue
            try:
                self.results.append(scan(p))
            except OSError as e:
                QMessageBox.warning(self, tr("Import"), f"{p}: {e}")
        self._refresh()

    def _add_folder(self) -> None:
        d = QFileDialog.getExistingDirectory(self, tr("Project folder"))
        if d:
            self.add_paths([Path(d)])

    def _scan_parent(self) -> None:
        d = QFileDialog.getExistingDirectory(self, tr("Folder that contains projects"))
        if not d:
            return
        root = Path(d)
        found = [root] if looks_like_project(root) else []
        try:
            found += [x for x in sorted(root.iterdir()) if x.is_dir() and x.name != DATA_DIR and looks_like_project(x)]
        except OSError:
            pass
        if not found:
            QMessageBox.information(self, tr("Import"), tr("No projects (scripts or yt-dlp archives) found."))
        self.add_paths(found)

    def _refresh(self) -> None:
        self.table.setRowCount(len(self.results))
        for i, r in enumerate(self.results):
            p = r.project
            chk = QTableWidgetItem()
            already = str(Path(p.folder)) in self.known
            chk.setCheckState(Qt.CheckState.Unchecked if already else Qt.CheckState.Checked)
            self.table.setItem(i, 0, chk)
            self.table.setItem(i, 1, QTableWidgetItem(p.name))
            self.table.setItem(i, 2, QTableWidgetItem(p.folder))
            mode = tr("yt-dnld") if p.mode == "builtin" else tr("project script")
            if p.mode == "script" and p.script:
                mode += f" ({p.script})"
            self.table.setItem(i, 3, QTableWidgetItem(mode))
            srcs = "\n".join(s.url for s in p.sources) or "—"
            archives = ", ".join(r.archives) or tr("none")
            self.table.setItem(i, 4, QTableWidgetItem(srcs + "\n" + tr("archive: {a}", a=archives)))
            notes = list(r.notes) + ([tr("Already in yt-dnld.")] if already else [])
            self.table.setItem(i, 5, QTableWidgetItem("\n".join(notes)))
        self.table.resizeColumnsToContents()
        for c, w in ((2, 260), (4, 460)):
            self.table.setColumnWidth(c, min(self.table.columnWidth(c), w))
        self.table.resizeRowsToContents()

    def _row(self) -> int:
        rows = self.table.selectionModel().selectedRows()
        return rows[0].row() if rows else -1

    def _edit(self) -> None:
        i = self._row()
        if i < 0:
            return
        dlg = ProjectDialog(self.settings, self.results[i].project, new=False, parent=self)
        if dlg.exec():
            self.results[i].project = dlg.result_projects[0]
            self._refresh()

    def _remove(self) -> None:
        i = self._row()
        if i >= 0:
            del self.results[i]
            self._refresh()

    def selected(self) -> list[Project]:
        return [r.project for i, r in enumerate(self.results)
                if self.table.item(i, 0) and self.table.item(i, 0).checkState() == Qt.CheckState.Checked]
