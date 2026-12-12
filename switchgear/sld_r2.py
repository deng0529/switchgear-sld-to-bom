"""Private R2 access for manifest originals."""

import os
import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from switchgear.sld_documents import ROOT


ENV_NAMES = ("R2_ENDPOINT_URL", "R2_BUCKET", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY")
EXPECTED_BUCKET = "switchgear-sld-mvp"
ALIASES = {"R2_ACCESS_KEY_ID": "switchgear_R2_ACCESS_KEY_ID",
           "R2_SECRET_ACCESS_KEY": "switchgear_R2_SECRET_ACCESS_KEY"}
CONFIG_NAMES = (*ENV_NAMES, *ALIASES.values(), "R2_ACCOUNT_ID")


@dataclass(frozen=True)
class Settings:
    endpoint: str = field(repr=False)
    bucket: str
    access_key: str = field(repr=False)
    secret_key: str = field(repr=False)


def configuration():
    values = {}
    env_file = ROOT / ".env"
    if env_file.is_file():
        from dotenv import dotenv_values

        local = dotenv_values(env_file, interpolate=False)
        values.update({name: local.get(name) for name in CONFIG_NAMES})
    secret_file = ROOT / ".streamlit" / "secrets.toml"
    if secret_file.is_file():
        import toml

        secrets = toml.load(secret_file)
        r2 = secrets.get("r2", {})
        values.update({name: secrets.get(name) or r2.get(name) or values.get(name) for name in CONFIG_NAMES})
    values.update({name: os.environ[name] for name in CONFIG_NAMES if os.environ.get(name)})
    for name, alias in ALIASES.items():
        if not values.get(name):
            values[name] = values.get(alias)
    account = values.get("R2_ACCOUNT_ID") or ""
    if not values.get("R2_ENDPOINT_URL") and re.fullmatch(r"[0-9a-fA-F]{32}", account):
        values["R2_ENDPOINT_URL"] = f"https://{account}.r2.cloudflarestorage.com"
    if not values.get("R2_BUCKET"):
        values["R2_BUCKET"] = EXPECTED_BUCKET
    return {name: values.get(name) for name in ENV_NAMES}


def settings_from(values):
    missing = [name for name in ENV_NAMES if not values.get(name)]
    if missing:
        return None, missing
    parsed = urlsplit(values["R2_ENDPOINT_URL"])
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("R2_ENDPOINT_URL must be an HTTPS S3 API endpoint without embedded credentials.")
    return Settings(*(values[name] for name in ENV_NAMES)), []


def client_for(settings):
    import boto3
    from botocore.config import Config

    return boto3.client(
        "s3",
        endpoint_url=settings.endpoint, region_name="auto",
        aws_access_key_id=settings.access_key, aws_secret_access_key=settings.secret_key,
        config=Config(signature_version="s3v4", connect_timeout=3, read_timeout=10,
                      retries={"total_max_attempts": 2},
                      request_checksum_calculation="when_required",
                      response_checksum_validation="when_required",
                      s3={"addressing_style": "path"}),
    )


def read_object(client, bucket, key):
    response = client.get_object(Bucket=bucket, Key=key)
    with response["Body"] as body:
        return body.read(), response.get("ContentType")


@dataclass(frozen=True)
class OriginalLoad:
    content: bytes | None = field(repr=False)
    status: str


def read_pdf(client, bucket, key, drawing):
    content, media_type = read_object(client, bucket, key)
    if media_type != "application/pdf":
        raise ValueError("The object Content-Type is not application/pdf.")
    return drawing.validate_bytes(content)


LOCAL_FALLBACK = "Loaded locally · R2 unavailable"


def local_original(drawing, failure):
    try:
        return OriginalLoad(drawing.validate_bytes(drawing.original.read_bytes()), LOCAL_FALLBACK)
    except FileNotFoundError:
        return OriginalLoad(None, f"{failure} Local original unavailable.")
    except (OSError, ValueError):
        return OriginalLoad(None, f"{failure} Local original could not be verified.")


def access_error(error):
    from botocore.exceptions import (
        ClientError, ConnectTimeoutError, ConnectionClosedError, EndpointConnectionError,
        ProxyConnectionError, ReadTimeoutError, SSLError,
    )

    if isinstance(error, ClientError):
        code = error.response.get("Error", {}).get("Code")
        if code in ("AccessDenied", "InvalidAccessKeyId", "SignatureDoesNotMatch", "403", "401"):
            return "R2 access denied."
        if code == "NoSuchBucket":
            return "R2 bucket unavailable."
    if isinstance(error, (ConnectTimeoutError, ConnectionClosedError, EndpointConnectionError,
                          ProxyConnectionError, ReadTimeoutError, SSLError)):
        return "R2 connection failed."
    if isinstance(error, ValueError):
        return "R2 PDF could not be verified."
    return "R2 request failed."


def read_published_pdf(drawing):
    """Read the verified published PDF from R2 or the selected offline snapshot."""
    from botocore.exceptions import BotoCoreError, ClientError
    from switchgear.offline_snapshot import read_snapshot_member, snapshot_path

    if (path := snapshot_path()) is not None:
        return drawing.validate_bytes(read_snapshot_member(path, f"{drawing.id}.pdf"))
    settings, _ = settings_from(configuration())
    if settings is None or not drawing.r2_key:
        raise ValueError("The example's R2 storage is not configured.")
    try:
        return read_pdf(client_for(settings), settings.bucket, drawing.r2_key, drawing)
    except (BotoCoreError, ClientError, OSError, ValueError) as error:
        raise ValueError(access_error(error)) from None


def load_original(drawing):
    """Load a verified PDF, creating an absent key with a conditional write."""
    from botocore.exceptions import BotoCoreError, ClientError

    try:
        settings, _ = settings_from(configuration())
        if settings is None:
            return local_original(drawing, "R2 is not configured.")
        client = client_for(settings)
    except Exception:
        return local_original(drawing, "R2 configuration failed.")

    key = drawing.r2_key or drawing.destination_key
    try:
        return OriginalLoad(read_pdf(client, settings.bucket, key, drawing), "Loaded from R2")
    except ClientError as error:
        if error.response.get("Error", {}).get("Code") != "NoSuchKey":
            return local_original(drawing, access_error(error))
    except (BotoCoreError, OSError, ValueError) as error:
        return local_original(drawing, access_error(error))

    local = local_original(drawing, "R2 object missing.")
    if local.content is None:
        return local
    try:
        client.put_object(Bucket=settings.bucket, Key=key, Body=local.content,
                          ContentType="application/pdf", IfNoneMatch="*")
    except ClientError as error:
        if error.response.get("Error", {}).get("Code") not in ("PreconditionFailed", "412"):
            return local
        try:
            return OriginalLoad(read_pdf(client, settings.bucket, key, drawing), "Loaded from R2")
        except (ClientError, BotoCoreError, OSError, ValueError):
            return local
    except (BotoCoreError, OSError, ValueError):
        return local
    try:
        read_pdf(client, settings.bucket, key, drawing)
    except (ClientError, BotoCoreError, OSError, ValueError):
        return local
    return OriginalLoad(local.content, "Saved to R2")
