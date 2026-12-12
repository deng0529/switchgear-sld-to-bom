"""Turso storage for versioned switchgear records."""
import hashlib
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from switchgear.extraction_comparison import options
from switchgear.offline_snapshot import read_snapshot_member, snapshot_path


class DatabaseError(RuntimeError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def execute(statements):
    if snapshot_path() is not None:
        raise DatabaseError("The offline snapshot is read-only. Use online mode to update Turso.")
    config = options()
    url = config.get("switchgear_TURSO_DATABASE_URL")
    token = config.get("switchgear_TURSO_AUTH_TOKEN")
    if not url or not token:
        raise DatabaseError("The Turso database URL or token is missing.")
    address = urlsplit(url)
    if (address.scheme not in ("libsql", "turso", "https") or not address.hostname or address.username
            or address.password or address.path not in ("", "/") or address.query or address.fragment):
        raise DatabaseError("The Turso database URL is invalid.")
    requests = [{"type": "execute", "stmt": {"sql": sql,
                "args": [{"type": "text", "value": value} for value in values]}}
                for sql, values in statements]
    request = Request(f"https://{address.netloc}/v2/pipeline",
                      encode({"requests": [*requests, {"type": "close"}]}).encode("utf-8"),
                      {"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=25) as response:
            replies = json.load(response)["results"]
    except HTTPError as error:
        raise DatabaseError(f"Turso returned HTTP {error.code}.") from None
    except (URLError, TimeoutError, OSError, ValueError, KeyError):
        raise DatabaseError("The Turso database could not be reached or returned an invalid response.") from None
    if len(replies) != len(requests) + 1:
        raise DatabaseError("Turso returned an incomplete response.")
    result = []
    for reply in replies:
        if reply.get("type") != "ok":
            code = reply.get("error", {}).get("code") or "database error"
            raise DatabaseError(f"Turso could not execute a statement ({code}).")
        if reply["response"]["type"] == "execute":
            result.append([[field.get("value") for field in row]
                           for row in reply["response"]["result"]["rows"]])
    return result


def publish(example_id, records):
    """Atomically replace current versions for one example."""
    schema = """CREATE TABLE IF NOT EXISTS sld_example_records (
        example_id TEXT NOT NULL, record_key TEXT NOT NULL, revision TEXT NOT NULL,
        payload TEXT NOT NULL CHECK(json_valid(payload)), PRIMARY KEY (example_id, record_key)
    )"""
    values = []
    for key, record in records.items():
        payload = encode(record)
        revision = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        values.extend((example_id, key, revision, payload))
    placeholders = ",".join(["(?,?,?,?)"] * len(records))
    upsert = f"""INSERT INTO sld_example_records (example_id,record_key,revision,payload)
        VALUES {placeholders} ON CONFLICT(example_id,record_key) DO UPDATE SET
        revision=excluded.revision,payload=excluded.payload
        WHERE sld_example_records.revision<>excluded.revision"""
    execute([(schema, ()), (upsert, values)])


def read_records(example_id, keys=()):
    if (path := snapshot_path()) is not None:
        try:
            records = json.loads(read_snapshot_member(path, f"{example_id}.json"))
        except ValueError as error:
            raise DatabaseError("The local Turso snapshot could not be read. Refresh it before going offline.") from error
        return {key: records[key] for key in keys if key in records} if keys else records
    sql = "SELECT record_key, payload FROM sld_example_records WHERE example_id = ?"
    values = (example_id, *keys)
    if keys:
        sql += " AND record_key IN (" + ",".join("?" for _ in keys) + ")"
    rows, = execute([(sql, values)])
    return {key: json.loads(payload) for key, payload in rows}


def read_record_history(example_id, prefix):
    rows, = execute([(
        "SELECT payload FROM sld_example_records WHERE example_id = ? "
        "AND substr(record_key, 1, length(?)) = ? ORDER BY record_key",
        (example_id, prefix, prefix),
    )])
    return [json.loads(payload) for (payload,) in rows]
