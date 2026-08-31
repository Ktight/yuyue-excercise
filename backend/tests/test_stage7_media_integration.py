import os
from pathlib import Path
import subprocess
import uuid

import pytest


@pytest.mark.parametrize("attempt", range(3))
def test_stage7_script_enforces_child_deadline_and_cleans_owned_process_and_temp(attempt):
    repo = Path(__file__).resolve().parents[2]
    result = subprocess.run(
        [
            "powershell.exe", "-ExecutionPolicy", "Bypass", "-File",
            str(repo / "scripts" / "verify_stage7_media.ps1"),
            "-BootstrapPython", os.environ.get("STAGE7_BOOTSTRAP_PYTHON", "python.exe"),
            "-TotalTimeoutSeconds", "12", "-StageTimeoutSeconds", "6",
            "-TestChildSleepSeconds", "30",
        ],
        cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
    )
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "stage_timeout:deadline-probe:6s" in output
    temp_lines = [line for line in output.splitlines() if line.startswith("stage7_temp=")]
    assert len(temp_lines) == 1
    assert not Path(temp_lines[0].split("=", 1)[1]).exists()
    pid_lines = [line for line in output.splitlines() if line.startswith("stage=deadline-probe pid=")]
    assert len(pid_lines) == 1
    pid = pid_lines[0].rsplit("=", 1)[1]
    tree_line = next(line for line in output.splitlines() if line.startswith("owned_process_tree="))
    registered_tree = tree_line.split("=", 1)[1].split(",")
    assert pid in registered_tree
    assert len(registered_tree) >= 2
    probe = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", f"if(Get-Process -Id {pid} -ErrorAction SilentlyContinue){{exit 1}}"],
        timeout=10,
    )
    assert probe.returncode == 0
    for registered_pid in registered_tree:
        registered_probe = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", f"if(Get-Process -Id {registered_pid} -ErrorAction SilentlyContinue){{exit 1}}"],
            timeout=10,
        )
        assert registered_probe.returncode == 0


def test_stage7_script_bounds_cleanup_and_still_restores_temp_and_environment():
    repo = Path(__file__).resolve().parents[2]
    sentinel = "stage7-parent-sentinel"
    environment = os.environ.copy()
    environment["DJANGO_DATABASE_URL"] = sentinel
    result = subprocess.run(
        [
            "powershell.exe", "-ExecutionPolicy", "Bypass", "-File",
            str(repo / "scripts" / "verify_stage7_media.ps1"),
            "-BootstrapPython", environment.get("STAGE7_BOOTSTRAP_PYTHON", "python.exe"),
            "-TotalTimeoutSeconds", "18", "-StageTimeoutSeconds", "10",
            "-CleanupTimeoutSeconds", "2", "-TestChildSleepSeconds", "1",
            "-TestCleanupSleepSeconds", "30",
        ],
        cwd=repo, env=environment, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=26,
    )
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "cleanup_timeout:deadline-probe:2s" in output
    task_root = Path(next(line.split("=", 1)[1] for line in output.splitlines() if line.startswith("stage7_temp=")))
    assert not task_root.exists()
    assert os.environ.get("DJANGO_DATABASE_URL") != sentinel


@pytest.mark.skipif(os.environ.get("RUN_STAGE7_RESOURCE_CONTRACT") != "1", reason="real PG/MinIO contract is opt-in")
def test_stage7_script_cleans_only_registered_resources_and_preserves_parallel_resources():
    repo = Path(__file__).resolve().parents[2]
    token = uuid.uuid4().hex
    external_db = f"ny54_external_{token}"
    external_prefix = f"external-stage7/{token}/"

    def docker(*arguments, check=True):
        return subprocess.run(
            ["docker", *arguments], cwd=repo, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=30, check=check,
        )

    docker("compose", "exec", "-T", "postgres", "createdb", "-U", "newyoga", external_db)
    docker(
        "run", "--rm", "--network", "newyoga_default", "--entrypoint", "/bin/sh",
        "quay.io/minio/mc:RELEASE.2025-04-16T18-13-26Z", "-c",
        f"mc alias set local http://minio:9000 newyoga-minio newyoga-minio-local-secret >/dev/null && printf external | mc pipe local/newyoga-media/{external_prefix}sentinel",
    )
    environment = os.environ.copy()
    environment["DJANGO_DATABASE_URL"] = "stage7-parent-sentinel"
    environment["RUN_STAGE7_RESOURCE_CONTRACT"] = "0"
    try:
        result = subprocess.run(
            [
                "powershell.exe", "-ExecutionPolicy", "Bypass", "-File",
                str(repo / "scripts" / "verify_stage7_media.ps1"),
                "-BootstrapPython", environment["STAGE7_BOOTSTRAP_PYTHON"],
                "-Database", "postgres", "-SkipReleaseStages",
                "-TotalTimeoutSeconds", "900", "-StageTimeoutSeconds", "300",
                "-CleanupTimeoutSeconds", "2", "-TestCleanupSleepSeconds", "30",
            ], cwd=repo, env=environment, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=930,
        )
        output = result.stdout + result.stderr
        assert result.returncode != 0, output
        assert "cleanup_timeout:deadline-probe:2s" in output
        assert "stage7_media_database_vendor=postgresql" in output
        owned_db = next(line.split("=", 1)[1] for line in output.splitlines() if line.startswith("stage7_media_database_name="))
        assert owned_db.startswith("ny54_")
        assert "stage7_cleanup=complete" not in output
        task_root = Path(next(line.split("=", 1)[1] for line in output.splitlines() if line.startswith("stage7_temp=")))
        assert not task_root.exists()
        dbs = docker(
            "compose", "exec", "-T", "postgres", "psql", "-U", "newyoga", "-d", "postgres", "-tA", "-c",
            f"SELECT datname FROM pg_database WHERE datname IN ('{owned_db}','test_{owned_db}','{external_db}') ORDER BY datname;",
        ).stdout.splitlines()
        assert dbs == [external_db]
        external = docker(
            "run", "--rm", "--network", "newyoga_default", "--entrypoint", "/bin/sh",
            "quay.io/minio/mc:RELEASE.2025-04-16T18-13-26Z", "-c",
            f"mc alias set local http://minio:9000 newyoga-minio newyoga-minio-local-secret >/dev/null && mc stat local/newyoga-media/{external_prefix}sentinel >/dev/null",
        )
        assert external.returncode == 0
        assert os.environ.get("DJANGO_DATABASE_URL") != "stage7-parent-sentinel"
    finally:
        docker("compose", "exec", "-T", "postgres", "dropdb", "-U", "newyoga", "--if-exists", external_db, check=False)
        docker(
            "run", "--rm", "--network", "newyoga_default", "--entrypoint", "/bin/sh",
            "quay.io/minio/mc:RELEASE.2025-04-16T18-13-26Z", "-c",
            f"mc alias set local http://minio:9000 newyoga-minio newyoga-minio-local-secret >/dev/null && mc rm --recursive --force local/newyoga-media/{external_prefix} >/dev/null",
            check=False,
        )
