"""Tests for `pltr cp` against a real FoundryClient (only HTTP is faked)."""

import csv
import io
import json
from typing import Optional

import pytest
from typer.testing import CliRunner

from pltr.cli import app
from tests import foundry_json as fj
from tests import foundry_json_dataset as dj
from tests import foundry_json_filesystem as fs

pytestmark = [
    pytest.mark.filterwarnings("error::UserWarning"),
    pytest.mark.usefixtures("isolated_home"),
]

runner = CliRunner()
SOURCE_DATASET = fs.child_resource(fs.DATASET_RID, "Source Dataset")
SOURCE_FOLDER = fs.child_resource(
    "ri.compass.main.folder.source", "Source", "COMPASS_FOLDER"
)
TARGET = "ri.compass.main.folder.target"
#: A folder copy reads the target to check that it isn't inside the source.
TARGET_FOLDER = fs.child_resource(TARGET, "Target", "COMPASS_FOLDER")
NEW_FOLDER = fj.folder(
    "ri.compass.main.folder.new", "Source-copy", parentFolderRid=TARGET
)
NEW_DATASET_RID = "ri.foundry.main.dataset.new"
#: ``Branch.list`` of a new dataset: only its default branch, no transactions.
COPY_BRANCHES = dj.page([dj.branch("master", None)])


def invoke(*args: str, **kwargs):
    return runner.invoke(app, list(args), **kwargs)


def json_lines(stderr: str) -> list:
    return [json.loads(line) for line in stderr.splitlines() if line.strip()]


def queue_dataset_copy(
    stub, name: str = "Source Dataset-copy", put_schema: Optional[dict] = None
) -> None:
    """Queue the responses of a dataset copy with one file and a schema.

    ``put_schema`` replaces the ``Dataset.put_schema`` response (the kwargs of
    ``stub.respond``).
    """
    stub.respond(json=SOURCE_DATASET)  # Resource.get
    stub.respond(json=fs.dataset(NEW_DATASET_RID, name, TARGET))  # Dataset.create
    stub.respond(json=COPY_BRANCHES)  # Branch.list of the copy
    stub.respond(json=fs.page([fs.dataset_file("part-0.parquet")]))  # File.list
    stub.respond(json=fs.transaction())  # Transaction.create
    stub.respond(content=b"data")  # File.content
    stub.respond(json=fs.dataset_file("part-0.parquet"))  # File.upload
    stub.respond(json=fs.transaction(status="COMMITTED"))  # Transaction.commit
    stub.respond(json=dj.schema_response())  # Dataset.get_schema
    stub.respond(**(put_schema or {"json": dj.schema_response()}))


def test_cp_dataset_json_prints_the_created_dataset(stub_foundry_http):
    queue_dataset_copy(stub_foundry_http)

    result = invoke("cp", fs.DATASET_RID, TARGET, "--format", "json")

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {
        "data": [
            fs.dataset(NEW_DATASET_RID, "Source Dataset-copy", TARGET),
        ]
    }
    assert result.stderr == ""  # progress messages are suppressed in JSON mode
    put_schema = stub_foundry_http.requests[-1]
    assert put_schema.url.path == f"/api/v2/datasets/{NEW_DATASET_RID}/putSchema"


def test_cp_dataset_table_reports_progress_on_stderr(stub_foundry_http):
    queue_dataset_copy(stub_foundry_http, name="Source Dataset (copy)")

    result = invoke("cp", fs.DATASET_RID, TARGET, "--name-suffix", " (copy)")

    assert result.exit_code == 0, result.output
    for expected in ("FOUNDRY_DATASET", "Source Dataset (copy)", NEW_DATASET_RID):
        assert expected in result.stdout
    assert "Copying dataset 'Source Dataset'" in result.stderr
    assert "Copied dataset schema (PARQUET reader)" in result.stderr
    assert "Copied 0 folder(s) and 1 dataset(s); 0 skipped, 0 failed" in result.stderr
    assert "Copying" not in result.stdout


