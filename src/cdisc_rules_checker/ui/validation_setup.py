from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, QTimer, Signal, Slot
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QWidget,
)

from ..domain_validation import (
    DependencyCatalog,
    DomainPreview,
    RelationshipReader,
    conflicting_domains,
    dataset_domain,
    relationship_reader,
    resolve_preview,
)
from ..manifest import SUPPORTED_STANDARD_VERSIONS
from ..models import ValidationRequest


class StudySetup(QScrollArea):
    def __init__(self, initial_source: Path | None) -> None:
        super().__init__()
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setWidgetResizable(True)
        panel = QWidget()
        self.form = QFormLayout(panel)
        self.setWidget(panel)
        self.source_edit = QLineEdit(str(initial_source) if initial_source else "")
        self.source_edit.setPlaceholderText(
            "Select a folder containing XPT/SAS7BDAT files"
        )
        self.form.addRow(
            "SDTM dataset folder",
            self._browse_row(self.source_edit, self._browse_folder),
        )
        self.version_combo = QComboBox()
        self.version_combo.addItems(SUPPORTED_STANDARD_VERSIONS)
        self.version_combo.setCurrentText("3.4")
        self.form.addRow("SDTMIG version", self.version_combo)

        self.optional = QWidget()
        optional_form = QFormLayout(self.optional)
        optional_form.setContentsMargins(0, 0, 0, 0)
        self.define_edit = QLineEdit()
        self.define_edit.setPlaceholderText("Optional Define-XML")
        optional_form.addRow(
            "Define-XML", self._browse_row(self.define_edit, self._browse_define)
        )
        self.ct_edit = QLineEdit()
        self.ct_edit.setPlaceholderText(
            "Optional cache package names, separated by commas"
        )
        optional_form.addRow("CT packages", self.ct_edit)
        self.dictionary_edit = QPlainTextEdit()
        self.dictionary_edit.setMaximumHeight(72)
        self.dictionary_edit.setPlaceholderText(
            "Optional local dictionaries, one TYPE=PATH per line\n"
            "meddra=C:\\Dictionaries\\MedDRA"
        )
        optional_form.addRow("Dictionaries", self.dictionary_edit)
        self.form.addRow(self.optional)

    def _browse_row(self, field: QLineEdit, slot) -> QHBoxLayout:
        row = QHBoxLayout()
        row.addWidget(field, 1)
        button = QPushButton("Browse...")
        button.clicked.connect(slot)
        row.addWidget(button)
        return row

    def _browse_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self, "Select SDTM dataset folder", self.source_edit.text()
        )
        if path:
            self.source_edit.setText(path)

    def _browse_define(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Define-XML", "", "Define-XML (*.xml);;All files (*)"
        )
        if path:
            self.define_edit.setText(path)

    def request(self) -> ValidationRequest:
        define = self.define_edit.text().strip()
        packages = tuple(
            part.strip() for part in self.ct_edit.text().split(",") if part.strip()
        )
        dictionaries = {}
        for number, line in enumerate(
            self.dictionary_edit.toPlainText().splitlines(), 1
        ):
            if not line.strip():
                continue
            name, separator, path = line.partition("=")
            if not separator or not name.strip() or not path.strip():
                raise ValueError(f"Dictionaries line {number} must use TYPE=PATH.")
            dictionaries[name.strip().casefold()] = Path(path.strip())
        return ValidationRequest(
            source_path=Path(self.source_edit.text().strip()),
            standard_version=self.version_combo.currentText(),
            define_xml_path=Path(define) if define else None,
            controlled_terminology=packages,
            dictionary_paths=dictionaries,
        )


class _PreviewSignals(QObject):
    finished = Signal(int, object, str)


class _PreviewTask(QRunnable):
    def __init__(self, revision: int, args: tuple) -> None:
        super().__init__()
        self.revision = revision
        self.args = args
        self.signals = _PreviewSignals()

    def run(self) -> None:
        try:
            preview = resolve_preview(*self.args)
        except (OSError, ValueError) as error:
            self.signals.finished.emit(self.revision, None, str(error))
        else:
            self.signals.finished.emit(self.revision, preview, "")


