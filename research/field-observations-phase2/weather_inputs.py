"""Optional weather reranking inputs. Representative locations come from Phase 1."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from phase1_import import ROOT,load


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache",type=Path)
    args=p.parse_args()
    cache=args.cache.resolve()
    if cache.is_relative_to(ROOT):
        p.error("Use an external private cache")
    load(cache)
    from weather import POINTS,jobs,query,record
    requests=jobs("archive","2024-09-01","2026-11-30","first")
    for name in ("hamamatsu","kakegawa","shizuoka"):
        latitude,longitude=POINTS[name]
        url=query("https://previous-runs-api.open-meteo.com/v1/forecast", latitude=latitude,longitude=longitude,
                   timezone="Asia/Tokyo",elevation="nan", start_date="2025-12-01",end_date="2026-11-30",
                   models="gfs_seamless",hourly="temperature_2m_previous_day1,precipitation_previous_day1")
        requests.append(("previous_eval_"+name,url))
    with ThreadPoolExecutor(3) as pool:
        futures=[(name,pool.submit(record,cache,name,url)) for name,url in requests]
        errors=False
        for name,task in futures:
            try:
                result=task.result()
                print(name,result["sha256"])
            except (OSError,ValueError) as err:
                print(name,type(err).__name__)
                errors=True
    return int(errors)


if __name__=="__main__":
    raise SystemExit(main())
