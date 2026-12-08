from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QThread, QTimer, Slot
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..domain_validation import DependencyCatalog, relationship_reader
from ..engines import (
    CancellationToken,
    CoreSqlEngineAdapter,
    EngineAdapter,
    FakeEngineAdapter,
)
from ..integration import CdiscIpcClient
from ..models import ValidationFailure, ValidationRequest, ValidationResult
from ..rule_catalog import RuleCatalog
from ..staging import DatasetStager
from .result_explorer import ResultExplorer
from .run_worker import ValidationWorker
from .validation_setup import SingleDomainSetup, StudySetup


class CdiscRulesCheckerWindow(QMainWindow):
    def __init__(
        self,
        *,
        engine: EngineAdapter | None = None,
        stager: DatasetStager | None = None,
        initial_source: Path | None = None,
        initial_domain: str = "",
        ipc_client: CdiscIpcClient | None = None,
        rule_catalog: RuleCatalog | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("CDISC Rules Checker")
        self.resize(1120, 760)
        self.engine = engine or FakeEngineAdapter()
        self.stager = stager or DatasetStager()
        self.ipc_client = ipc_client
        self._thread: QThread | None = None
        self._worker: ValidationWorker | None = None
        self._cancellation: CancellationToken | None = None
        self._diagnostic_lines: list[str] = []
        self._retained_run_dirs: list[Path] = []
        self._results: list[ValidationResult] = []
        self._run_started_at: datetime | None = None
        self._run_status_message = ""
        self._run_scope_label = ""
        self._elapsed_timer = QTimer(self)
        self._elapsed_timer.setInterval(1000)
        self._elapsed_timer.timeout.connect(self._update_elapsed_status)

        page = QWidget()
        page.setObjectName("centralPage")
        layout = QVBoxLayout(page)

        title = QLabel("CDISC Rules Checker")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        using_fake_engine = isinstance(self.engine, FakeEngineAdapter)

        self.setup_tabs = QTabWidget()
        self.full_setup = StudySetup(initial_source)
        self.source_edit = self.full_setup.source_edit
        catalog = DependencyCatalog.load()
        config = (
            self.engine.config
            if isinstance(self.engine, CoreSqlEngineAdapter)
            else None
        )
        self.single_setup = SingleDomainSetup(
            initial_source,
            catalog,
            config.rules_revision if config else catalog.revision,
            relationship_reader(config.python_executable) if config else None,
        )
        self.setup_tabs.addTab(self.full_setup, "Full Study")
        self.setup_tabs.addTab(self.single_setup, "Single Domain")
        self.single_setup.status.hide()

        action_row = QHBoxLayout()
        self.run_button = QPushButton(
            "Run Fake Validation" if using_fake_engine else "Run CORE Validation"
        )
        self.run_button.setDefault(True)
        self.run_button.clicked.connect(self.start_validation)
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_validation)
        self.setup_tabs.currentChanged.connect(self._update_run_button)
        self.single_setup.readiness_changed.connect(self._update_run_button)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        action_row.addWidget(self.run_button)
        action_row.addWidget(self.cancel_button)
        action_row.addWidget(self.progress_bar, 1)

        setup_panel = QWidget()
        setup_panel.setObjectName("validationSetupPanel")
        setup_layout = QVBoxLayout(setup_panel)
        setup_layout.setContentsMargins(0, 0, 0, 0)
        setup_layout.addWidget(self.setup_tabs, 1)
        setup_layout.addWidget(self.single_setup.status)
        setup_layout.addLayout(action_row)

        self.tabs = QTabWidget()
        self.tabs.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored
        )
        self.tabs.setMinimumHeight(235)
        self.history_table = QTableWidget(0, 7)
        self.history_table.setHorizontalHeaderLabels(
            ["Run", "Dataset", "SDTMIG", "Status", "Issues", "Started", "Scope"]
        )
        self.history_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.history_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.history_table.horizontalHeader().setStretchLastSection(True)
        self.tabs.addTab(self.history_table, "Run History")

        self.result_explorer = ResultExplorer(
            rule_catalog=rule_catalog,
            record_location_enabled=self.ipc_client is not None,
        )
        if self.ipc_client is not None:
            self.result_explorer.record_location_requested.connect(
                self.ipc_client.locate_record
            )
            self.ipc_client.location_succeeded.connect(self.statusBar().showMessage)
            self.ipc_client.location_failed.connect(self._location_failed)
        self.tabs.addTab(self.result_explorer, "Results")

        self.diagnostics_edit = QPlainTextEdit()
        self.diagnostics_edit.setReadOnly(True)
        self.diagnostics_edit.setPlaceholderText(
            "Lifecycle diagnostics will appear here. Patient values are not logged."
        )
        self.tabs.addTab(self.diagnostics_edit, "Diagnostics")
        self.history_table.cellClicked.connect(self._history_row_selected)

        self.setup_result_splitter = QSplitter(Qt.Orientation.Vertical)
        self.setup_result_splitter.setObjectName("setupResultSplitter")
        self.setup_result_splitter.addWidget(setup_panel)
        self.setup_result_splitter.addWidget(self.tabs)
        self.setup_result_splitter.setStretchFactor(0, 1)
        self.setup_result_splitter.setStretchFactor(1, 1)
        self.setup_result_splitter.setSizes([360, 500])
        layout.addWidget(self.setup_result_splitter, 1)

        self.setCentralWidget(page)
        self.statusBar().showMessage(
            "Development fake engine ready"
            if using_fake_engine
            else "Developer CORE SQL Engine ready"
        )

    @Slot()
    def _update_run_button(self) -> None:
        single = self.setup_tabs.currentWidget() is self.single_setup
        self.single_setup.status.setVisible(single)
        self.run_button.setEnabled(
            self._thread is None and (not single or self.single_setup.ready)
        )

    @Slot()
    def start_validation(self) -> None:
        if self._thread is not None:
            return
        try:
            request = self._request_from_form()
            request.validate()
        except ValueError as error:
            self.statusBar().showMessage(str(error))
            self._append_diagnostic("request_rejected", str(error))
            return

        cancellation = CancellationToken()
        thread = QThread(self)
        worker = ValidationWorker(self.engine, self.stager, request, cancellation)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.progress_changed.connect(self._progress_changed)
        worker.completed.connect(self._validation_completed)
        worker.cancelled.connect(self._validation_cancelled)
        worker.failed.connect(self._validation_failed)
        worker.finished.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._thread_finished)
        self._thread = thread
        self._worker = worker
        self._cancellation = cancellation
        self._run_started_at = datetime.now().astimezone()
        self._run_status_message = "Preparing validation"
        self._run_scope_label = request.scope_label
        self._elapsed_timer.start()
        self.run_button.setEnabled(False)
        self.full_setup.setEnabled(False)
        self.single_setup.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self._append_diagnostic(
            "run_started",
            f"study={request.source_path.name}; sdtmig={request.standard_version}; scope={request.scope_label}",
        )
        self._update_elapsed_status()
        thread.start()

    @Slot()
    def cancel_validation(self) -> None:
        if self._thread is None:
            return
        self.cancel_button.setEnabled(False)
        self.statusBar().showMessage("Cancelling validation...")
        self._append_diagnostic("cancel_requested", "worker cancellation requested")
        if self._cancellation is not None:
            self._cancellation.cancel()

    @Slot(int, str)
    def _progress_changed(self, percent: int, message: str) -> None:
        self._run_status_message = message
        if percent == 45:
            self.progress_bar.setRange(0, 0)
        elif self.progress_bar.minimum() == 0 and self.progress_bar.maximum() == 0:
            self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(percent)
        self._update_elapsed_status()

    @Slot(object)
    def _validation_completed(self, result: object) -> None:
        if not isinstance(result, ValidationResult):
            self._validation_failed("Worker returned an invalid result object.")
            return
        row = self.history_table.rowCount()
        self.history_table.insertRow(row)
        values = (
            result.run_id[:8],
            result.request.source_path.name,
            result.request.standard_version,
            result.status.value,
            str(result.displayed_issue_count),
            result.started_at.astimezone().strftime("%Y-%m-%d %H:%M:%S"),
            result.request.scope_label,
        )
        for column, value in enumerate(values):
            self.history_table.setItem(row, column, QTableWidgetItem(value))
        if result.engine_id == "development-fake-engine":
            message = (
                "Development fake validation complete; no CDISC rules were executed."
            )
        else:
            message = f"{result.request.scope_label} complete: {result.displayed_issue_count} issue records."
        self.statusBar().showMessage(message)
        self._append_diagnostic(
            "run_completed",
            f"run={result.run_id[:8]}; engine={result.engine_id}; "
            f"issues={result.displayed_issue_count}",
        )
        if result.run_dir is not None:
            self._retained_run_dirs.append(result.run_dir)
        self._results.append(result)
        self.result_explorer.set_result(result)
        self.tabs.setCurrentWidget(self.result_explorer)

    @Slot(int, int)
    def _history_row_selected(self, row: int, _column: int) -> None:
        if 0 <= row < len(self._results):
            self.result_explorer.set_result(self._results[row])
            self.tabs.setCurrentWidget(self.result_explorer)

    @Slot()
    def _validation_cancelled(self) -> None:
        self.statusBar().showMessage("Validation cancelled")
        self._append_diagnostic("run_cancelled", "no report was retained")

    @Slot(object)
    def _validation_failed(self, failure: object) -> None:
        if isinstance(failure, ValidationFailure):
            message = failure.message
            if failure.run_dir is not None:
                self._retained_run_dirs.append(failure.run_dir)
                self._append_run_logs(failure.run_dir)
                self.tabs.setCurrentWidget(self.diagnostics_edit)
        else:
            message = str(failure)
        self.statusBar().showMessage(f"Validation failed: {message}")
        self._append_diagnostic("run_failed", message)

    @Slot()
    def _thread_finished(self) -> None:
        self._elapsed_timer.stop()
        self._run_started_at = None
        self._thread = None
        self._worker = None
        self._cancellation = None
        self.full_setup.setEnabled(True)
        self.single_setup.setEnabled(True)
        self._update_run_button()
        self.cancel_button.setEnabled(False)
        if self.progress_bar.minimum() == 0 and self.progress_bar.maximum() == 0:
            self.progress_bar.setRange(0, 100)

    def _update_elapsed_status(self) -> None:
        if self._run_started_at is None:
            return
        elapsed = int(
            (datetime.now().astimezone() - self._run_started_at).total_seconds()
        )
        hours, remainder = divmod(max(0, elapsed), 3600)
        minutes, seconds = divmod(remainder, 60)
        self.statusBar().showMessage(
            f"{self._run_scope_label} | {self._run_status_message} | Elapsed {hours:02d}:{minutes:02d}:{seconds:02d}"
        )

    def _append_diagnostic(self, event: str, detail: str) -> None:
        timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
        line = f"{timestamp} | {event} | {detail}"
        self._diagnostic_lines.append(line)
        self.diagnostics_edit.setPlainText("\n".join(self._diagnostic_lines))

    def _append_run_logs(self, run_dir: Path) -> None:
        for name in ("core-stdout.log", "core-stderr.log"):
            path = run_dir / "logs" / name
            if not path.is_file():
                continue
            try:
                content = path.read_text(encoding="utf-8", errors="replace").strip()
            except OSError as error:
                content = f"Unable to read {name}: {error}"
            self._diagnostic_lines.append(f"--- {name} ---")
            self._diagnostic_lines.append(content or "(empty)")
        self.diagnostics_edit.setPlainText("\n".join(self._diagnostic_lines))
        self.diagnostics_edit.moveCursor(QTextCursor.MoveOperation.End)

    @Slot(str)
    def _location_failed(self, message: str) -> None:
        self.statusBar().showMessage(f"Source location failed: {message}")
        self._append_diagnostic("location_failed", message)

    def _request_from_form(self) -> ValidationRequest:
        if self.setup_tabs.currentWidget() is self.single_setup:
            return self.single_setup.request()
        return self.full_setup.request()

    def closeEvent(self, event) -> None:
        if self._thread is not None:
            if self._cancellation is not None:
                self._cancellation.cancel()
            self._thread.quit()
            self._thread.wait(2000)
        for run_dir in self._retained_run_dirs:
            self.stager.release_path(run_dir)
        self._retained_run_dirs.clear()
        super().closeEvent(event)
