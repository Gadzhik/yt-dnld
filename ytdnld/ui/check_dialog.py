"""Results of "Check for new videos": what was found and what to download."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QHeaderView, QLabel, QMessageBox, QTreeWidget, QTreeWidgetItem,
                               QVBoxLayout)

from ..catalog import SKIPPED, Catalog
from ..i18n import tr
from ..jobs import CheckJob
from ..project import Project

ROLE = Qt.ItemDataRole.UserRole


def _has_checkbox(item: QTreeWidgetItem) -> bool:
    return item.data(0, Qt.ItemDataRole.CheckStateRole) is not None


class CheckDialog(QDialog):
    """After exec(): self.plan is a list of (project, {url: [videos]} | None for "run the script")."""

    def __init__(self, checks: list[CheckJob], unchecked: list[Project], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Check for new videos"))
        self.resize(950, 620)
        self.plan: list[tuple[Project, dict | None]] = []
        self.as_audio = False  # download the plan as audio, in each project's audio format
        lay = QVBoxLayout(self)
        total = sum(c.new_count for c in checks)
        with_new = sum(1 for c in checks if c.new_count)
        lay.addWidget(QLabel(tr("<b>New videos: {total}</b> in {with_new} of {n} projects. Titles of all found videos "
                                "were saved to the project video logs.", total=total, with_new=with_new,
                                n=len(checks))))

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([tr("Project / video"), tr("Date"), tr("Note")])
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.tree)

        for c in sorted(checks, key=lambda c: -c.new_count):
            p = c.project
            script = p.mode == "script"
            top = QTreeWidgetItem([tr("{name} — new: {n}", name=p.name, n=c.new_count), "",
                                   tr("the project script will download: {s}", s=p.script or tr("not set"))
                                   if script else ""])
            top.setData(0, ROLE, ("project", c))
            if c.error:
                top.setText(2, tr("error: {e} (see the job log)", e=c.error))
            if c.new_count:
                top.setCheckState(0, Qt.CheckState.Checked)
            self.tree.addTopLevelItem(top)
            multi = len(c.new) > 1
            for url, vids in c.new.items():
                if not vids:
                    continue
                parent = top
                if multi:
                    parent = QTreeWidgetItem([url, "", tr("new: {n}", n=len(vids))])
                    top.addChild(parent)
                for v in vids:
                    d = v.get("upload_date", "")
                    if len(d) == 8:
                        d = f"{d[:4]}-{d[4:6]}-{d[6:]}"
                    it = QTreeWidgetItem([v.get("title") or v["id"], d,
                                          tr("included in the script run") if script else v["id"]])
                    it.setData(0, ROLE, ("video", url, v))
                    if not script:
                        it.setCheckState(0, Qt.CheckState.Checked)
                    parent.addChild(it)
            top.setExpanded(c.new_count <= 30)
            if multi:
                for i in range(top.childCount()):
                    top.child(i).setExpanded(True)

        for p in unchecked:
            top = QTreeWidgetItem([tr("{name} — cannot be checked", name=p.name), "",
                                   tr("no video URLs; the project script will run: {s}", s=p.script or tr("not set"))])
            top.setData(0, ROLE, ("script_only", p))
            top.setCheckState(0, Qt.CheckState.Checked if p.script else Qt.CheckState.Unchecked)
            self.tree.addTopLevelItem(top)

        self.tree.itemChanged.connect(self._item_changed)

        bb = QDialogButtonBox()
        b_sel = bb.addButton(tr("Download checked"), QDialogButtonBox.ButtonRole.AcceptRole)
        b_all = bb.addButton(tr("Download all new"), QDialogButtonBox.ButtonRole.AcceptRole)
        b_audio = bb.addButton(tr("Download checked as audio"), QDialogButtonBox.ButtonRole.ActionRole)
        b_audio.setToolTip(tr("Only the sound of the checked videos, whatever the project setting is. Projects with "
                              "their own script are left out."))
        b_audio.clicked.connect(self._download_audio)
        b_skip = bb.addButton(tr("Skip checked videos"), QDialogButtonBox.ButtonRole.ActionRole)
        b_close = bb.addButton(tr("Close"), QDialogButtonBox.ButtonRole.RejectRole)
        b_sel.clicked.connect(lambda: self._make_plan(all_new=False))
        b_all.clicked.connect(lambda: self._make_plan(all_new=True))
        b_skip.clicked.connect(self._skip)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        b_close.setDefault(True)  # a stray Enter must never start downloads (only works once bb is in the dialog)
        self.tree.setFocus()
        lay.addWidget(QLabel(tr("“Skip” — these videos will no longer be reported as new (undo in the video log).")))

    def _item_changed(self, item: QTreeWidgetItem, col: int) -> None:
        data = item.data(0, ROLE)
        if col != 0 or not data or data[0] != "project":
            return
        self.tree.blockSignals(True)
        state = item.checkState(0)
        for ch, _d in self._videos_under(item):
            if _has_checkbox(ch):
                ch.setCheckState(0, state)
        self.tree.blockSignals(False)

    def _videos_under(self, top: QTreeWidgetItem):
        stack = [top.child(i) for i in range(top.childCount())]
        while stack:
            ch = stack.pop()
            d = ch.data(0, ROLE)
            if d and d[0] == "video":
                yield ch, d
            stack += [ch.child(i) for i in range(ch.childCount())]

    def _download_audio(self) -> None:
        self.as_audio = True
        self._make_plan(all_new=False)

    def _make_plan(self, all_new: bool) -> None:
        self.plan = []
        for i in range(self.tree.topLevelItemCount()):
            top = self.tree.topLevelItem(i)
            kind, obj = top.data(0, ROLE)
            if kind == "script_only":
                if top.checkState(0) == Qt.CheckState.Checked and not self.as_audio:
                    self.plan.append((obj, None))
                continue
            c: CheckJob = obj
            if not c.new_count:
                continue
            if c.project.mode == "script":
                if not self.as_audio and (all_new or top.checkState(0) != Qt.CheckState.Unchecked):
                    self.plan.append((c.project, None))
                continue
            if all_new:
                self.plan.append((c.project, {url: [] for url, v in c.new.items() if v}))  # [] = all new per archive
                continue
            chosen: dict[str, list[dict]] = {}
            total_by_url = {url: len(v) for url, v in c.new.items()}
            for it, (_k, url, v) in self._videos_under(top):
                if it.checkState(0) == Qt.CheckState.Checked:
                    chosen.setdefault(url, []).append(v)
            if chosen:
                # All new videos of a source selected — download by archive (more robust than by position).
                self.plan.append((c.project, {u: ([] if len(v) == total_by_url[u] else v) for u, v in chosen.items()}))
        if self.as_audio and not self.plan:
            self.as_audio = False
            QMessageBox.information(self, tr("Check for new videos"),
                                    tr("Check at least one video (projects with their own script cannot be "
                                       "downloaded as audio)."))
            return
        self.accept()

    def _skip(self) -> None:
        for i in range(self.tree.topLevelItemCount()):
            top = self.tree.topLevelItem(i)
            kind, obj = top.data(0, ROLE)
            if kind != "project":
                continue
            ids = [d[2]["id"] for it, d in self._videos_under(top)
                   if _has_checkbox(it) and it.checkState(0) == Qt.CheckState.Checked]
            if not ids:
                continue
            cat = Catalog.for_project(obj.project)
            for vid in ids:
                if vid in cat.entries:
                    cat.entries[vid].status = SKIPPED
            cat.save()
            for it, d in list(self._videos_under(top)):
                if d[2]["id"] in ids:
                    it.parent().removeChild(it)
            for url in obj.new:
                obj.new[url] = [v for v in obj.new[url] if v["id"] not in ids]
            top.setText(0, tr("{name} — new: {n}", name=obj.project.name, n=obj.new_count))
