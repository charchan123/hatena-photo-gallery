"""Fetch public weather only, with an explicit local cache outside the repository."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

JST = timezone(timedelta(hours=9), "JST")
POINTS = {
    "hamamatsu": (34.71, 137.73),
    "kakegawa": (34.77, 138.01),
    "shizuoka": (34.98, 138.38),
    "kofu": (35.66, 138.57),
}
FIELDS = ("temperature_2m_mean", "temperature_2m_max", "temperature_2m_min", "precipitation_sum")
CODES = {"shizuoka": "220000", "yamanashi": "190000"}
ROOT = Path(__file__).resolve().parents[2]


def outside_repo(value):
    path = Path(value).expanduser().resolve()
    if path.is_relative_to(ROOT):
        raise argparse.ArgumentTypeError("Use a private cache outside the repository")
    return path


def stamp():
    return datetime.now(JST).isoformat(timespec="seconds")


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def checked_daily(document, keys=FIELDS):
    if document.get("utc_offset_seconds") != 32400:
        raise ValueError("Weather must use JST civil dates")
    daily = document["daily"]
    days = [date.fromisoformat(day) for day in daily["time"]]
    if not days or any((b - a).days != 1 for a, b in zip(days, days[1:])):
        raise ValueError("Gap or duplicate in daily time axis")
    units = document["daily_units"]
    expected = {key: "mm" if key == "precipitation_sum" else "°C" for key in keys}
    if any(len(daily[key]) != len(days) or units[key] != unit for key, unit in expected.items()):
        raise ValueError("Unexpected units or daily axis")
    if any(value is not None and (type(value) not in (float,int) or not math.isfinite(value))
           for key in keys for value in daily[key]):
        raise ValueError("Invalid daily meteorological value")
    if "precipitation_sum" in keys and any(v is not None and v < 0 for v in daily["precipitation_sum"]):
        raise ValueError("Negative daily precipitation")
    return dict(zip(days, zip(*(daily[key] for key in keys))))


def record(cache, name, url, refresh=False):
    payload = cache / (name + ".raw")
    manifest = cache / (name + ".json")
    if not refresh and manifest.is_file() and payload.is_file():
        meta = load_json(manifest)
        if meta["url"] == url and meta["sha256"] == sha256(payload.read_bytes()).hexdigest():
            return meta
    request = Request(url, headers={"User-Agent": "kinoko-field-weather-research/1.0"})
    with urlopen(request, timeout=55) as remote:
        raw = remote.read(8 * 1024 * 1024 + 1)
        if len(raw) > 8 * 1024 * 1024:
            raise ValueError("Unexpected response size")
        meta = {"name": name, "url": url, "retrieved_at": stamp(), "http_date": remote.headers.get("Date"),
                "last_modified": remote.headers.get("Last-Modified"), "sha256": sha256(raw).hexdigest()}
    temp = payload.with_suffix(".part")
    temp.write_bytes(raw)
    temp.replace(payload)
    write_json(manifest, meta)
    return meta


def query(base, **params):
    return base + "?" + urlencode(params)


def open_request(mode, place, start, end):
    latitude, longitude = POINTS[place]
    shared = dict(latitude=latitude, longitude=longitude, timezone="Asia/Tokyo", elevation="nan",
                  daily=",".join(FIELDS))
    if mode == "archive":
        return query("https://archive-api.open-meteo.com/v1/archive", **shared, models="era5",
                     start_date=start, end_date=end)
    return query("https://api.open-meteo.com/v1/forecast", **shared, models="gfs_seamless", forecast_days=14)


def jobs(mode, start, end, label):
    if mode in {"archive", "forecast"}:
        return [(mode + "_" + key + ("_" + label if mode == "forecast" else ""),
                 open_request(mode, key, start, end)) for key in POINTS]
    if mode == "jma":
        return [("jma_week_" + key + "_" + label,
                 f"https://www.jma.go.jp/bosai/forecast/data/forecast/{code}.json") for key, code in CODES.items()]
    if mode == "references":
        prefix = "https://www.data.jma.go.jp/stats/etrn/view/"
        return [(f"jma_{kind}_{key}", query(prefix + page, prec_no=pref, block_no=station,
                                          year=year, month=9, day="", view=""))
                for key, pref, station in (("hamamatsu",50,47654),("shizuoka",50,47656),("kofu",49,47638))
                for kind, page, year in (("daily","daily_s1.php",2025),("normal","nml_sfc_d.php",""))]
    base = {"historical": "https://historical-forecast-api.open-meteo.com/v1/forecast",
            "previous": "https://previous-runs-api.open-meteo.com/v1/forecast",
            "single": "https://single-runs-api.open-meteo.com/v1/forecast"}
    shared = dict(latitude=POINTS["hamamatsu"][0], longitude=POINTS["hamamatsu"][1], timezone="Asia/Tokyo")
    if mode == "single":
        shared.update(models="ecmwf_ifs", run="2025-09-01T00:00", hourly="temperature_2m,precipitation")
    else:
        shared.update(start_date="2025-09-01", end_date="2025-09-03", models="gfs_seamless",
                      hourly=("temperature_2m_previous_day1,precipitation_previous_day1" if mode == "previous"
                              else "temperature_2m,precipitation"))
    return [(mode + "_trial", query(base[mode], **shared))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["archive", "forecast", "jma", "references", "historical", "previous", "single"])
    parser.add_argument("cache", type=outside_repo)
    parser.add_argument("--start", type=date.fromisoformat, default=date(2024,9,1))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2026,11,30))
    parser.add_argument("--label", default="first", choices=["first","second"])
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    args.cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as workers:
        pending = [(name,workers.submit(record,args.cache,name,url,args.refresh))
                   for name,url in jobs(args.mode,args.start,args.end,args.label)]
        errors = False
        for name,task in pending:
            try:
                meta = task.result()
                print(name, meta["retrieved_at"], meta["sha256"])
            except (OSError, ValueError) as err:
                errors = True
                print(name, type(err).__name__, err)
    return int(errors)


if __name__ == "__main__":
    raise SystemExit(main())
