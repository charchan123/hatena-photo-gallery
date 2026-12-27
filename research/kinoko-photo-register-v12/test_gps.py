from gps_match import *
import copy,json
def ts(s):return f'2030-01-01T00:00:{s:02d}Z'
def pt(s,n,**kw):return dict(synthetic=True,id='point-'+str(s),time=ts(s),lat=0.001,lon=0.001+n/111195,accuracy=4,altitude=20.,segment='s1',paused=False,**kw)
def track(points=None,id='r1'):return dict(synthetic=True,id=id,sessionId='session-'+id,device='synthetic-phone',points=points or [pt(0,0),pt(5,5),pt(10,10),pt(15,15)])
def photo(time=ts(5),**kw):return dict(synthetic=True,originalTime=time,timeErrorS=0,**kw)
def eq(name,result,decision,reason=None):
 assert result['decision']==decision,(name,result)
 if reason:assert result['reason']==reason,(name,result)
 print('PASS',name,result['reason'])
 return result
r=track()
eq('exact',assess(photo(),[r]),'eligible_synthetic_only')
p=photo(ts(7));v=eq('interpolation',assess(p,[r]),'eligible_synthetic_only');assert v['candidate']['interpolated'] and v['candidate']['pointIds']==['point-5','point-10']
eq('known clock offset',assess(photo(ts(3),clockCorrection={'confirmed':True,'basis':'manual','offsetS':2,'errorS':0}),[r]),'eligible_synthetic_only')
eq('explicit timezone',assess(photo('2030-01-01T09:00:05+09:00'),[r]),'eligible_synthetic_only')
eq('missing timezone',assess(photo('2030-01-01T00:00:05'),[r]),'review','time_or_timezone_unknown')
eq('clock unconfirmed',assess(photo(clockCorrection={'confirmed':False,'offsetS':2,'errorS':0}),[r]),'review','unconfirmed_clock')
eq('drift only with two anchors',assess(photo(clockCorrection={'confirmed':True,'basis':'two_anchors','offsetS':0,'errorS':0,'driftPpm':10,'anchorTime':ts(0),'untilTime':ts(15)}),[r]),'eligible_synthetic_only')
eq('drift unknown baseline',assess(photo(clockCorrection={'confirmed':True,'basis':'manual','offsetS':0,'errorS':0,'driftPpm':10}),[r]),'review','unconfirmed_drift')
eq('gap',assess(photo(ts(10)),[track([pt(0,0),pt(25,25)])]),'review','gap')
poor=pt(5,5);poor['accuracy']=80
eq('poor accuracy',assess(photo(ts(3)),[track([pt(0,0),poor])]),'review','accuracy_or_invalid_point')
jump=pt(5,500)
eq('jump',assess(photo(ts(3)),[track([pt(0,0),jump])]),'review','jump_or_speed')
pause=pt(5,5);pause['paused']=True
eq('pause',assess(photo(ts(3)),[track([pt(0,0),pause])]),'review','paused_or_segment_boundary')
seg=pt(5,5);seg['segment']='s2'
eq('segment boundary',assess(photo(ts(3)),[track([pt(0,0),seg])]),'review','paused_or_segment_boundary')
eq('overlapping sessions',assess(photo(),[r,track(id='r2')]),'review','multiple_sessions')
late=track([pt(25,0),pt(30,5)],id='r3')
eq('different nonoverlap session',assess(photo(),[late,r]),'eligible_synthetic_only')
eq('outside',assess(photo(ts(20)),[r]),'review','outside_exploration')
a=pt(5,500);a['device']='synthetic-phone'
eq('A/B conflict',assess(photo(photoGPS=a),[r]),'review','photo_route_conflict')
a=pt(5,5);a['device']='synthetic-phone';v=eq('A/B consistent correlation',assess(photo(photoGPS=a),[r]),'eligible_synthetic_only');assert v['correlation']=='shared_or_unknown'
a['time']=ts(15);eq('stale camera GPS',assess(photo(photoGPS=a),[r]),'review','photo_gps_freshness_unknown_or_stale')
eq('unknown time',assess(photo(None),[r]),'review','time_or_timezone_unknown')
p=photo();p['timeErrorS']=8;eq('imprecise time',assess(p,[r]),'review','time_precision')
eq('manual protection',assess(photo(manualConfirmed={'method':'manual-range','id':'synthetic-range'}),[r]),'protected','manual_confirmed_preserved')
assert pair_identity({'synthetic':True,'pairVerified':True,'pairId':'one','kind':'RAW'})==pair_identity({'synthetic':True,'pairVerified':True,'pairId':'one','kind':'JPEG'})
print('PASS RAW/JPEG proven pair deduplicated')
assert photo_link({'synthetic':True,'exactDigest':'demo'},{'synthetic':True,'exactDigest':'demo'})=='linked_exact'
assert photo_link({'synthetic':True,'date':'2030-01-01'},{'synthetic':True,'date':'2030-01-01'})=='unlinked'
assert photo_link({'synthetic':True,'imageCandidate':True},{'synthetic':True})=='manual_image_review'
print('PASS blog association exact / date-only reject / transformed candidate')
try:assess({'synthetic':False},[r]);raise AssertionError
except ValueError:print('PASS real-data processing rejected')
