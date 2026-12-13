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


@pytest.fixture(scope="module")
def catalog():
    from tools.media_prep import load_catalog
    return load_catalog()


def test_plan_funded_through_compute_value_survives_the_final_gate(ds, catalog, tmp_path):
    from fakes import ScriptedLLM
    steps = [("compute_value", {"ad_id": "ad_09", "scope_id": "scope_1379", "contribution_per_outcome_usd": 22,
                                "reservation_usd": 125}),
             ("submit_plan", {"allocations": [{"ad_variant_id": "ad_09", "scope_id": "scope_1379", "allocation_usd": 125}],
                              "evidence_refs": [{"source_id": "case_36", "detail": "$125 block"}],
                              "rationale": "Fund ad_09: projected $447 net at $22 per unit.",
                              "baseline_deviation": "The request says: Calculate value using the signed contribution per qualifying unit"})]
    summary = run_cases(ds, ["case_36"], mode="agent", run_dir=tmp_path / "run", out_csv=tmp_path / "o.csv",
                        traces_dir=tmp_path / "traces", workers=1,
                        agent_ctx={"catalog": catalog, "llm": ScriptedLLM(steps)})
    assert summary["sources"] == {"agent": 1} and summary["final_gate_failures"] == 0
    with (tmp_path / "o.csv").open(encoding="utf-8", newline="") as fh:
        row = next(csv.DictReader(fh))
    assert json.loads(row["allocations_json"])[0]["ad_variant_id"] == "ad_09"
    metric = next(m for m in json.loads(row["decision_metrics_json"]) if m["ad_variant_id"] == "ad_09")
    assert metric["primary"] == {"name": "net_value", "unit": "USD", "value": 447, "status": "projected"}


def test_model_outage_rows_are_valid_but_not_checkpointed(ds, catalog, tmp_path):
    from fakes import FailingLLM, ScriptedLLM
    run = dict(mode="agent", run_dir=tmp_path / "run", out_csv=tmp_path / "o.csv", traces_dir=tmp_path / "traces",
               workers=1)
    summary = run_cases(ds, ["case_32", "case_01"], agent_ctx={"catalog": catalog, "llm": FailingLLM()}, **run)
    assert summary["retryable_failures"] == 2 and summary["sources"] == {"fallback": 2}
    assert not list((tmp_path / "run" / "cases").glob("*.json"))
    with (tmp_path / "o.csv").open(encoding="utf-8", newline="") as fh:
        assert len(list(csv.DictReader(fh))) == 2
    good = {"allocations": [{"ad_variant_id": "ad_102", "scope_id": "scope_123", "allocation_usd": 40}],
            "evidence_refs": [], "rationale": "Fund the one-cup still."}
    again = run_cases(ds, ["case_32"], agent_ctx={"catalog": catalog, "llm": ScriptedLLM([("submit_plan", good)])}, **run)
    assert again["resumed"] == 0 and again["sources"] == {"agent": 1}


def test_run_stops_calling_the_model_after_repeated_outages(ds, catalog, tmp_path):
    from fakes import FailingLLM
    llm = FailingLLM()
    cases = ["case_01", "case_03", "case_05", "case_12", "case_21", "case_22", "case_32"]
    summary = run_cases(ds, cases, mode="agent", run_dir=tmp_path / "run", out_csv=tmp_path / "o.csv",
                        traces_dir=tmp_path / "traces", workers=1, agent_ctx={"catalog": catalog, "llm": llm})
    assert llm.calls == 5 and summary["retryable_failures"] == 7 and summary["stopped_early"]


def test_secret_like_text_is_redacted_from_traces(ds, catalog, tmp_path):
    from fakes import FailingLLM
    llm = FailingLLM("401 Incorrect API key provided: sk-abc123secretXYZ")
    run_cases(ds, ["case_32"], mode="agent", run_dir=tmp_path / "run", out_csv=tmp_path / "o.csv",
              traces_dir=tmp_path / "traces", workers=1, agent_ctx={"catalog": catalog, "llm": llm})
    assert "sk-abc123secretXYZ" not in (tmp_path / "traces" / "case_32.json").read_text()


def test_a_crashing_case_becomes_a_fallback_row(ds, tmp_path, monkeypatch):
    import main as runner

    def boom(*args, **kwargs):
        raise ValueError("unexpected bug")
    monkeypatch.setattr(runner, "_solve", boom)
    summary = run_cases(ds, ["case_32"], mode="baseline", run_dir=tmp_path / "run", out_csv=tmp_path / "o.csv",
                        traces_dir=tmp_path / "traces", workers=1)
    assert summary["sources"] == {"fallback": 1}
    assert "unexpected bug" in (tmp_path / "traces" / "case_32.json").read_text()


def test_default_run_id_is_stable_and_names_cases_and_mode():
    from main import default_run_id
    first = default_run_id("all", "agent")
    assert first == default_run_id("all", "agent") and first.startswith("all-agent-")
    assert default_run_id("all", "baseline") != first


def test_fingerprint_changes_with_reasoning_effort(monkeypatch):
    import config
    from main import code_fingerprint
    monkeypatch.setattr(config, "AGENT_REASONING_EFFORT", "low")
    low = code_fingerprint()
    monkeypatch.setattr(config, "AGENT_REASONING_EFFORT", "high")
    assert code_fingerprint() != low
