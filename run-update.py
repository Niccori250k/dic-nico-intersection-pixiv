#!/usr/bin/env python3
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RAW_DATA_FILES = (
    "cache/nico-raw.txt",
    "cache/pixiv-raw.txt",
    "cache/nico-special-yomi.txt",
    "cache/pixiv-sitemap-cache.txt",
)
STAGED_FILES = RAW_DATA_FILES + ("cache/scrape-completed-at.txt",)
COMMIT_MESSAGE = "Update raw dictionary data"


def log(message):
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    formatted = "[{}] [run-update] {}".format(timestamp, message)
    print(formatted, flush=True)
    try:
        log_path = ROOT / "cache" / "log.txt"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as log_file:
            log_file.write(formatted + "\n")
    except OSError as error:
        print(
            "[{}] [run-update] Warning: could not write log: {}".format(
                timestamp, error
            ),
            file=sys.stderr,
            flush=True,
        )


def run_command(arguments, capture_stdout=False):
    try:
        return subprocess.run(
            arguments,
            cwd=str(ROOT),
            check=False,
            stdout=subprocess.PIPE if capture_stdout else None,
            text=capture_stdout,
            encoding="utf-8" if capture_stdout else None,
            errors="replace" if capture_stdout else None,
        )
    except OSError as error:
        log("Error: could not run {}: {}".format(arguments[0], error))
        return None


def main():
    log("Starting automatic dictionary raw data update...")

    log("Running git pull...")
    pull_result = run_command(["git", "pull"])
    if pull_result is None or pull_result.returncode != 0:
        log("Warning: git pull failed. Proceeding anyway...")

    log("Running {} scrape_raw.py...".format(sys.executable))
    scrape_result = run_command([sys.executable, "scrape_raw.py"])
    if scrape_result is None or scrape_result.returncode != 0:
        log("Error: Python scraper failed. Aborting commit/push.")
        return 1

    log("Checking for changes in raw data files...")
    status_result = run_command(
        ["git", "status", "--porcelain", "--"] + list(RAW_DATA_FILES),
        capture_stdout=True,
    )
    if status_result is None or status_result.returncode != 0:
        log("Error: could not check git status.")
        return 1

    if not status_result.stdout.strip():
        log("No changes in raw data. Nothing to push.")
        log("Update process finished.")
        return 0

    log("Changes detected. Preparing to commit and push...")
    add_result = run_command(["git", "add", "--"] + list(STAGED_FILES))
    if add_result is None or add_result.returncode != 0:
        log("Error: git add failed. Aborting commit/push.")
        return 1

    commit_result = run_command(["git", "commit", "-m", COMMIT_MESSAGE])
    if commit_result is None or commit_result.returncode != 0:
        log("Error: git commit failed. Aborting push.")
        return 1

    log("Pushing changes to GitHub...")
    push_result = run_command(["git", "push"])
    if push_result is None or push_result.returncode != 0:
        log("Error: git push failed.")
        return 1

    log("Successfully pushed updated raw data to GitHub.")
    log("Update process finished.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
