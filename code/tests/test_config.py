"""Settings parsing in config.py."""

import pytest

import config


def test_reasoning_effort_setting_accepts_deepseek_levels():
    assert config.reasoning_effort_setting(" Low ") == "low"
    assert config.reasoning_effort_setting("max") == "max"


def test_reasoning_effort_setting_rejects_unknown_levels():
    with pytest.raises(ValueError, match="low, high or max"):
        config.reasoning_effort_setting("medium")
