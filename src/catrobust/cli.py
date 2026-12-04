"""Command line interface.

    python -m catrobust validate                      # Monte Carlo, no data needed
    python -m catrobust synthetic                     # full pipeline on known-truth data
    python -m catrobust download era5 --start 1979 --end 2022 [--backend cds|wb2]
    python -m catrobust download 20crv3 --start 1980 --end 2015
    python -m catrobust download jra3q --start 1980 --end 2022
    python -m catrobust process era5 jra3q 20crv3
    python -m catrobust experiments --out results/real
    python -m catrobust jra3q-catalog                 # inspect GDEX catalog names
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
    from .data.common import raw_path

    for y in range(args.start, args.end + 1):
        if raw_path(args.source, y).exists() and not args.overwrite:
            print(f"{args.source} {y}: already downloaded")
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


def _process(args):
    for s in args.sources:
        paths = pl.process_source(s, overwrite=args.overwrite)
        print(f"{s}: {len(paths)} years processed")


def _experiments(args):
    from .experiments import run_all

    res = run_all(args.sources, args.out)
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
    d.add_argument("--backend", choices=("cds", "wb2"), default="cds")
    d.add_argument("--overwrite", action="store_true")
    d.set_defaults(func=_download)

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

    j = sub.add_parser("jra3q-catalog")
    j.set_defaults(func=lambda a: __import__("catrobust.data.jra3q", fromlist=["x"]).list_catalog())

    args = p.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
