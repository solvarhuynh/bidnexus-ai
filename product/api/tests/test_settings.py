import pytest
from bidnexus_api.core.config import Settings


@pytest.mark.parametrize(
    ("name", "legacy_name"),
    [
        ("GEMINI_API_KEY", "API_GEMINI"),
        ("GEMINI_OCR_API_KEY", "API_GEMINI_OCR"),
        ("GEMINI_LIVE_CONTROL_API_KEY", "API_GEMINI_LIVECONTROL"),
    ],
)
def test_gemini_settings_accept_legacy_names_and_mask_credentials(monkeypatch, name, legacy_name):
    monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv(legacy_name, "synthetic-legacy-key")
    field = name.lower()
    assert getattr(Settings(), field).get_secret_value() == "synthetic-legacy-key"

    monkeypatch.setenv(name, "synthetic-current-key")
    settings = Settings()
    assert getattr(settings, field).get_secret_value() == "synthetic-current-key"
    assert "synthetic-current-key" not in repr(settings)
    assert "synthetic-current-key" not in settings.model_dump_json()

    monkeypatch.setenv(name, "  ")
    assert getattr(Settings(), field) is None