def test_cp_another_branch_creates_it_on_the_copy(stub_foundry_http):
    """`--branch develop` could never succeed: the copy has only its default
    branch, so the SNAPSHOT transaction on develop failed (#181 review)."""
    stub = stub_foundry_http
    stub.respond(json=SOURCE_DATASET)  # Resource.get
    stub.respond(json=fs.dataset(NEW_DATASET_RID, "Source Dataset-copy", TARGET))
    stub.respond(json=COPY_BRANCHES)  # Branch.list of the copy: master only
    stub.respond(json=dj.branch("develop", None))  # Branch.create
    stub.respond(json=fs.page([fs.dataset_file("part-0.csv")]))  # File.list
    stub.respond(json=fs.transaction())  # Transaction.create
    stub.respond(content=b"data")  # File.content
    stub.respond(json=fs.dataset_file("part-0.csv"))  # File.upload
    stub.respond(json=fs.transaction(status="COMMITTED"))  # Transaction.commit

    result = invoke(
        "cp", fs.DATASET_RID, TARGET, "--branch", "develop", "--no-schema", "-f", "json"
    )

    assert result.exit_code == 0, result.output
    calls = [(r.method, r.url.path, dict(r.url.params)) for r in stub.requests]
    copy = f"/api/v2/datasets/{NEW_DATASET_RID}"
    assert calls[2:6] == [
        ("GET", f"{copy}/branches", {}),
        ("POST", f"{copy}/branches", {}),
        ("GET", f"/api/v2/datasets/{fs.DATASET_RID}/files", {"branchName": "develop"}),
        ("POST", f"{copy}/transactions", {"branchName": "develop"}),
    ]
    assert json.loads(stub.requests[3].content) == {"name": "develop"}


def test_cp_csv_dataset_sets_no_schema_and_hints_schema_apply(stub_foundry_http):
    """Foundry reads a CSV header row as data under a putSchema schema (#242)."""
    stub = stub_foundry_http
    stub.respond(json=SOURCE_DATASET)  # Resource.get
    stub.respond(json=fs.dataset(NEW_DATASET_RID, "Source Dataset-copy", TARGET))
    stub.respond(json=COPY_BRANCHES)  # Branch.list of the copy
    stub.respond(json=fs.page([fs.dataset_file("part-0.csv")]))  # File.list
    stub.respond(json=fs.transaction())  # Transaction.create
    stub.respond(content=b"id\n1\n")  # File.content
    stub.respond(json=fs.dataset_file("part-0.csv"))  # File.upload
    stub.respond(json=fs.transaction(status="COMMITTED"))  # Transaction.commit

    result = invoke("cp", fs.DATASET_RID, TARGET, "--format", "json")

    assert result.exit_code == 0, result.output
    paths = [request.url.path for request in stub.requests]
    assert not any(path.endswith(("/getSchema", "/putSchema")) for path in paths)
    [warning] = json_lines(result.stderr)
    assert warning["type"] == "warning"
    assert f"pltr dataset schema apply {NEW_DATASET_RID}" in warning["message"]


def test_cp_no_schema_copies_only_the_files(stub_foundry_http):
    queue_dataset_copy(stub_foundry_http)

    result = invoke("cp", fs.DATASET_RID, TARGET, "--no-schema", "-f", "json")

    assert result.exit_code == 0, result.output
    paths = [request.url.path for request in stub_foundry_http.requests]
    assert not any(path.endswith(("/getSchema", "/putSchema")) for path in paths)


def test_cp_folder_recursive(stub_foundry_http):
    stub_foundry_http.respond(json=SOURCE_FOLDER)
    stub_foundry_http.respond(json=TARGET_FOLDER)
    stub_foundry_http.respond(json=NEW_FOLDER)
    stub_foundry_http.respond(json=fs.page([]))

    result = invoke("cp", SOURCE_FOLDER["rid"], TARGET, "-r", "-f", "csv")

    assert result.exit_code == 0, result.output
    assert list(csv.DictReader(io.StringIO(result.stdout))) == [
        {
            "Type": "COMPASS_FOLDER",
            "Name": "Source-copy",
            "RID": NEW_FOLDER["rid"],
            "Parent Folder": TARGET,
        }
    ]


def test_cp_folder_without_recursive_is_a_usage_error(stub_foundry_http):
    stub_foundry_http.respond(json=SOURCE_FOLDER)

    result = invoke("cp", SOURCE_FOLDER["rid"], TARGET, "--format", "json")

    assert result.exit_code == 2
    assert result.stdout == ""
    error = json_lines(result.stderr)[-1]
    assert error["type"] == "usage_error"
    assert "--recursive" in error["message"]


