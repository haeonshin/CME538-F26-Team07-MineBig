"""Run the whole MineBig project with one command: raw MSHA files -> every notebook -> the main notebook.

    python run_pipeline.py                  # everything, in order (about 20-25 minutes)
    python run_pipeline.py --from 06        # start at step 06 (earlier outputs must already exist)
    python run_pipeline.py --only 06 07     # just these steps
    python run_pipeline.py --skip 07        # everything except the map
    python run_pipeline.py --list           # show the steps and stop

What it does
1. Checks that the five raw MSHA files and their definition files are in data/raw/, and records each raw file's
   size and SHA-256 fingerprint (reports/raw_data_manifest.csv), so the exact data snapshot can be identified.
2. Executes each notebook in place ("Restart Kernel and Run All"), saving its outputs inside the .ipynb.
   It stops at the first notebook that fails, so a later notebook never runs on stale inputs.
3. Checks that every notebook wrote the files it is expected to write.
4. Combines the data-quality logs of all notebooks into data/processed/data_quality_log_all.csv and fails if any
   check has status FAIL.
5. Writes a run record: reports/pipeline_run.md and reports/pipeline_run.json (versions, timings, results).

Step order follows the data: 08 (warning-sign standards) runs before 06 because 06 tests 08's hazard-family features.
Notebook 05 (injury severity) is a self-contained package in Notebook05_Submission/ with its own hash-checked data
snapshot, and runs from that folder.

Notebooks are executed with Jupyter's nbclient (installed by requirements.txt). Without it, a small built-in executor
(src/notebook_runner.py) is used.
"""
import argparse
import datetime as dt
import hashlib
import importlib
import json
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NB, RAW, PROCESSED, FIGURES, REPORTS = (ROOT / "notebooks", ROOT / "data" / "raw", ROOT / "data" / "processed",
                                        ROOT / "figures", ROOT / "reports")
NB05 = ROOT / "Notebook05_Submission"
MSHA_SOURCE = "https://arlweb.msha.gov/OpenGovernmentData/OGIMSHA.asp"   # MSHA Open Government Data
P = "data/processed"

# step id, notebook (relative to the project root), what it does, files it must write (relative to the project root)
STEPS = [
    ("00", "notebooks/00_data_investigation.ipynb", "Validate the five raw MSHA files",
     [f"{P}/data_quality_log_00.csv", f"{P}/missing_profile_00.csv"]),
    ("01", "notebooks/01_accidents_eda.ipynb", "Clean injuries, severity targets, injury EDA",
     [f"{P}/injuries_clean.csv.gz", f"{P}/data_quality_log_01.csv"]),
    ("02", "notebooks/02_employment_and_rates.ipynb", "Operator hours, mine-year exposure, injury rates",
     [f"{P}/mine_year_exposure.csv.gz", f"{P}/data_quality_log_02.csv"]),
    ("03", "notebooks/03_inspections_and_violations.ipynb", "Inspections and violations by mine-year",
     [f"{P}/inspections_mine_year.csv.gz", f"{P}/violations_mine_year.csv.gz", f"{P}/data_quality_log_03.csv"]),
    ("04", "notebooks/04_mine_year_table_and_target.ipynb", "Integrated mine-year table and next-year targets",
     [f"{P}/mine_year_table.csv.gz", f"{P}/injuries_model.csv.gz", f"{P}/merge_attrition_04.csv",
      f"{P}/data_quality_log_04.csv"]),
    ("08", "notebooks/08_warning_sign_standards.ipynb", "Warning-sign standards and hazard families",
     [f"{P}/warning_sign_standards.csv", f"{P}/hazard_family_results.csv", f"{P}/hazard_family_features.csv.gz",
      f"{P}/data_quality_log_08.csv"]),
    ("05", "Notebook05_Submission/05_injury_severity_submission.ipynb", "Injury severity models (RQ2)",
     ["Notebook05_Submission/reports/notebook05/core/final_test/final_metrics.csv",
      "Notebook05_Submission/reports/notebook05/core/submission_robustness/summary.csv",
      "Notebook05_Submission/figures/01_final_precision_recall.png"]),
    ("06", "notebooks/06_next_year_risk_model.ipynb", "Next-year injury-rate model, robustness checks, 2026 forecast",
     [f"{P}/predictions_2026.csv", f"{P}/predictions_test.csv", f"{P}/forecast_intervals_2026.csv",
      f"{P}/validation_results_06.csv", f"{P}/test_intervals_06.csv", f"{P}/acceptance_06.csv",
      f"{P}/split_comparison_06.csv", f"{P}/confidence_summary_06.csv", f"{P}/spatial_by_state_06.csv",
      f"{P}/dress_rehearsal_predictions_06.csv",
      "models/next_year_gbm.joblib"]),
    ("07", "notebooks/07_interactive_map.ipynb", "Interactive risk map and spatial check",
     ["figures/mine_injury_map.html", "figures/map_state_rates_2021_2025.png", "figures/map_spatial_check_06.png"]),
    ("main", "notebooks/main_project_story.ipynb", "The project story, start to finish (read this first)",
     ["figures/main_pipeline.png", "figures/main_forecast_bands.png"]),
]
RAW_FILES = ["Accidents.txt", "Mines.txt", "MinesProdQuarterly.txt", "Inspections.txt", "Violations.txt"]
STEP_PACKAGES = {"07": ["geopandas", "folium"]}
PACKAGES = ["numpy", "pandas", "scipy", "sklearn", "matplotlib", "seaborn", "geopandas", "folium", "nbclient"]


