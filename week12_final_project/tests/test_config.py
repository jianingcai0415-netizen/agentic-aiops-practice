import pytest

from aiops_rca.config import ConfigurationError, Settings


def test_settings_from_env_reads_thresholds_and_paths(monkeypatch, tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    monkeypatch.setenv("AIOPS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("AIOPS_REPORT_DIR", str(tmp_path / "reports"))
    monkeypatch.setenv("AIOPS_ERROR_RATE_THRESHOLD", "0.25")

    settings = Settings.from_env(validate_data_files=False)

    assert settings.data_dir == data_dir
    assert settings.error_rate_threshold == 0.25
    assert settings.report_dir.exists()


def test_settings_rejects_invalid_positive_window(monkeypatch):
    monkeypatch.setenv("AIOPS_METRICS_WINDOW_MINUTES", "0")

    with pytest.raises(ConfigurationError, match="AIOPS_METRICS_WINDOW_MINUTES"):
        Settings.from_env(validate_data_files=False)


def test_settings_redacts_secret_and_resolves_paths(tmp_path):
    settings = Settings.from_env(
        {
            "AIOPS_DATA_DIR": str(tmp_path / "data" / ".." / "data"),
            "AIOPS_REPORT_DIR": str(tmp_path / "reports"),
            "AIOPS_LLM_API_KEY": "top-secret-value",
            "AIOPS_LLM_MODEL": "deepseek-chat",
        },
        validate_data_files=False,
    )

    snapshot = settings.redacted_dict()

    assert settings.data_dir.is_absolute()
    assert snapshot["llm_api_key"] == "***REDACTED***"
    assert "top-secret-value" not in repr(settings)


def test_settings_rejects_report_path_that_is_a_file(tmp_path):
    report_file = tmp_path / "reports"
    report_file.write_text("not a directory", encoding="utf-8")

    with pytest.raises(ConfigurationError, match="report_dir"):
        Settings(data_dir=tmp_path, report_dir=report_file)
