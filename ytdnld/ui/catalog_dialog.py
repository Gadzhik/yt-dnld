"""Project video log: titles, dates, statuses, files."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMenu,
                               QTableWidget, QTableWidgetItem, QVBoxLayout)

from ..catalog import DOWNLOADED, FAILED, NEW, SKIPPED, Catalog, status_label
from ..i18n import tr
from ..project import Project
from .common import open_video_page, reveal_file


class CatalogDialog(QDialog):
    def __init__(self, project: Project, parent=None):
        super().__init__(parent)
        self.project = project
        self.cat = Catalog.for_project(project)
        self.setWindowTitle(tr("Video log — {name}", name=project.name))
        self.resize(1000, 600)
        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Search by title or ID"))
        self.search.textChanged.connect(self._fill)
        self.status = QComboBox()
        self.status.addItem(tr("All"), "")
        for k in (NEW, DOWNLOADED, SKIPPED, FAILED):
            self.status.addItem(status_label(k), k)
        self.status.currentIndexChanged.connect(self._fill)
        self.summary = QLabel()
        row.addWidget(self.search, 1)
        row.addWidget(self.status)
        row.addWidget(self.summary)
        lay.addLayout(row)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([tr("Title"), tr("Date"), tr("Status"), "ID", tr("Found"), tr("File")])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSortingEnabled(True)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._menu)
        self.table.cellDoubleClicked.connect(lambda r, _c: self._open(r))
        lay.addWidget(self.table)
        self._fill()

    def _fill(self) -> None:
        q = self.search.text().lower().strip()
        st = self.status.currentData()
        rows = [e for e in self.cat.entries.values()
                if (not st or e.status == st) and (not q or q in e.title.lower() or q in e.id.lower())]
        rows.sort(key=lambda e: (e.upload_date or "", e.found_at), reverse=True)
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(rows))
        for i, e in enumerate(rows):
            date = e.upload_date
            if len(date) == 8 and date.isdigit():
                date = f"{date[:4]}-{date[4:6]}-{date[6:]}"
            vals = [e.title or tr("(title not known yet — it appears after a check)"), date,
                    status_label(e.status), e.id, e.found_at, e.file]
            for c, v in enumerate(vals):
                it = QTableWidgetItem(v)
                it.setData(Qt.ItemDataRole.UserRole, e.id)
                self.table.setItem(i, c, it)
        self.table.setSortingEnabled(True)
        self.summary.setText(tr("total: {t} · downloaded: {d} · new: {n}", t=len(self.cat.entries),
                                d=self.cat.count(DOWNLOADED), n=self.cat.count(NEW)))

    def _ids(self) -> list[str]:
        return list(dict.fromkeys(self.table.item(i.row(), 0).data(Qt.ItemDataRole.UserRole)
                                  for i in self.table.selectionModel().selectedRows()))

    def _open(self, row: int) -> None:
        e = self.cat.entries.get(self.table.item(row, 0).data(Qt.ItemDataRole.UserRole))
        if e and e.file:
            reveal_file(e.file)
        elif e:
            open_video_page(e.id, e.url)

    def _set_status(self, status: str) -> None:
        for vid in self._ids():
            e = self.cat.entries[vid]
            if e.status != DOWNLOADED:
                e.status = status
        self.cat.save()
        self._fill()

    def _menu(self, pos) -> None:
        ids = self._ids()
        if not ids:
            return
        m = QMenu(self)
        m.addAction(tr("Open video page"), lambda: [open_video_page(i, self.cat.entries[i].url) for i in ids[:10]])
        e = self.cat.entries[ids[0]]
        if e.file:
            m.addAction(tr("Show file"), lambda: reveal_file(e.file))
        m.addSeparator()
        m.addAction(tr("Skip (don't report as new)"), lambda: self._set_status(SKIPPED))
        m.addAction(tr("Report as new again"), lambda: self._set_status(NEW))
        m.exec(self.table.viewport().mapToGlobal(pos))
