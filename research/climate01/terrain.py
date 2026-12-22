from weather import *
import math, numpy as np,io
def get(name,b,lat,lon,*unused):
    n=2**14
    x,y=int((lon+180)/360*n),int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n)
    u=f'https://cyberjapandata.gsi.go.jp/xyz/dem/14/{x}/{y}.txt'
    v=f'https://gbank.gsj.jp/seamless/v2/api/1.3/legend.json?point={lat},{lon}'
    for url,f in [(u,b+'.dem'),(v,b+'.gsj')]:
        try:print(f,url,len(fetch(url,f)),flush=True)
        except Exception as e:print(str(e),flush=True)
if __name__=='__main__':
    for row in sites[:3]:get(*row)

def analyse():
    from scipy.ndimage import uniform_filter
    from rasters import complete_edge,Image
    summary=[]; layers={}
    for name,b,lat,lon,h,a in sites[:3]:
        z=np.genfromtxt(R/(b+'.dem'),delimiter=',',missing_values='e',filling_values=np.nan)
        assert z.shape==(256,256) and np.isfinite(z).all()
        step=40075016.686*math.cos(math.radians(lat))/(2**14*256)
        dy,dx=np.gradient(z,step)
        slope=np.degrees(np.arctan(np.hypot(dx,dy)))
        aspect=(np.degrees(np.arctan2(-dx,dy))+360)%360
        tpi=z-uniform_filter(z,21)
        core=np.s_[10:-10,10:-10]
        valley=(tpi[core]<-2)
        ridge=(tpi[core]>2)
        # Local concavity & gentle gradient proxy. Not TWI or moisture.
        wet=valley & (slope[core]<10)
        cov=complete_edge() if b=='0989' else np.asarray(Image.open(R/(b+'cover.tif')))
        assert cov.shape==(240,240) and cov.min()>0
        soil=np.asarray(Image.open(R/(b+'soil.tif')))
        ph=soil[(soil>0)&(soil<=140)]/10
        rock=json.loads((R/(b+'.gsj')).read_bytes())
        assert rock['symbol']
        grids=[json.loads((R/(b+model+'.json')).read_bytes()) for model in ('era5','era5_land')]
        def dist(o):
            return math.hypot((o['longitude']-lon)*math.cos(math.radians(lat)),o['latitude']-lat)*111.2
        summary.append(dict(station=name,station_m=h,cell_m=step,min_m=z.min(),max_m=z.max(),median_m=np.median(z),slope_deg=np.median(slope[core]),north_share=((np.abs((aspect[core]+180)%360-180)<=45)&(slope[core]>=2)).mean(),valley_share=valley.mean(),ridge_share=ridge.mean(),gentle_low_share=wet.mean(),tree_pixels=int((cov==10).sum()),tree_share=(cov==10).mean(),soil_pixels=soil.size,ph_valid=len(ph),ph_min=ph.min(),ph_max=ph.max(),symbol=rock['symbol'],rock=rock['lithology_ja'],era_km=dist(grids[0]),era_dz=grids[0]['elevation']-h,land_km=dist(grids[1]),land_dz=grids[1]['elevation']-h))
        layers[name]=dict(height=z.reshape(16,16,16,16).mean((1,3)).round(0).astype(int).tolist(),trees=((cov==10).reshape(16,15,16,15).mean((1,3))*100).round().astype(int).tolist(),soil=soil.tolist())
    pd.DataFrame(summary).round(4).to_csv('environment.csv',index=False)
    (R/'layers.json').write_text(json.dumps(layers,ensure_ascii=False))
if __name__=='__main__':analyse()
