"""Trusted model delivery and database configuration for the hosted pilot."""

from dataclasses import dataclass, field
from hashlib import sha256
from http.client import HTTPException
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from time import time
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

from app.inference import ModelUnavailable
from model.detector_config import ROOT, digest

CLOUD_MANIFEST = ROOT / "model" / "cloud-manifest.json"
PROJECT_REPOSITORY = "Abdul-Jabbar311/Smart-Retail-Inventory"


class HostedConfigurationError(ValueError):
    """The hosted pilot is missing a valid configuration."""


def hosted_database(value: str) -> URL:
    """Use TLS with certificate and hostname verification on the dedicated database."""
    try:
        url = make_url(value)
        if (
            url.drivername not in {"postgresql", "postgresql+psycopg"}
            or not url.host or not re.fullmatch(r"[a-zA-Z0-9.-]+", url.host)
            or not url.username or not url.password or not url.database
            or url.query.keys() - {"sslmode", "sslrootcert", "channel_binding"}
            or url.query.get("channel_binding", "prefer") not in {"prefer", "require"}
        ):
            raise ValueError
    except (ArgumentError, ValueError, TypeError):
        raise HostedConfigurationError("Configure the hosted PostgreSQL connection.") from None
    return url.set(drivername="postgresql+psycopg").update_query_dict({
        "sslmode": "verify-full", "sslrootcert": "system",
    })


def approved_reviewer(user: dict, allowlist: str) -> bool:
    email = user.get("email")
    expires = user.get("exp")
    permitted = {item.strip().casefold() for item in allowlist.split(",") if item.strip()}
    return (
        user.get("is_logged_in") is True and user.get("email_verified") is True
        and type(expires) is int and expires > time()
        and isinstance(email, str) and email.casefold() in permitted
    )


class _HTTPSRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, new_url):
        if urlsplit(new_url).scheme != "https":
            raise OSError("The artifact store redirected outside HTTPS.")
        return super().redirect_request(request, fp, code, message, headers, new_url)


def _download(url: str, token: str):
    request = Request(url)
    # A CDN can receive a signed redirect. Only Hugging Face receives the bearer token.
    if token:
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    return build_opener(_HTTPSRedirect()).open(request, timeout=20)


@dataclass(frozen=True)
class HostedArtifacts:
    repository: str
    revision: str
    token: str = field(default="", repr=False)
    provider: str = "huggingface"

    def __post_init__(self) -> None:
        repo = r"[a-zA-Z0-9][a-zA-Z0-9._-]*/[a-zA-Z0-9][a-zA-Z0-9._-]*"
        if self.provider == "github":
            if (self.repository != PROJECT_REPOSITORY or self.token
                    or not re.fullmatch(r"day7-cloud-model-v[1-9][0-9]*", self.revision)):
                raise HostedConfigurationError("Configure the approved public model release.")
        elif self.provider != "huggingface" or (
            not re.fullmatch(repo, self.repository) or not re.fullmatch(r"[0-9a-f]{40}", self.revision)
            or (self.token and not re.fullmatch(r"hf_[a-zA-Z0-9]+", self.token))
        ):
            raise HostedConfigurationError("Configure the pinned model artifact source.")

    def prepare(self) -> None:
        """Fetch only the release-cleared cloud checkpoint."""
        try:
            checkpoint = json.loads(CLOUD_MANIFEST.read_text(encoding="utf-8"))["checkpoint"]
            target = (ROOT / checkpoint["path"]).resolve()
            size, checksum = checkpoint["bytes"], checkpoint["sha256"]
            if (
                not target.is_relative_to((ROOT / "weights/day7").resolve()) or target.suffix != ".pt"
                or checkpoint["license"] != "AGPL-3.0" or type(size) is not int or size <= 0
                or not re.fullmatch(r"[0-9a-f]{64}", checksum)
            ):
                raise ValueError("The cloud checkpoint manifest is invalid.")
            self._prepare_file(target, size, checksum)
        except (OSError, ValueError, TypeError, KeyError, HTTPException):
            # HTTP failures can include a signed URL. Report a fixed message.
            raise ModelUnavailable("The hosted model files could not be retrieved and verified.") from None

    def _prepare_file(self, target: Path, size: int, expected: str) -> None:
        if target.exists():
            if target.stat().st_size != size or digest(target) != expected:
                raise OSError("The existing checkpoint failed verification.")
            return

        target.parent.mkdir(parents=True, exist_ok=True)
        if self.provider == "github":
            url = f"https://github.com/{self.repository}/releases/download/{self.revision}/{target.name}"
        else:
            url = f"https://huggingface.co/{self.repository}/resolve/{self.revision}/{target.name}"
        checksum = sha256()
        received = 0
        temporary = None
        try:
            with _download(url, self.token) as response, NamedTemporaryFile(
                dir=target.parent, prefix=f".{target.name}-", suffix=".part", delete=False,
            ) as output:
                temporary = Path(output.name)
                while chunk := response.read(min(1024 * 1024, size - received + 1)):
                    received += len(chunk)
                    if received > size:
                        raise OSError("The artifact exceeded the approved size.")
                    checksum.update(chunk)
                    output.write(chunk)
            if received != size or checksum.hexdigest() != expected:
                raise OSError("The downloaded checkpoint failed verification.")
            temporary.replace(target)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
