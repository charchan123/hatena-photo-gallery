"""Offline rerun from the distribution. Generate new outputs only inside a temporary directory."""
import tempfile,shutil,os,subprocess,sys,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
bundle=here.parent
with tempfile.TemporaryDirectory() as tmp:
    dest=Path(tmp)
    dat=dest/'data'
    shutil.copytree(bundle/'data',dat)
    shutil.copytree(here,dest/'code')
    for f in ('public.sql','device.sql','environment.csv','vouchers-guide.json','vouchers-extra.json'):
        shutil.copy2(bundle/f,dest/'code'/f)
    for f in ('features','stats','sensitivity','models','verify','preview'):
        subprocess.run([sys.executable,f+'.py'],cwd=dest/'code',env={**os.environ,'RAW':str(dat),'PYTHONDONTWRITEBYTECODE':'1'},check=True)
    for f in ('daily.csv','features.csv','statistics.csv','episodes.csv','prior_years.csv','ranks.csv','index.html'):
        src=(bundle if f.endswith('html') else bundle/'data')/f
        assert src.read_bytes()==(dat/f).read_bytes(),f
    for f in ('models.csv','uncertainty.csv','coverage.csv','quality.csv','differences.csv','summary.csv'):
        assert (bundle/f).read_bytes()==(dest/'code'/f).read_bytes(),f
    print('13 regenerated outputs identical to the distributed snapshot')
