"""Production mode: FastAPI serves the built frontend next to the API."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

INDEX_HTML = "<!doctype html><title>Bookshelf</title><div id=root></div>"


@pytest.fixture
def dist(tmp_path: Path) -> Path:
    """A stand-in for frontend/dist as produced by "npm run build"."""
    folder = tmp_path / "dist"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text(INDEX_HTML)
    (folder / "favicon.svg").write_text("<svg/>")
    (folder / "assets" / "index-abc123.js").write_text("console.log('app')")
    (tmp_path / "secret.txt").write_text("outside the dist folder")
    return folder


@pytest.fixture
def site(dist: Path) -> TestClient:
    return TestClient(create_app(frontend_dist=dist))


@pytest.mark.parametrize("path", ["/", "/login", "/shelf", "/shelf/12/edit", "/u/alice"])
def test_page_routes_return_the_app_shell(site: TestClient, path: str):
    response = site.get(path)

    assert response.status_code == 200
    assert response.text == INDEX_HTML
    assert response.headers["cache-control"] == "no-cache"


def test_built_assets_are_served(site: TestClient):
    response = site.get("/assets/index-abc123.js")

    assert response.status_code == 200
    assert response.text == "console.log('app')"


def test_root_level_static_file_is_served(site: TestClient):
    response = site.get("/favicon.svg")

    assert response.status_code == 200
    assert response.text == "<svg/>"


def test_missing_asset_is_404_not_the_app_shell(site: TestClient):
    assert site.get("/assets/nope.js").status_code == 404


def test_api_still_works_alongside_the_frontend(site: TestClient):
    assert site.get("/api/health").json() == {"status": "ok", "database": "ok"}
    assert site.get("/api/auth/me").status_code == 401


@pytest.mark.parametrize("path", ["/api", "/api/", "/api/does-not-exist"])
def test_unknown_api_path_is_json_404_not_html(site: TestClient, path: str):
    response = site.get(path)

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/json")


@pytest.mark.parametrize(
    "path",
    ["/../secret.txt", "/%2e%2e/secret.txt", "/assets/../../secret.txt", "/..%2fsecret.txt"],
)
def test_path_traversal_cannot_leave_the_dist_folder(site: TestClient, path: str):
    response = site.get(path)

    assert "outside the dist folder" not in response.text


def test_without_frontend_dist_only_the_api_exists():
    api_only = TestClient(create_app(frontend_dist=None))

    assert api_only.get("/").status_code == 404
    assert api_only.get("/api/health").status_code == 200


def test_missing_build_output_fails_at_startup(tmp_path: Path):
    with pytest.raises(RuntimeError, match="no index.html"):
        create_app(frontend_dist=tmp_path)
