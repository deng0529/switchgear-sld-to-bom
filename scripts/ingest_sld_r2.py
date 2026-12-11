"""Plan or upload the original PDFs and record only read-back-verified R2 keys."""

import argparse
import json
import tempfile
from pathlib import Path

from switchgear.sld_documents import DATA, MANIFEST, load_public_drawings
from switchgear.sld_examples import anonymized_drawings
from switchgear.sld_r2 import EXPECTED_BUCKET, client_for, configuration, read_object, settings_from


def plan(drawings):
    keys = {drawing.r2_key or drawing.destination_key for drawing in drawings}
    if not drawings or len(keys) != len(drawings):
        raise ValueError("Expected unique R2 keys.")
    return [(drawing, drawing.validate_bytes(drawing.original.read_bytes())) for drawing in drawings]


def upload(client, bucket, entries):
    from botocore.exceptions import ClientError

    verified = {}
    for drawing, original in entries:
        key = drawing.r2_key or drawing.destination_key
        try:
            remote, media_type = read_object(client, bucket, key)
        except ClientError as error:
            if error.response["Error"]["Code"] not in ("NoSuchKey", "404", "NotFound"):
                raise
        else:
            drawing.validate_bytes(remote)
            if media_type == "application/pdf":
                verified[drawing.id] = key
                print(f"Verified existing {key}")
                continue
        client.put_object(Bucket=bucket, Key=key, Body=original, ContentType="application/pdf")
        remote, media_type = read_object(client, bucket, key)
        drawing.validate_bytes(remote)
        if media_type != "application/pdf":
            raise ValueError(f"Content-Type verification failed for {drawing.filename}.")
        verified[drawing.id] = key
        print(f"Uploaded and verified {key}")
    return verified


def record_keys(keys):
    data = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
    for drawing in data["drawings"]:
        if drawing["id"] in keys:
            drawing["r2_key"] = keys[drawing["id"]]
    with tempfile.TemporaryDirectory(dir=MANIFEST.parent) as directory:
        path = Path(directory) / MANIFEST.name
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        path.replace(MANIFEST)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Validate originals and print keys without contacting R2.")
    mode.add_argument("--upload", action="store_true", help="Upload and verify each original in the configured bucket.")
    parser.add_argument("--anonymized", action="store_true", help="Process only the anonymized example sheets.")
    args = parser.parse_args()
    examples = anonymized_drawings()
    drawings = list(examples.values())
    if not args.anonymized:
        drawings.extend(drawing for drawing in load_public_drawings() if drawing.id not in examples)
    entries = plan(drawings)
    values = configuration()
    bucket = values["R2_BUCKET"] or EXPECTED_BUCKET
    for drawing, _ in entries:
        print(f"{drawing.original.name} -> {bucket}/{drawing.r2_key or drawing.destination_key}")
    if args.dry_run:
        _, missing = settings_from(values)
        if missing:
            print("Missing R2 configuration: " + ", ".join(missing))
        return 0
    settings, missing = settings_from(values)
    if missing:
        print("Missing R2 configuration: " + ", ".join(missing))
        return 2
    try:
        keys = upload(client_for(settings), settings.bucket, entries)
    except Exception as error:
        # SDK exceptions can contain request URLs. Do not print them or their tracebacks.
        print(f"R2 upload or verification failed ({type(error).__name__}).")
        return 1
    if not args.anonymized:
        record_keys(keys)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
