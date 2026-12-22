"""Reference windows only, never open field coordinates. GDAL CLI required."""
from weather import *
from PIL import Image
import numpy as np
def window(name,b,x,y,*a):
    os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",GDAL_HTTP_TIMEOUT="60")
    if os.environ.get('SSL_CERT_FILE'):os.environ['GDAL_CURL_CA_BUNDLE']=os.environ['SSL_CERT_FILE']
    url='https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N33E%d_Map.tif'%(int(y//3)*3)
    target=R/(b+'cover.tif')
    if not target.exists():
        tmp=R/(b+'tmp.tif')
        subprocess.run(['gdal_translate','-q','-projwin',*[f'{n:.4f}' for n in [y-.01,x+.01,y+.01,x-.01]],'/vsicurl/'+url,str(tmp)],check=True)
        tmp.replace(target)
    u='https://maps.isric.org/mapserv?map=/map/phh2o.map&SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCoverage&COVERAGEID=phh2o_0-5cm_mean&FORMAT=image/tiff&SUBSETTINGCRS=http://www.opengis.net/def/crs/EPSG/0/4326&SUBSET=Y(%.4f,%.4f)&SUBSET=X(%.4f,%.4f)&OUTPUTCRS=http://www.opengis.net/def/crs/EPSG/0/4326'%(x-.01,x+.01,y-.01,y+.01)
    fetch(u,b+'soil.tif')
    print(b,url,u,flush=True)
    for t in ('cover','soil'):print(np.unique(np.asarray(Image.open(R/(b+t+'.tif'))),return_counts=True),flush=True)
if __name__=='__main__':
    for row in sites[:3]:
        try:window(*row)
        except Exception as e:print(e,flush=True)

def complete_edge():
    # Kakegawa sample straddles E138. Read east strip from adjacent COG.
    os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",GDAL_HTTP_TIMEOUT="60")
    if os.environ.get('SSL_CERT_FILE'):os.environ['GDAL_CURL_CA_BUNDLE']=os.environ['SSL_CERT_FILE']
    target=R/'east.tif'
    if not target.exists():
        subprocess.run(['gdal_translate','-q','-projwin','138','34.7783','138.005','34.7583','/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N33E138_Map.tif',str(target)],check=True)
    left=np.asarray(Image.open(R/'0989cover.tif'))
    right=np.asarray(Image.open(target))
    assert not left[:,180:].any() and right.shape==(240,60)
    return np.column_stack((left[:,:180],right))
if __name__=='__main__':complete_edge()
