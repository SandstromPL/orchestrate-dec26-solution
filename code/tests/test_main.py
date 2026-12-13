"""The one-command runner: CSV rows in request order, traces, checkpoints and resume."""

import csv
import json

import pytest

import config
from data import Dataset
from main import run_cases
from writer import HEADER


@pytest.fixture(scope="module")
def ds():
    return Dataset.load(config.DATASET_DIR)


def test_baseline_run_writes_rows_traces_and_resumes(ds, tmp_path):
    out = tmp_path / "output.csv"
    summary = run_cases(ds, ["case_32", "case_01"], mode="baseline", run_dir=tmp_path / "run",
                        out_csv=out, traces_dir=tmp_path / "traces", workers=2)
    assert summary["sources"] == {"baseline": 2}
    with out.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
    assert reader.fieldnames == HEADER
    assert [r["case_id"] for r in rows] == ["case_32", "case_01"]
    trace = json.loads((tmp_path / "traces" / "case_01.json").read_text())
    assert trace["case_id"] == "case_01" and trace["source"] == "baseline"

    again = run_cases(ds, ["case_32", "case_01"], mode="baseline", run_dir=tmp_path / "run",
                      out_csv=out, traces_dir=tmp_path / "traces", workers=2)
    assert again["resumed"] == 2


def test_unknown_case_id_is_rejected_before_running(ds, tmp_path):
    with pytest.raises(KeyError):
        run_cases(ds, ["case_does_not_exist"], mode="baseline", run_dir=tmp_path, out_csv=tmp_path / "o.csv",
                  traces_dir=tmp_path / "t", workers=1)


def test_usage_log_travels_with_the_traces(ds, tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "usage.jsonl").write_text('{"purpose": "agent"}\n')
    run_cases(ds, ["case_32"], mode="baseline", run_dir=run_dir, out_csv=tmp_path / "o.csv",
              traces_dir=tmp_path / "traces", workers=1)
    assert (tmp_path / "traces" / "usage_log.jsonl").read_text() == '{"purpose": "agent"}\n'
