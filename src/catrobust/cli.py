"""Command line interface.

    python -m catrobust validate                      # Monte Carlo, no data needed
    python -m catrobust synthetic                     # full pipeline on known-truth data
    python -m catrobust download era5 --start 1979 --end 2022 [--backend wb2|cds]
    python -m catrobust download 20crv3 --start 1980 --end 2015
    python -m catrobust repair-20crv3                 # re-fetch truncated slices
    python -m catrobust download jra3q --start 1980 --end 2015
    python -m catrobust process era5 jra3q 20crv3
    python -m catrobust experiments --out results/real
"""
import argparse
import shutil
import sys
import time
from pathlib import Path

from . import pipeline as pl
from .config import SOURCES


def _download(args):
    from .data import cr20v3, era5, jra3q

    fn = {"era5": lambda y: era5.download_year(y, args.backend),
          "20crv3": cr20v3.download_year, "jra3q": jra3q.download_year}[args.source]
    from .data.common import processed_path, raw_path

    for y in range(args.start, args.end + 1):
        done = raw_path(args.source, y).exists() or processed_path(args.source, y).exists()
        if done and not args.overwrite:
            print(f"{args.source} {y}: already downloaded or processed")
            continue
        for attempt in range(3):
            try:
                t0 = time.time()
                p = fn(y)
                print(f"{args.source} {y}: {p} ({time.time() - t0:.0f} s)")
                break
            except Exception as exc:  # network errors: retry, then report
                print(f"{args.source} {y}: attempt {attempt + 1} failed: {exc}", file=sys.stderr)
                time.sleep(10 * (attempt + 1))


def _repair(args):
    from .data import cr20v3
    from .data.common import raw_path

    for y in range(args.start, args.end + 1):
        if not raw_path("20crv3", y).exists():
            print(f"20crv3 {y}: missing, run download first")
            continue
        _, bad = cr20v3.repair_year(y)
        print(f"20crv3 {y}: " + (f"repaired {bad}" if bad else "ok"))


def _process(args):
    for s in args.sources:
        paths = pl.process_source(s, overwrite=args.overwrite)
        print(f"{s}: {len(paths)} years processed")


def _experiments(args):
    from .experiments import run_all

    sources = list(args.sources)
    if {"era5", "jra3q"} <= set(sources) and pl.available_years("jra3q"):
        # sampling control: ERA5 kept only on the JRA-3Q sample dates
        sources.append(pl.matched_subsample("era5", "jra3q"))
    res = run_all(sources, args.out)
    print((Path(args.out) / "SUMMARY.md").read_text())
    return res


def _validate(args):
    from .validation import run

    res = run(args.out, n_sim=args.n_sim)
    print(res["V1_false_positive_rate"])
    print(res["V2_min_detectable_step_80pct"])
    print(res["V3_trend_inflation"])


def _synthetic(args):
    from .data import common
    from .data.synthetic import disable_artifact, generate
    from .experiments import run_all

    work = Path(args.workdir)
    common.RAW_DIR = work / "raw"
    common.PROCESSED_DIR = work / "processed"
    if work.exists() and args.clean:
        shutil.rmtree(work)
    t0 = time.time()
    if args.no_artifact:
        disable_artifact()
    generate()
    for s in SOURCES:
        pl.process_source(s)
    pl.clear_cache()
    tag = "SYNTHETIC DATA, NO ARTIFACT (negative control)" if args.no_artifact \
        else "SYNTHETIC DATA with a known 1997 artifact"
    run_all(list(SOURCES), args.out, tag)
    print(f"synthetic run done in {time.time() - t0:.0f} s")
    print((Path(args.out) / "SUMMARY.md").read_text())


def main(argv=None):
    p = argparse.ArgumentParser(prog="catrobust", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("download")
    d.add_argument("source", choices=SOURCES)
    d.add_argument("--start", type=int, default=1980)
    d.add_argument("--end", type=int, default=2015)
    d.add_argument("--backend", choices=("cds", "wb2"), default="wb2")
    d.add_argument("--overwrite", action="store_true")
    d.set_defaults(func=_download)

    r = sub.add_parser("repair-20crv3")
    r.add_argument("--start", type=int, default=1980)
    r.add_argument("--end", type=int, default=2015)
    r.set_defaults(func=_repair)

    pr = sub.add_parser("process")
    pr.add_argument("sources", nargs="*", default=list(SOURCES))
    pr.add_argument("--overwrite", action="store_true")
    pr.set_defaults(func=_process)

    e = sub.add_parser("experiments")
    e.add_argument("--sources", nargs="*", default=list(SOURCES))
    e.add_argument("--out", default="results/real")
    e.set_defaults(func=_experiments)

    v = sub.add_parser("validate")
    v.add_argument("--out", default="results/validation")
    v.add_argument("--n-sim", type=int, default=1000)
    v.set_defaults(func=_validate)

    s = sub.add_parser("synthetic")
    s.add_argument("--out", default="results/synthetic")
    s.add_argument("--workdir", default="data/synthetic")
    s.add_argument("--clean", action="store_true")
    s.add_argument("--no-artifact", action="store_true",
                   help="negative control: no aircraft-era change in the data")
    s.set_defaults(func=_synthetic)


    args = p.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
