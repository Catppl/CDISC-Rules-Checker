from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from cdisc_rules_checker.domain_validation import (
    DependencyCatalog,
    relationship_reader,
    resolve_preview,
)
from cdisc_rules_checker.engines import (
    CancellationToken,
    CoreEngineError,
    CoreSqlEngineAdapter,
    CoreSqlEngineConfig,
)
from cdisc_rules_checker.models import ValidationRequest
from cdisc_rules_checker.staging import DatasetStager

_WRITE_STUDY = """
from pathlib import Path
import sys

import pandas as pd
import pyreadstat

folder = Path(sys.argv[1])
common = {'STUDYID': ['SYNTHETIC', 'SYNTHETIC'], 'USUBJID': ['S1', 'S2']}
for domain, columns in {
    'DM': {'DTHDTC': ['2020-01-02', '2020-01-03']},
    'DS': {'DSSEQ': [1, 1], 'DSDECOD': ['DEATH', 'DEATH'],
           'DSSTDTC': ['2020-01-01', '2020-01-03']},
    'LB': {'LBSEQ': [1, 1], 'LBTESTCD': ['ALT', 'ALT']},
}.items():
    frame = pd.DataFrame({**common, 'DOMAIN': [domain, domain], **columns})
    pyreadstat.write_xport(frame, str(folder / f'{domain.lower()}.xpt'), table_name=domain, file_format_version=5)
"""


class RealSingleDomainTests(unittest.TestCase):
    @unittest.skipUnless(
        os.environ.get("CORE_ROOT") and os.environ.get("CORE_PYTHON"),
        "Set CORE_ROOT and CORE_PYTHON to run the synthetic multi-domain CORE case.",
    )
    def test_ds_reuses_dm_for_cross_domain_rule_in_all_three_versions(self) -> None:
        root = Path(os.environ["CORE_ROOT"]).resolve()
        python = Path(os.environ["CORE_PYTHON"]).absolute()
        catalog = DependencyCatalog.load()
        engine = CoreSqlEngineAdapter(
            CoreSqlEngineConfig(
                python, root / "core.py", rules_revision=catalog.revision
            )
        )
        self.assertEqual(engine.probe()["engine_version"], "1.0.0")
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            study = base / "study"
            study.mkdir()
            subprocess.run(
                [str(python), "-c", _WRITE_STUDY, str(study)], check=True, timeout=60
            )
            stager = DatasetStager(base / "runs")
            for version in ("3.2", "3.3", "3.4"):
                with self.subTest(version=version):
                    preview = resolve_preview(
                        study,
                        version,
                        "DS",
                        catalog,
                        catalog.revision,
                        relationship_reader(python),
                    )
                    related = tuple(
                        path
                        for domain, paths in preview.available
                        if domain in preview.related
                        for path in paths
                    )
                    target = study / "ds.xpt"
                    self.assertIn(study / "dm.xpt", related)
                    self.assertNotIn(study / "lb.xpt", related)
                    requests = {
                        "target_only": ValidationRequest(
                            study,
                            version,
                            domain="DS",
                            single_domain=True,
                            selected_dataset_paths=(target,),
                        ),
                        "with_context": ValidationRequest(
                            study,
                            version,
                            domain="DS",
                            single_domain=True,
                            selected_dataset_paths=(target, *related),
                        ),
                        "full": ValidationRequest(study, version),
                    }
                    observed = {}
                    for scenario, request in requests.items():
                        cancellation = CancellationToken()
                        job = stager.prepare(request, cancellation)
                        try:
                            result = engine.validate(job, cancellation, lambda *_: None)
                            outcome = next(
                                outcome
                                for outcome in result.outcomes
                                if outcome.core_id == "CORE-000034"
                            )
                            observed[scenario] = [
                                (issue.usubjid, issue.row)
                                for issue in outcome.issues
                                if result.request.reported_domain(issue.dataset) == "DS"
                            ]
                        except CoreEngineError as error:
                            log = job.logs_dir / "core-stderr.log"
                            excerpt = (
                                log.read_text(encoding="utf-8", errors="replace")[
                                    -2400:
                                ]
                                if log.exists()
                                else ""
                            )
                            self.fail(f"{version} / {scenario}: {error}\n{excerpt}")
                        finally:
                            stager.release(job)
                    # The first DS death date differs from its DM counterpart. S2 matches.
                    self.assertEqual(observed["with_context"], [("S1", 1)])
                    self.assertEqual(observed["full"], observed["with_context"])
                    self.assertEqual(observed["target_only"], [])
