"""The sample scorer must give a perfect score to the worked answers themselves."""

import config
from evaluation.score_samples import score


def test_worked_answers_score_perfectly_against_themselves():
    sample = config.DATASET_DIR / "sample_output.csv"
    result = score(sample, sample)
    assert result["cases"] == 37
    assert result["allocations_exact"] == 37
    assert result["unallocated_exact"] == 37
    assert result["metric_values_match_pct"] == 100.0
