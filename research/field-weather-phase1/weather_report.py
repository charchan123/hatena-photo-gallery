"""Validate provider responses and produce weather-only provenance and coverage."""
import argparse
import csv
from datetime import date
from hashlib import sha256
from html import unescape
from pathlib import Path
import re
from statistics import fmean

from weather import FIELDS, POINTS, checked_daily, load_json, outside_repo, write_json

TABLE = re.compile(r"<table\b[^>]*id=['\"]tablefix1['\"][^>]*>(.*?)</table>", re.S)
ROW = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.S)
CELL = re.compile(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", re.S)


def jma_number(value, *, rainfall=False):
    if rainfall and value == "--":
        return 0.0
    return float(value) if re.fullmatch(r"[+-]?\d+(?:\.\d+)?",value) else None


def jma_rows(html, normal):
    table = TABLE.search(html)
    if not table or not all(key in table[1] for key in ("降水量", "最高", "最低")):
        raise ValueError("Unexpected JMA monthly table")
    rows = {}
    for row in ROW.findall(table[1]):
        cells = [unescape(re.sub(r"<[^>]+>","",text)).strip() for text in CELL.findall(row)]
        if not cells or not re.fullmatch(r"\d+日?" if normal else r"\d+",cells[0]):
            continue
        # Select the documented columns. Quality-marked values remain missing.
        indices = (2,3,4,1) if normal else (6,7,8,3)
        day = int(cells[0].removesuffix("日"))
        rows[day] = tuple(jma_number(cells[i],rainfall=i==indices[-1]) for i in indices)
    if set(rows) != set(range(1,31)):
        raise ValueError("Expected 30 days for the September sample")
    return rows


def checked_bytes(cache, name):
    raw = (cache/f"{name}.raw").read_bytes()
    if sha256(raw).hexdigest() != load_json(cache/f"{name}.json")["sha256"]:
        raise ValueError("Cache digest mismatch for " + name)
    return raw


def report(cache, export=None):
    forecast, archive, jma, stations, archives = {}, {}, {}, {}, {}
    if export:
        export.mkdir(mode=0o700,parents=True,exist_ok=True)
    for point in POINTS:
        series = checked_daily(load_json(cache/f"archive_{point}.raw"))
        checked_bytes(cache,"archive_"+point)
        archive[point] = summarize(series)
        a, b = [checked_daily(load_json(cache/f"forecast_{point}_{label}.raw")) for label in ("first","second")]
        for label in ("first","second"):
            checked_bytes(cache,f"forecast_{point}_{label}")
        overlap = a.keys() & b.keys()
        forecast[point] = {**summarize(b),"overlap_days":len(overlap),
                           "changed_daily_values":sum(x!=y for d in overlap for x,y in zip(a[d],b[d])),
                           "provider_issue_time":None}
        if export:
            for label, records in (("era5",series),("forecast_first",a),("forecast_second",b)):
                with (export/f"{point}_{label}.csv").open("w",encoding="utf-8",newline="") as file:
                    writer = csv.writer(file)
                    writer.writerow(["date_jst","mean_c","max_c","min_c","precipitation_mm"])
                    writer.writerows((dt.isoformat(),*v) for dt,v in records.items())
        if point != "kakegawa":
            data = [jma_rows(checked_bytes(cache,f"jma_{kind}_{point}").decode(),kind=="normal")
                    for kind in ("daily","normal")]
            observed, normal = data
            good = [d for d in observed if all(v is not None for v in (*observed[d],*normal[d]))]
            stations[point] = {"valid_paired_days":len(good),
                "station_mean_normal_diff_c":round(fmean(observed[d][0]-normal[d][0] for d in good),2),
                "station_rain_mm":round(sum(observed[d][3] for d in good),2),
                "normal_rain_mm":round(sum(normal[d][3] for d in good),2),
                "era5_mean_minus_station_c":round(fmean(series[date(2025,9,d)][0]-observed[d][0] for d in good),2),
                "era5_rain_mm_same_days":round(sum(series[date(2025,9,d)][3] for d in good),2)}
    for pref in ("shizuoka","yamanashi"):
        checked_bytes(cache,f"jma_week_{pref}_first")
        checked_bytes(cache,f"jma_week_{pref}_second")
        a,b = [load_json(cache/f"jma_week_{pref}_{label}.raw")[-1] for label in ("first","second")]
        dates = b["timeSeries"][0]["timeDefines"]
        jma[pref] = {"issued":b["reportDatetime"],"from":dates[0][:10],"to":dates[-1][:10],"days":len(dates),
                     "same_issue_and_values":a==b,"public_precip_field":"probability_only"}
    for name in ("historical","previous","single"):
        checked_bytes(cache,name+"_trial")
        value = load_json(cache/f"{name}_trial.raw")["hourly"]
        archives[name] = {"from_jst":value["time"][0],"to_jst":value["time"][-1],"hours":len(value["time"]),
                          "nulls":{key:sum(v is None for v in values) for key,values in value.items() if key!="time"}}
    manifests = [load_json(cache/f"{name}.json") for name in (
        [f"archive_{site}" for site in POINTS] +
        [f"forecast_{site}_{label}" for site in POINTS for label in ("first","second")] +
        [f"jma_week_{pref}_{label}" for pref in jma for label in ("first","second")] +
        [f"jma_{kind}_{site}" for site in stations for kind in ("daily","normal")] +
        [name+"_trial" for name in archives])]
    return {"timezone":"Asia/Tokyo","era5":archive,"gfs_seamless":forecast,"jma_week":jma,
            "jma_station_september_2025_vs_1991_2020":stations,"forecast_archives":archives,
            "acquisitions":manifests}


def summarize(series):
    days = list(series)
    return {"from":days[0].isoformat(),"to":days[-1].isoformat(),"days":len(days),
            "nulls":dict(zip(FIELDS,(sum(v is None for v in x) for x in zip(*series.values()))))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=outside_repo)
    parser.add_argument("--export-weather-csv", type=outside_repo)
    args = parser.parse_args()
    write_json(args.cache/"weather-acquisitions.json", report(args.cache,args.export_weather_csv))