def log(msg=""):
    print(msg, flush=True)


def sha256(path, block=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(block), b""):
            h.update(chunk)
    return h.hexdigest()


def raw_manifest():
    """Check the raw files and fingerprint them (a .zip counts for Violations.txt)."""
    rows, problems = [], []
    for name in RAW_FILES:
        path = RAW / name
        if not path.exists() and path.with_suffix(".zip").exists():
            path = path.with_suffix(".zip")
        if not path.exists():
            problems.append(f"missing data/raw/{name} (or .zip)")
            continue
        definition = RAW / name.replace(".txt", "_Definition_File.txt")
        if not definition.exists():
            problems.append(f"missing data/raw/{definition.name} (notebook 00 compares the data with it)")
        stat = path.stat()
        log(f"  {path.name:28s} {stat.st_size / 1e6:9.1f} MB   fingerprinting ...")
        rows.append({"file": path.name, "bytes": stat.st_size,
                     "modified": dt.datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"),
                     "sha256": sha256(path), "source": MSHA_SOURCE})
    return rows, problems


def versions():
    out = {"python": platform.python_version(), "platform": platform.platform()}
    for p in PACKAGES:
        try:
            out[p] = importlib.import_module(p).__version__
        except Exception:
            out[p] = "not installed"
    return out


def execute(nb_path):
    """Run one notebook in place, from its own folder. Returns (ok, error_text)."""
    try:
        import nbformat
        from nbclient import NotebookClient
        from nbclient.exceptions import CellExecutionError
    except ImportError:
        sys.path.insert(0, str(ROOT))
        from src.notebook_runner import run
        messages = []
        ok = run(str(nb_path), str(nb_path.parent), log=lambda m: (messages.append(m), log(m)))
        return ok, "" if ok else messages[-1]
    nb = nbformat.read(nb_path, as_version=4)
    client = NotebookClient(nb, timeout=None, kernel_name="python3",
                            resources={"metadata": {"path": str(nb_path.parent)}})
    try:
        client.execute()
        return True, ""
    except CellExecutionError as err:
        return False, str(err)[-3000:]
    finally:
        nbformat.write(nb, nb_path)