class SingleDomainSetup(StudySetup):
    readiness_changed = Signal()

    def __init__(
        self,
        initial_source: Path | None,
        catalog: DependencyCatalog,
        rules_revision: str,
        reader: RelationshipReader | None = None,
    ) -> None:
        super().__init__(initial_source)
        self.catalog = catalog
        self.rules_revision = rules_revision
        if reader is None and getattr(sys, "frozen", False):
            reader = self._unconfigured_reader
        self.reader = reader or relationship_reader(Path(sys.executable))
        self.preview: DomainPreview | None = None
        self._generation = 0
        self._scanning = False
        self._task: _PreviewTask | None = None
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(140)
        self._timer.timeout.connect(self._start_preview)

        self.target_combo = QComboBox()
        self.form.insertRow(2, "Target domain", self.target_combo)
        self.status = QLabel()
        self.status.setWordWrap(True)
        file_controls = QHBoxLayout()
        self.show_files = QCheckBox("Review or add files")
        self.reload_button = QPushButton("Refresh files")
        file_controls.addWidget(self.show_files)
        file_controls.addWidget(self.reload_button)
        file_controls.addStretch(1)
        self.form.insertRow(3, file_controls)
        self.files = QListWidget()
        self.files.setObjectName("singleDomainFileList")
        self.files.setMinimumHeight(96)
        self.files.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self.files.hide()
        self.form.insertRow(4, self.files)
        optional_toggle = QCheckBox("Optional inputs")
        self.form.insertRow(5, optional_toggle)
        self.optional.hide()
        optional_toggle.toggled.connect(self.optional.setVisible)
        self.show_files.toggled.connect(self.files.setVisible)
        self.source_edit.textChanged.connect(self._directory_changed)
        self.version_combo.currentTextChanged.connect(self.queue_preview)
        self.target_combo.currentIndexChanged.connect(self.queue_preview)
        self.reload_button.clicked.connect(self.queue_preview)
        self.files.itemChanged.connect(self._update_status)
        self.queue_preview()

    @staticmethod
    def _unconfigured_reader(paths: tuple[Path, ...], anchor: str | None) -> set[str]:
        raise ValueError("The CORE Python runtime is unavailable.")

    def _directory_changed(self) -> None:
        # A target from a different study has to be selected again.
        self.target_combo.blockSignals(True)
        self.target_combo.clear()
        self.target_combo.blockSignals(False)
        self.queue_preview()

    @Slot()
    def queue_preview(self) -> None:
        self._generation += 1
        self.preview = None
        self.files.clear()
        self._timer.stop()
        if self.source_edit.text().strip():
            self.status.setText("Checking study folder…")
            self._timer.start()
        else:
            self.status.setText("Select a study folder, then a target domain.")
        self.readiness_changed.emit()

    def _start_preview(self) -> None:
        if self._scanning or not self.source_edit.text().strip():
            return
        self._scanning = True
        args = (
            Path(self.source_edit.text().strip()).absolute(),
            self.version_combo.currentText(),
            self.target_combo.currentData() or "",
            self.catalog,
            self.rules_revision,
            self.reader,
        )
        self._task = _PreviewTask(self._generation, args)
        self._task.signals.finished.connect(self._preview_finished)
        QThreadPool.globalInstance().start(self._task)

    @Slot(int, object, str)
    def _preview_finished(
        self, generation: int, preview: DomainPreview | None, error: str
    ) -> None:
        self._scanning = False
        self._task = None
        if generation != self._generation:
            self._timer.start()
            return
        if preview is None:
            self.status.setText(f"Could not scan the study folder. {error}")
            return
        self.preview = preview
        self.target_combo.blockSignals(True)
        self.target_combo.clear()
        self.target_combo.addItem("Select a domain", "")
        for domain, _ in preview.available:
            self.target_combo.addItem(domain, domain)
        if preview.target and self.target_combo.findData(preview.target) == -1:
            self.target_combo.addItem(f"{preview.target} (missing)", preview.target)
        self.target_combo.setCurrentIndex(self.target_combo.findData(preview.target))
        self.target_combo.blockSignals(False)
        self._populate_files(preview)
        if preview.manual:
            self.show_files.setChecked(True)
        self._update_status()

    def _populate_files(self, preview: DomainPreview) -> None:
        self.files.blockSignals(True)
        available = sorted(
            preview.available,
            key=lambda group: (
                group[0] != preview.target,
                group[0] not in preview.related,
                group[0],
            ),
        )
        if preview.target:
            for domain, paths in available:
                target = domain == preview.target
                candidate = domain in preview.related
                conflict = bool(conflicting_domains(paths))
                role = "Target" if target else "Related" if candidate else "Optional"
                for path in paths:
                    item = QListWidgetItem(
                        f"{role} · {domain} · {path.name}"
                        + (" (choose files)" if conflict else "")
                    )
                    item.setData(Qt.ItemDataRole.UserRole, path)
                    if target and not conflict:
                        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsUserCheckable)
                    item.setCheckState(
                        Qt.CheckState.Checked
                        if (target or candidate) and not conflict
                        else Qt.CheckState.Unchecked
                    )
                    self.files.addItem(item)
        self.files.blockSignals(False)

    @property
    def selected_paths(self) -> tuple[Path, ...]:
        return tuple(
            self.files.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.files.count())
            if self.files.item(i).checkState() == Qt.CheckState.Checked
        )

    @property
    def ready(self) -> bool:
        if not self.preview or not self.preview.target:
            return False
        paths = self.selected_paths
        return any(
            dataset_domain(path.name) == self.preview.target for path in paths
        ) and not conflicting_domains(paths)

    @Slot()
    def _update_status(self) -> None:
        preview = self.preview
        if preview is None:
            return
        if not preview.target:
            self.status.setText(
                "Select a target domain."
                if preview.available
                else "No recognized SDTM datasets in this folder."
            )
        else:
            paths = self.selected_paths
            related_count = sum(dataset_domain(p.name) != preview.target for p in paths)
            messages = [f"{preview.target} · {related_count} context file(s) selected"]
            messages.extend(preview.warnings)
            missing = preview.omitted(paths)
            if missing:
                messages.append(
                    f"Missing or not selected: {', '.join(missing)}. You can continue. Some checks may be limited."
                )
            if not any(dataset_domain(path.name) == preview.target for path in paths):
                messages.append("Select target files above before running validation.")
            conflicts = conflicting_domains(paths)
            if conflicts:
                messages.append(
                    f"Resolve overlapping selections for {', '.join(sorted(conflicts))}."
                )
            self.status.setText("\n".join(messages))
        self.readiness_changed.emit()

    def request(self) -> ValidationRequest:
        preview = self.preview
        if preview is None or not self.ready:
            raise ValueError(
                "Wait for the file preview and select a readable target without conflicts."
            )
        paths = self.selected_paths
        return replace(
            super().request(),
            domain=preview.target,
            single_domain=True,
            selected_dataset_paths=paths,
            available_domains=tuple(domain for domain, _ in preview.available),
            missing_domains=preview.omitted(paths),
            coverage_warnings=preview.warnings,
        )
