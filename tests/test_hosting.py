from hashlib import sha256
from io import BytesIO
import json
from time import time
from urllib.request import Request

import pytest

from app import hosting
from app.hosting import HostedArtifacts, HostedConfigurationError, approved_reviewer, hosted_database
from app.inference import ModelUnavailable


def test_hosted_database_requires_postgresql_and_verified_tls():
    url = hosted_database("postgresql://reviewer:fake@db.example.test/demo?sslmode=require")
    assert url.drivername == "postgresql+psycopg"
    assert url.query["sslmode"] == "verify-full"
    assert url.query["sslrootcert"] == "system"
    assert "fake" not in str(url)
    for invalid in (
        "", "sqlite:///inventory.db", "postgresql://reviewer@db.example.test/demo",
        "postgresql://reviewer:fake@db.example.test/demo?host=wrong.example.test",
    ):
        with pytest.raises(HostedConfigurationError, match="Configure the hosted"):
            hosted_database(invalid)


def test_reviewer_requires_logged_in_verified_allowlisted_email():
    user = {"is_logged_in": True, "email_verified": True, "email": "Reviewer@example.test", "exp": int(time()) + 600}
    assert approved_reviewer(user, " owner@example.test, reviewer@example.test ")
    assert not approved_reviewer(user, "")
    assert not approved_reviewer({**user, "email_verified": "true"}, "reviewer@example.test")
    assert not approved_reviewer({**user, "is_logged_in": False}, "reviewer@example.test")
    assert not approved_reviewer({**user, "exp": 0}, "reviewer@example.test")
    assert not approved_reviewer({**user, "email": "other@example.test"}, "reviewer@example.test")


def _artifacts(root, monkeypatch):
    monkeypatch.setattr(hosting, "ROOT", root)
    manifests = root / "model"
    manifests.mkdir()
    files = {"detector.pt": b"detector data", "classifier.pt": b"classifier data"}
    checkpoints = {name: {"bytes": len(content), "sha256": sha256(content).hexdigest()}
                   for name, content in files.items()}
    (manifests / "enhanced-manifest.json").write_text(json.dumps({
        "checkpoint": {"path": "weights/day6/detector.pt", **checkpoints["detector.pt"]},
    }))
    (manifests / "presentation-manifest.json").write_text(json.dumps({
        "brand_classifier": {"file": "day6/classifier.pt", **checkpoints["classifier.pt"]},
    }))
    return HostedArtifacts("owner/model", "a" * 40, "hf_fake"), files


def test_verified_download_reuses_identical_cached_files(tmp_path, monkeypatch):
    artifacts, files = _artifacts(tmp_path, monkeypatch)
    downloads = []

    def download(url, token):
        assert token == "hf_fake"
        name = url.rsplit("/", 1)[-1]
        assert f"/resolve/{artifacts.revision}/" in url
        downloads.append(name)
        return BytesIO(files[name])

    monkeypatch.setattr(hosting, "_download", download)
    artifacts.prepare()
    artifacts.prepare()
    assert downloads == ["detector.pt", "classifier.pt"]
    for name, expected in files.items():
        assert (tmp_path / "weights" / "day6" / name).read_bytes() == expected


@pytest.mark.parametrize("data", [b"", b"X" * 13, b"X" * 400])
def test_invalid_download_is_never_installed(tmp_path, monkeypatch, data):
    artifacts, _ = _artifacts(tmp_path, monkeypatch)
    monkeypatch.setattr(hosting, "_download", lambda _url, _token: BytesIO(data))
    with pytest.raises(ModelUnavailable, match="retrieved and verified"):
        artifacts.prepare()
    assert list((tmp_path / "weights" / "day6").iterdir()) == []


def test_artifact_redirect_does_not_forward_token():
    request = Request("https://huggingface.co/owner/model/file")
    request.add_unredirected_header("Authorization", "Bearer test")
    redirect = hosting._HTTPSRedirect()
    changed = redirect.redirect_request(request, None, 302, "Found", {}, "https://cdn.example.test/model")
    assert not changed.has_header("Authorization")
    with pytest.raises(OSError, match="outside HTTPS"):
        redirect.redirect_request(request, None, 302, "Found", {}, "http://cdn.example.test/model")


def test_artifact_source_requires_immutable_revision():
    with pytest.raises(HostedConfigurationError, match="pinned"):
        HostedArtifacts("owner/model", "main", "hf_fake")
