"""F-02: CORS explicit allowlist — no wildcard origins, no credentials."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import get_settings
from src.main import app, configure_cors


def _cors_kwargs(a):
    for m in a.user_middleware:
        if m.cls is CORSMiddleware:
            return m.kwargs
    return None


class TestCorsAllowlist:
    def test_app_has_cors_middleware(self):
        assert _cors_kwargs(app) is not None

    def test_no_wildcard_origin(self):
        assert "*" not in _cors_kwargs(app)["allow_origins"]

    def test_allowlist_matches_settings(self):
        assert _cors_kwargs(app)["allow_origins"] == get_settings().cors_origins

    def test_credentials_disabled(self):
        assert _cors_kwargs(app)["allow_credentials"] is False

    def test_configure_cors_uses_explicit_list(self):
        a = FastAPI()
        configure_cors(a, ["https://panel.sabatech.dev"])
        kw = _cors_kwargs(a)
        assert kw["allow_origins"] == ["https://panel.sabatech.dev"]
        assert kw["allow_credentials"] is False

    def test_configure_cors_rejects_wildcard(self):
        a = FastAPI()
        import pytest
        with pytest.raises(ValueError):
            configure_cors(a, ["*"])