def test_cp_dry_run_lists_the_sources(stub_foundry_http):
    stub_foundry_http.respond(json=SOURCE_FOLDER)
    stub_foundry_http.respond(json=TARGET_FOLDER)
    stub_foundry_http.respond(json=fs.page([SOURCE_DATASET]))

    result = invoke("cp", SOURCE_FOLDER["rid"], TARGET, "-r", "--dry-run", "-f", "json")

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {
        "data": [fj.sdk_json(SOURCE_FOLDER), fj.sdk_json(SOURCE_DATASET)]
    }
    assert [request.method for request in stub_foundry_http.requests] == [
        "GET",
        "GET",
        "GET",
    ]


@pytest.mark.parametrize("dry_run", [[], ["--dry-run"]])
def test_cp_folder_into_itself_is_a_usage_error(stub_foundry_http, dry_run):
    """It used to copy the copy into itself without end (#181 review)."""
    stub_foundry_http.respond(json=SOURCE_FOLDER)

    result = invoke(
        "cp", SOURCE_FOLDER["rid"], SOURCE_FOLDER["rid"], "-r", *dry_run, "-f", "json"
    )

    assert result.exit_code == 2
    assert result.stdout == ""
    error = json_lines(result.stderr)[-1]
    assert error["type"] == "usage_error"
    assert "into itself" in error["message"]
    assert len(stub_foundry_http.requests) == 1  # nothing created


def test_cp_folder_into_a_subfolder_is_a_usage_error(stub_foundry_http):
    inside = fs.child_resource(TARGET, "Sub", "COMPASS_FOLDER")
    inside["path"] = SOURCE_FOLDER["path"] + "/Sub"
    stub_foundry_http.respond(json=SOURCE_FOLDER)
    stub_foundry_http.respond(json=inside)

    result = invoke("cp", SOURCE_FOLDER["rid"], TARGET, "-r")

    assert result.exit_code == 2
    assert "is inside it" in result.stderr
    assert f"parent folder {SOURCE_FOLDER['parentFolderRid']}" in result.stderr
    assert [request.method for request in stub_foundry_http.requests] == [
        "GET",
        "GET",
    ]


def test_cp_dry_run_table_says_what_it_would_do(stub_foundry_http):
    stub_foundry_http.respond(json=SOURCE_DATASET)

    result = invoke("cp", fs.DATASET_RID, TARGET, "--dry-run")

    assert result.exit_code == 0, result.output
    assert "[DRY-RUN] Would copy dataset 'Source Dataset'" in result.stderr
    assert "Would copy 0 folder(s) and 1 dataset(s)" in result.stderr
    assert fs.DATASET_RID in result.stdout


def test_cp_source_not_found(stub_foundry_http):
    stub_foundry_http.respond(
        404,
        json=fj.error("ResourceNotFound", parameters={"resourceRid": fs.DATASET_RID}),
    )

    result = invoke("cp", fs.DATASET_RID, TARGET, "--format", "json")

    assert result.exit_code == 5
    assert result.stdout == ""
    assert json_lines(result.stderr)[-1]["errorName"] == "ResourceNotFound"


def test_cp_partial_failure_prints_what_was_created_and_fails(stub_foundry_http):
    one = fs.child_resource("ri.compass.main.folder.one", "One", "COMPASS_FOLDER")
    stub_foundry_http.respond(json=SOURCE_FOLDER)
    stub_foundry_http.respond(json=TARGET_FOLDER)
    stub_foundry_http.respond(json=NEW_FOLDER)
    stub_foundry_http.respond(json=fs.page([one]))
    stub_foundry_http.respond(
        403,
        json=fj.error(
            "CreateFolderPermissionDenied",
            "PERMISSION_DENIED",
            {"parentFolderRid": NEW_FOLDER["rid"]},
        ),
    )

    result = invoke("cp", SOURCE_FOLDER["rid"], TARGET, "-r", "--format", "json")

    assert result.exit_code == 4  # the first failure's exit code
    assert json.loads(result.stdout) == {"data": [fj.sdk_json(NEW_FOLDER)]}
    lines = json_lines(result.stderr)
    assert lines[0]["type"] == "warning"
    assert "Failed to copy 'One'" in lines[0]["message"]
    error = lines[-1]
    assert error["type"] == "permission_denied"
    assert error["errorName"] == "CreateFolderPermissionDenied"
    assert error["message"].startswith("1 item(s) could not be copied")


