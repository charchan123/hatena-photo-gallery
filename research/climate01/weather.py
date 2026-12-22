"""Small, fixed catalogue of JMA reference stations. No user position input."""
from pathlib import Path
import os, datetime as dt, json, time, subprocess, hashlib
import pandas as pd
R=Path(os.environ.get("RAW","cache"))
R.mkdir(exist_ok=True)
# name, JMA block, latitude, longitude, height (rounded), area code
sites=[
('浜松','47654',34.7533,137.7117,46,'22130'),('掛川','0989',34.7683,137.995,26,'22213'),
('河口湖','47640',35.5,138.76,860,'fuji_yamanashi'),('静岡','47656',34.975,138.4033,14,'22100'),
('大泉','1023',35.8617,138.3867,866,'19209'),('勝沼','0433',35.6633,138.725,393,'19211'),
('三島','47657',35.1133,138.925,21,'22206'),('磐田','1244',34.6917,137.88,2,'22211'),
('御殿場','0441',35.305,138.9267,471,'fuji_shizuoka'),('山中','0438',35.4367,138.8367,993,'19425')]
def fetch(url,file,delay=3):
    file=R/file
    if not file.exists():
        time.sleep(delay)
        tmp=file.with_suffix(file.suffix+'.part')
        subprocess.run(['curl','-fsSL','--max-time','100',url,'-o',str(tmp)],check=True)
        tmp.replace(file)
    return file.read_bytes()
V={'temperature_2m_mean':'t','temperature_2m_max':'tx','temperature_2m_min':'tn','precipitation_sum':'p','relative_humidity_2m_mean':'rh','wind_speed_10m_mean':'wind','sunshine_duration':'sun','et0_fao_evapotranspiration':'et0','snowfall_sum':'snowfall','soil_moisture_0_to_7cm_mean':'soil'}
def get_era():
    for name,b,x,y,h,a in sites[:3]:
        for model in ['era5','era5_land']:
            names=','.join(list(V)[:-1]) if model=='era5' else 'soil_moisture_0_to_7cm_mean'
            url=f'https://archive-api.open-meteo.com/v1/archive?latitude={x}&longitude={y}&start_date=2014-01-01&end_date=2026-11-30&daily={names}&models={model}&timezone=Asia%2FTokyo&wind_speed_unit=ms&elevation=nan'
            try:
                r=json.loads(fetch(url,b+model+'.json'))
                print(name,model,len(r['daily']['time']),[v.count(None) for v in r['daily'].values()],flush=True)
            except Exception as e:print(e,flush=True);return
if __name__=='__main__':get_era()
