"""Run with OLD pointing at the verified 1.3 ZIP extraction."""
exec((__import__('pathlib').Path(__file__).with_name('test_vault.py')).read_text().split('with tempfile.TemporaryDirectory() as temp')[0])
import hashlib
with tempfile.TemporaryDirectory() as temp,sync_playwright() as w:
 tmp=Path(temp);c=context(tmp/'a');old=Path(os.environ['OLD']);p=setup(c,r=old);login(p,pw,True)
 p.evaluate("""()=>{const x=Private.data,o=x.originals=Fixture.init(),k=[...Fixture.groups(o).keys()][0];o.places[0].fav=true;o.moves[k]=o.corrected[k]='2022-02-02';o.obs=[{id:1,ids:[k],name:'ベニタケ',note:'synthetic-memo',species:null,count:null}];o.counter=1;x.shared=[k];edit().links[k]='syn-photo-0';edit().locations['syn-photo-0']={place:2,basis:'時間帯'};edit().groups=[{id:'syn-group-1',ids:['syn-photo-0','syn-photo-1'],name:'ベニタケ',count:null}];edit().counter=1;saveSynth()}""")
 saved(p);source=p.evaluate('Private.data');before=p.evaluate('Vault.read()')
 v(p,'manage')
 with p.expect_download() as d:v(p,'download')
 f=tmp/'old.kinoko';d.value.save_as(f);content=f.read_bytes();p.close()
 p=setup(c);login(p,new,True);v(p,'manage');head=p.evaluate('Vault.read()');restore(p,f,wrong,True);assert head==p.evaluate('Vault.read()')
 restore(p,f,pw);x=p.evaluate('Private.data')
 assert x.pop('geo')['places']==[] and x.pop('format')=='kinoko-private-demo-14';source.pop('format');assert x==source
 assert content==f.read_bytes();ok('actual v1.3 backup: original edits, favorites, date correction, memo, location, link and photo group preserved + wrong password rollback')
 p.close();p=setup(c,r=old);login(p,pw);assert p.evaluate('Vault.read()')==before and p.evaluate('Private.data.format')=='kinoko-private-demo-13';ok('v1.3 encrypted DB unchanged after v1.4 writes in same browser profile')
 assert not errors and not requests;c.close()