def test_cp_failed_dataset_copy_is_cleaned_up(stub_foundry_http):
    stub_foundry_http.respond(json=SOURCE_DATASET)
    stub_foundry_http.respond(
        json=fs.dataset(NEW_DATASET_RID, "Source Dataset-copy", TARGET)
    )
    stub_foundry_http.respond(json=COPY_BRANCHES)
    stub_foundry_http.respond(json=fs.page([fs.dataset_file("part-0.csv")]))
    stub_foundry_http.respond(json=fs.transaction())
    stub_foundry_http.respond(content=b"data")
    stub_foundry_http.respond(
        403,
        json=fj.error(
            "UploadFilePermissionDenied",
            "PERMISSION_DENIED",
            {
                "datasetRid": NEW_DATASET_RID,
                "transactionRid": fs.TRANSACTION_RID,
                "path": "part-0.csv",
            },
        ),
    )
    stub_foundry_http.respond(json=fs.transaction(status="ABORTED"))
    stub_foundry_http.respond(204)  # Resource.delete (to the trash)

    result = invoke("cp", fs.DATASET_RID, TARGET, "--format", "json")

    assert result.exit_code == 4
    assert result.stdout == ""
    lines = json_lines(result.stderr)
    assert [line["type"] for line in lines[:-1]] == ["warning", "warning"]
    assert "Removing the partly copied dataset" in lines[1]["message"]
    error = lines[-1]
    assert error["errorName"] == "UploadFilePermissionDenied"
    assert error["message"].startswith("Failed to copy the files")
    trash = stub_foundry_http.requests[-1]
    assert (trash.method, trash.url.path) == (
        "DELETE",
        f"/api/v2/filesystem/resources/{NEW_DATASET_RID}",
    )


def test_cp_ctrl_c_cleans_up_the_copy(stub_foundry_http, monkeypatch):
    stub = stub_foundry_http
    stub.respond(json=SOURCE_DATASET)
    stub.respond(json=fs.dataset(NEW_DATASET_RID, "Source Dataset-copy", TARGET))
    stub.respond(json=COPY_BRANCHES)
    stub.respond(json=fs.page([fs.dataset_file("part-0.csv")]))
    stub.respond(json=fs.transaction())  # Transaction.create
    stub.respond(json=fs.transaction(status="ABORTED"))  # abort
    stub.respond(204)  # Resource.delete (to the trash)
    queued = stub.next_response

    def next_response(request):
        if request.url.path.endswith("/content"):
            raise KeyboardInterrupt  # Ctrl-C while downloading
        return queued(request)

    monkeypatch.setattr(stub, "next_response", next_response)

    result = invoke("cp", fs.DATASET_RID, TARGET)

    assert result.exit_code == 130  # Typer's exit code for Ctrl-C (128 + SIGINT)
    assert result.stdout == ""
    assert f"Rolled back transaction {fs.TRANSACTION_RID}" in result.stderr
    assert "Removing the partly copied dataset" in result.stderr
    abort, trash = stub.requests[-2:]
    assert abort.url.path.endswith(f"/transactions/{fs.TRANSACTION_RID}/abort")
    assert (trash.method, trash.url.path) == (
        "DELETE",
        f"/api/v2/filesystem/resources/{NEW_DATASET_RID}",
    )


def test_cp_failed_schema_copy_fails_the_dataset_copy(stub_foundry_http):
    invalid = fj.error(
        "InvalidSchema",
        "INVALID_ARGUMENT",
        {"errorType": "INVALID_FIELD", "message": "Unsupported field type"},
    )
    queue_dataset_copy(
        stub_foundry_http, put_schema={"status_code": 400, "json": invalid}
    )
    stub_foundry_http.respond(204)  # Resource.delete (to the trash)

    result = invoke("cp", fs.DATASET_RID, TARGET, "--format", "json")

    assert result.exit_code == 6
    assert result.stdout == ""
    error = json_lines(result.stderr)[-1]
    assert error["errorName"] == "InvalidSchema"
    assert error["message"].startswith("Failed to copy the schema")


def test_cp_debug_is_deprecated(stub_foundry_http):
    stub_foundry_http.respond(json=SOURCE_DATASET)

    result = invoke("cp", fs.DATASET_RID, TARGET, "--dry-run", "--debug", "-f", "json")

    assert result.exit_code == 0, result.output
    assert json_lines(result.stderr) == [
        {
            "type": "warning",
            "message": "--debug is deprecated; set PLTR_DEBUG=1 to see tracebacks.",
        }
    ]
    assert "--debug" not in invoke("cp", "--help").stdout


def test_cp_profile_short_flag(stub_foundry_http):
    stub_foundry_http.respond(json=SOURCE_DATASET)

    result = invoke("cp", fs.DATASET_RID, TARGET, "--dry-run", "-p", "dev")

    assert result.exit_code == 0, result.output
