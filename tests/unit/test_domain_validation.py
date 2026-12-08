from __future__ import annotations

import hashlib
import json
import os
import tempfile
import threading
import time
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from cdisc_rules_checker.domain_validation import (
    DependencyCatalog,
    conflicting_domains,
    dataset_domain,
    resolve_preview,
)
from cdisc_rules_checker.engines import (
    CancellationToken,
    CoreSqlEngineAdapter,
    CoreSqlEngineConfig,
    FakeEngineAdapter,
)
from cdisc_rules_checker.models import (
    RuleOutcome,
    RuleStatus,
    RunStatus,
    ValidationIssue,
    ValidationRequest,
    ValidationResult,
)
from cdisc_rules_checker.staging import DatasetStager, source_digest
from cdisc_rules_checker.ui import CdiscRulesCheckerWindow
from cdisc_rules_checker.ui.result_explorer import DETAIL_PAGE_SIZE, ResultExplorer

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


class _DomainFixtures(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.study = self.root / "study"
        self.study.mkdir()
        self.catalog = DependencyCatalog.load()

    def files(self, *names: str) -> tuple[Path, ...]:
        paths = tuple(self.study / name for name in names)
        for path in paths:
            path.write_bytes(b"synthetic input for application-layer testing")
        return paths

    def preview(self, version="3.4", target="AE", revision=None, reader=None):
        return resolve_preview(
            self.study,
            version,
            target,
            self.catalog,
            revision or self.catalog.revision,
            reader or (lambda *_: set()),
        )


class DomainValidationTests(_DomainFixtures):
    def test_all_target_study_context_is_available_to_dd(self) -> None:
        dd, ex = self.files("dd.xpt", "ex.xpt")
        catalog = DependencyCatalog(
            "r1",
            {
                "3.4": {
                    "DD": {
                        "related": {
                            "EX": {
                                "kind": "study-presence",
                                "core_ids": ["CORE-000739"],
                            }
                        }
                    }
                }
            },
        )
        preview = resolve_preview(
            self.study,
            "3.4",
            "DD",
            catalog,
            "r1",
            lambda *_: set(),
        )
        self.assertEqual(preview.target, "DD")
        self.assertIn("EX", preview.related)
        self.assertEqual(dict(preview.available)["EX"], (ex,))
        self.assertEqual(dict(preview.available)["DD"], (dd,))

    def test_associations_vary_by_sdtmig_and_keep_rule_evidence(self) -> None:
        self.files(
            "ae.xpt",
            "dm.xpt",
            "ds.xpt",
            "suppae.xpt",
            "sv.xpt",
            "ta.xpt",
            "ts.xpt",
            "tv.xpt",
            "relrec.xpt",
            "lb.xpt",
        )
        basic = {"DM", "DS", "SUPPAE", "SV", "TA", "TS", "TV"}
        for version in ("3.2", "3.3", "3.4"):
            with self.subTest(version=version):
                expected = basic | ({"RELREC"} if version == "3.4" else set())
                self.assertEqual(self.preview(version).related, expected)
        self.assertIn(
            "CORE-000766",
            self.catalog.versions["3.4"]["AE"]["related"]["RELREC"]["core_ids"],
        )
        self.assertIn("EX", self.preview(target="DM").related)
        self.assertNotIn("AE", self.preview(target="EX").related)
        mismatch = self.preview(revision="stale")
        self.assertTrue(mismatch.manual)
        self.assertFalse(mismatch.related)
        self.assertIn("revision mismatch", mismatch.warnings[0])

    def test_relationship_lookup_and_missing_inputs(self) -> None:
        ae, relrec, dm, _ = self.files(
            "ae.xpt", "relrec.sas7bdat", "dm.xpt", "suppae.xpt"
        )
        with patch.object(
            self, "_read", create=True, return_value={"AE", "DM", "LB"}
        ) as reader:
            result = self.preview(reader=reader)
            reader.assert_called_once_with((relrec,), "AE")
        self.assertIn("LB", result.omitted((ae, relrec, dm)))
        self.assertNotIn("AE", result.related)
        result = self.preview(target="RELREC", reader=lambda *_: {"AE", "DM"})
        self.assertIn("SUPPAE", result.related)
        self.assertNotIn("RELREC", result.related)
        failed_reader = self.preview(reader=lambda *_: self._unreadable())
        self.assertTrue(
            any("Could not read relationships" in msg for msg in failed_reader.warnings)
        )

    @staticmethod
    def _unreadable():
        raise OSError("synthetic I/O error")

    def test_split_and_format_conflicts(self) -> None:
        first, second, copy, whole, supp = self.files(
            "AE01.XPT", "ae02.sas7bdat", "ae01.sas7bdat", "ae.xpt", "suppae.xpt"
        )
        self.assertEqual(dataset_domain(first.name), "AE")
        self.assertEqual(dataset_domain(supp.name), "SUPPAE")
        self.assertFalse(conflicting_domains((first, second, supp)))
        self.assertEqual(conflicting_domains((first, copy)), {"AE"})
        self.assertEqual(conflicting_domains((first, whole)), {"AE"})
        self.assertEqual(
            self.preview().omitted((first, second)),
            ("DM", "DS", "RELREC", "SUPPAE", "SV", "TA", "TS", "TV"),
        )

    def test_frozen_scope_is_used_for_manifest_digest_and_core_arguments(self) -> None:
        ae, dm, lb = self.files("ae.xpt", "dm.sas7bdat", "lb.xpt")
        original = hashlib.sha256(ae.read_bytes()).digest()
        single = ValidationRequest(
            self.study,
            "3.4",
            domain="AE",
            single_domain=True,
            selected_dataset_paths=(ae, dm),
            missing_domains=("DS",),
        )
        stager = DatasetStager(self.root / "runs")
        job = stager.prepare(single, CancellationToken())
        before = job.source_sha256
        lb.write_bytes(b"changed excluded file")
        self.assertEqual(source_digest(job.request), before)
        manifest = json.loads(job.manifest_path.read_text())
        self.assertEqual(manifest["scope"], "single-sdtm-domain-validation")
        self.assertEqual(manifest["source"]["datasets"], [ae.name, dm.name])
        self.assertEqual(
            [p["role"] for p in manifest["domain_context"]["datasets"]],
            ["target", "context"],
        )
        adapter = CoreSqlEngineAdapter(
            CoreSqlEngineConfig(self.root / "python", self.root / "core.py")
        )
        arguments = adapter.build_command(job, job.output_dir / "report")
        self.assertEqual(
            [
                arguments[i + 1]
                for i, argument in enumerate(arguments)
                if argument == "-dp"
            ],
            [str(ae.resolve()), str(dm.resolve())],
        )
        full = stager.prepare(ValidationRequest(self.study, "3.4"), CancellationToken())
        self.assertEqual(full.request.dataset_paths, (ae, dm, lb))
        self.assertEqual(hashlib.sha256(ae.read_bytes()).digest(), original)
        with self.assertRaisesRegex(ValueError, "target domain"):
            replace(single, selected_dataset_paths=(dm,)).validate()


class DomainUiTests(_DomainFixtures):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def wait_for(self, predicate):
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            self.app.processEvents()
            if predicate():
                return
            time.sleep(0.005)
        self.fail("Timed out waiting for UI state")

    def test_tabs_preserve_state_and_cancel_the_active_run(self) -> None:
        self.files("ae.xpt", "dm.xpt", "lb.xpt")
        window = CdiscRulesCheckerWindow(
            engine=FakeEngineAdapter(step_delay=0.15),
            initial_source=self.study,
            stager=DatasetStager(self.root / "runs"),
        )
        self.addCleanup(window.close)
        single = window.single_setup
        self.assertIs(window.setup_tabs.currentWidget(), window.full_setup)
        window.setup_tabs.setCurrentWidget(single)
        self.wait_for(lambda: single.target_combo.findData("AE") != -1)
        self.assertFalse(window.run_button.isEnabled())

        single.target_combo.setCurrentIndex(single.target_combo.findData("AE"))
        self.wait_for(lambda: window.run_button.isEnabled())
        self.assertIn("Some checks may be limited", single.status.text())
        self.assertEqual(
            [path.name for path in single.selected_paths], ["ae.xpt", "dm.xpt"]
        )
        window.full_setup.version_combo.setCurrentText("3.2")
        window.start_validation()
        window.setup_tabs.setCurrentWidget(window.full_setup)
        self.assertFalse(window.run_button.isEnabled())
        window.cancel_validation()
        self.wait_for(lambda: window._thread is None)
        self.assertEqual(window.history_table.rowCount(), 0)
        window.setup_tabs.setCurrentWidget(single)
        self.assertEqual(single.target_combo.currentData(), "AE")
        self.assertEqual(single.version_combo.currentText(), "3.4")
        self.assertEqual(window.full_setup.version_combo.currentText(), "3.2")
        (self.study / "ae.xpt").unlink()
        single.queue_preview()
        self.wait_for(lambda: "No readable files" in single.status.text())
        self.assertFalse(window.run_button.isEnabled())

    def test_single_domain_file_area_can_resize_without_changing_selection(self) -> None:
        self.files("ae.xpt", "dm.xpt", "lb.xpt")
        window = CdiscRulesCheckerWindow(initial_source=self.study)
        self.addCleanup(window.close)
        window.resize(1120, 1000)
        window.show()
        single = window.single_setup
        window.setup_tabs.setCurrentWidget(single)
        self.wait_for(lambda: single.target_combo.findData("AE") != -1)
        single.target_combo.setCurrentIndex(single.target_combo.findData("AE"))
        self.wait_for(lambda: window.run_button.isEnabled())
        single.show_files.setChecked(True)
        self.app.processEvents()
        selected_before = single.selected_paths
        ready_before = single.ready

        self.assertEqual(window.setup_result_splitter.count(), 2)
        self.assertEqual(
            window.setup_result_splitter.orientation(), Qt.Orientation.Vertical
        )
        window.setup_result_splitter.setSizes([700, 220])
        self.app.processEvents()
        expanded_height = single.files.height()
        window.setup_result_splitter.setSizes([320, 600])
        self.app.processEvents()
        compact_height = single.files.height()

        self.assertNotEqual(expanded_height, compact_height)
        self.assertGreaterEqual(single.files.minimumHeight(), 96)
        self.assertEqual(single.selected_paths, selected_before)
        self.assertEqual(single.ready, ready_before)

    def test_older_preview_cannot_replace_new_target(self) -> None:
        self.files("ae.xpt", "dm.xpt", "relrec.xpt")
        started = threading.Event()
        release = threading.Event()
        self.addCleanup(release.set)

        def reader(_paths, anchor):
            if anchor == "AE":
                started.set()
                release.wait(3)
            return set()

        window = CdiscRulesCheckerWindow(initial_source=self.study)
        self.addCleanup(window.close)
        single = window.single_setup
        single.reader = reader
        self.wait_for(lambda: single.target_combo.findData("AE") != -1)
        single.target_combo.setCurrentIndex(single.target_combo.findData("AE"))
        self.wait_for(started.is_set)
        single.target_combo.setCurrentIndex(single.target_combo.findData("DM"))
        release.set()
        self.wait_for(lambda: single.preview and single.preview.target == "DM")
        self.assertEqual(single.request().normalized_domain, "DM")

    def test_single_domain_filters_issue_pages_counts_search_and_history(self) -> None:
        ae, supp, dm = self.files("ae01.xpt", "suppae.sas7bdat", "dm.xpt")
        request = ValidationRequest(
            self.study,
            "3.4",
            domain="AE",
            single_domain=True,
            selected_dataset_paths=(ae, supp, dm),
            missing_domains=("DS",),
        )
        issues = (
            ValidationIssue("AE01.XPT", 0, "", (), ()),
            *(
                ValidationIssue("ae", row, "AE", (), ())
                for row in range(1, DETAIL_PAGE_SIZE + 1)
            ),
            ValidationIssue("SUPPAE.sas7bdat", 2, "associated only", (), ()),
            ValidationIssue("dm", 3, "", (), ()),
            ValidationIssue("", 0, "", (), ()),
        )
        result = ValidationResult(
            "single",
            request,
            RunStatus.COMPLETED,
            (
                RuleOutcome(
                    "CORE-1", RuleStatus.ISSUE_REPORTED, "message", issues=issues
                ),
            ),
        )
        native = self.root / "raw.json"
        native.write_bytes(b'{"native": true}')
        result = replace(result, native_report_paths=(native,))
        explorer = ResultExplorer()
        self.addCleanup(explorer.close)
        explorer.set_result(result)
        self.assertEqual(result.displayed_issue_count, DETAIL_PAGE_SIZE + 1)
        self.assertEqual(
            explorer.rules_table.item(0, 5).text(), str(DETAIL_PAGE_SIZE + 1)
        )
        self.assertEqual(explorer.details_table.rowCount(), DETAIL_PAGE_SIZE)
        explorer.next_detail_page()
        self.assertEqual(explorer.details_table.rowCount(), 1)
        self.assertIn("unidentified domain", explorer.scope_summary.text())
        explorer.text_filter.setText("associated only")
        self.assertEqual(explorer.details_table.rowCount(), 0)
        explorer.clear_filters()
        self.assertEqual(
            explorer.rules_table.item(0, 1).text(), RuleStatus.ISSUE_REPORTED.value
        )
        exported = self.root / "export.json"
        with patch(
            "cdisc_rules_checker.ui.result_explorer.QFileDialog.getSaveFileName",
            return_value=(str(exported), ""),
        ):
            explorer.save_native_json()
        self.assertEqual(exported.read_bytes(), native.read_bytes())
        window = CdiscRulesCheckerWindow()
        self.addCleanup(window.close)
        window._validation_completed(result)
        window._validation_completed(
            replace(result, run_id="full", request=ValidationRequest(self.study, "3.4"))
        )
        window._history_row_selected(0, 0)
        self.assertEqual(
            window.history_table.item(0, 4).text(), str(DETAIL_PAGE_SIZE + 1)
        )
        self.assertEqual(
            window.result_explorer.result.request.scope_label, "Single Domain · AE"
        )
        self.assertEqual(len(window.result_explorer._detail_rows), DETAIL_PAGE_SIZE + 1)