def combine_logs():
    import pandas as pd
    logs = [pd.read_csv(f, dtype={"notebook": str}) for f in sorted(PROCESSED.glob("data_quality_log_[0-9][0-9].csv"))]
    if not logs:
        return None
    all_logs = pd.concat(logs, ignore_index=True)
    all_logs.to_csv(PROCESSED / "data_quality_log_all.csv", index=False)
    return all_logs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="start", help="first step to run, e.g. 06")
    ap.add_argument("--only", nargs="+", help="run only these steps, e.g. 06 07")
    ap.add_argument("--skip", nargs="+", default=[], help="steps to skip, e.g. 07")
    ap.add_argument("--list", action="store_true", help="list the steps and stop")
    args = ap.parse_args()

    ids = [s[0] for s in STEPS]
    if args.list:
        for sid, nb, what, _ in STEPS:
            log(f"  {sid:>4}  {nb:58s} {what}")
        return
    for x in (args.only or []) + ([args.start] if args.start else []) + args.skip:
        if x not in ids:
            ap.error(f"unknown step {x!r}; steps are {', '.join(ids)}")
    chosen = args.only or (ids[ids.index(args.start):] if args.start else ids)
    chosen = [i for i in ids if i in chosen and i not in args.skip]
    for d in (REPORTS, PROCESSED, FIGURES):
        d.mkdir(parents=True, exist_ok=True)
    started = dt.datetime.now()
    record = {"started": started.isoformat(timespec="seconds"), "steps_requested": chosen, "skipped": args.skip,
              "environment": versions(), "steps": []}
    engine = ("nbclient" if record["environment"]["nbclient"] != "not installed"
              else "built-in executor (src/notebook_runner.py)")
    record["engine"] = engine
    log(f"MineBig pipeline · {started:%Y-%m-%d %H:%M} · engine: {engine}")
    log(f"Steps: {' -> '.join(chosen)}" + (f"   (skipped: {', '.join(args.skip)})" if args.skip else ""))

    log("\n[1/4] Raw data check")
    manifest, problems = raw_manifest()
    if problems:
        for p in problems:
            log(f"  ERROR: {p}")
        log(f"Download the files from {MSHA_SOURCE} into data/raw/ (see README).")
        sys.exit(1)
    import pandas as pd
    pd.DataFrame(manifest).to_csv(REPORTS / "raw_data_manifest.csv", index=False)
    record["raw_data"] = manifest

    log("\n[2/4] Notebooks")
    failed = None
    for sid, nb, what, outputs in STEPS:
        if sid not in chosen:
            continue
        missing_pkgs = [p for p in STEP_PACKAGES.get(sid, []) if record["environment"].get(p) == "not installed"]
        if missing_pkgs:
            failed = sid
            msg = f"packages not installed: {', '.join(missing_pkgs)} (pip install -r requirements.txt, or --skip {sid})"
            record["steps"].append({"step": sid, "notebook": nb, "status": "FAILED", "seconds": 0, "error": msg})
            log(f"  {sid} {nb}: FAILED - {msg}")
            break
        log(f"  {sid} {nb} - {what}")
        t0 = time.time()
        ok, err = execute(ROOT / nb)
        secs = round(time.time() - t0, 1)
        missing_out = [o for o in outputs if not (ROOT / o).exists()] if ok else []
        status = "OK" if ok and not missing_out else "FAILED"
        entry = {"step": sid, "notebook": nb, "status": status, "seconds": secs}
        if not ok:
            entry["error"] = err
        if missing_out:
            entry["error"] = f"expected outputs not written: {missing_out}"
        record["steps"].append(entry)
        log(f"     {status} in {secs:,.0f} s" + (f" - {entry.get('error', '')[:300]}" if status != "OK" else ""))
        if status != "OK":
            failed = sid
            break

    log("\n[3/4] Data-quality logs")
    all_logs = combine_logs()
    if all_logs is not None:
        summary = all_logs.groupby(["notebook", "status"]).size().unstack(fill_value=0)
        for col in ["PASS", "FAIL", "INFO"]:
            if col not in summary:
                summary[col] = 0
        summary = summary[["PASS", "FAIL", "INFO"]]
        log(summary.to_string())
        record["data_quality"] = {nbk: {k: int(v) for k, v in row.items()} for nbk, row in summary.iterrows()}
        n_fail = int(summary["FAIL"].sum())
        if n_fail:
            log(f"  {n_fail} FAILED check(s):")
            log(all_logs[all_logs["status"] == "FAIL"].to_string())
            failed = failed or "data-quality"

    log("\n[4/4] Run record")
    record["finished"] = dt.datetime.now().isoformat(timespec="seconds")
    record["total_minutes"] = round((dt.datetime.now() - started).total_seconds() / 60, 1)
    record["result"] = "SUCCESS" if not failed else f"FAILED at {failed}"
    (REPORTS / "pipeline_run.json").write_text(json.dumps(record, indent=2, default=str))
    lines = ["# Pipeline run record", "",
             f"- **Result:** {record['result']}",
             f"- **Started:** {record['started']} · **Finished:** {record['finished']} · "
             f"**Total:** {record['total_minutes']} min",
             f"- **Engine:** {engine}",
             f"- **Steps requested:** {', '.join(chosen)}" + (f" (skipped: {', '.join(args.skip)})" if args.skip else ""),
             "", "## Steps", "", "| Step | Notebook | Status | Time (s) |", "|---|---|---|---:|"]
    lines += [f"| {s['step']} | {s['notebook']} | {s['status']} | {s['seconds']:,.0f} |" for s in record["steps"]]
    for s in record["steps"]:
        if s.get("error"):
            lines += ["", f"**{s['step']} error:** `{s['error'][:500]}`"]
    if record.get("data_quality"):
        lines += ["", "## Data-quality checks (all notebooks)", "", "| Notebook | PASS | FAIL | INFO |",
                  "|---|---:|---:|---:|"]
        lines += [f"| {k} | {v['PASS']} | {v['FAIL']} | {v['INFO']} |" for k, v in record["data_quality"].items()]
    lines += ["", "## Raw data snapshot", "", f"Source: {MSHA_SOURCE}", "", "| File | Size (MB) | SHA-256 |",
              "|---|---:|---|"]
    lines += [f"| {m['file']} | {m['bytes'] / 1e6:,.1f} | `{m['sha256'][:16]}…` |" for m in manifest]
    lines += ["", "## Environment", ""] + [f"- {k}: {v}" for k, v in record["environment"].items()]
    (REPORTS / "pipeline_run.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    log(f"  {record['result']} · written reports/pipeline_run.md and reports/pipeline_run.json")
    sys.exit(0 if not failed else 1)


if __name__ == "__main__":
    main()
