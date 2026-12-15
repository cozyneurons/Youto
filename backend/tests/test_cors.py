import pytest

PREFLIGHT_HEADERS = {"Access-Control-Request-Method": "GET"}


@pytest.mark.parametrize(
    "origin",
    [
        "https://youto-git-feature-x-cozyneurons-projects.vercel.app",
        "https://youto-abc123def-cozyneurons-projects.vercel.app",
        "http://localhost:5173",
    ],
)
def test_cors_allows_own_origins(client, origin):
    resp = client.options("/api/health", headers={"Origin": origin, **PREFLIGHT_HEADERS})
    assert resp.headers.get("access-control-allow-origin") == origin


@pytest.mark.parametrize(
    "origin",
    [
        "https://evil.vercel.app",
        "https://youto-attacker.vercel.app",
        "https://youto-x-cozyneurons-projects.vercel.app.evil.com",
        "http://youto-abc-cozyneurons-projects.vercel.app",
    ],
)
def test_cors_rejects_other_vercel_origins(client, origin):
    resp = client.options("/api/health", headers={"Origin": origin, **PREFLIGHT_HEADERS})
    assert "access-control-allow-origin" not in resp.headers
