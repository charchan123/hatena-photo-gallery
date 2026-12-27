"""Versioned proof-of-concept only: accepts *synthetic fixtures* in memory.
No real photo/track ingestion, filesystem output or Android integration."""
from datetime import datetime
from math import sin,cos,asin,sqrt,radians,isfinite
import re
RULES={'max_gap_s':15,'max_accuracy_m':20,'max_speed_mps':5,'max_time_error_s':2,'max_bound_m':30,'max_photo_age_s':5}
def num(x):return type(x) in (int,float) and isfinite(x)
def instant(s):
 if not isinstance(s,str) or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)',s):return None
 try:return datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
 except ValueError:return None
def point(p):
 return isinstance(p,dict) and p.get('synthetic') is True and num(p.get('lat')) and num(p.get('lon')) and abs(p['lat'])<=90 and abs(p['lon'])<=180 and num(p.get('accuracy')) and 0<p['accuracy']<=RULES['max_accuracy_m']
def distance(a,b):
 x=radians(b['lat']-a['lat']);y=radians((b['lon']-a['lon']+180)%360-180)
 q=sin(x/2)**2+cos(radians(a['lat']))*cos(radians(b['lat']))*sin(y/2)**2
 return 12742000*asin(sqrt(min(1,max(0,q))))
def review(reason,**kw):return {'decision':'review','reason':reason,**kw}
def eligible(reason,**kw):return {'decision':'eligible_synthetic_only','reason':reason,**kw}
def corrected(p):
 t=instant(p.get('originalTime'))
 if t is None:return None,None,'time_or_timezone_unknown'
 er=p.get('timeErrorS')
 if not num(er) or er<0:return None,None,'time_precision_unknown'
 c=p.get('clockCorrection')
 if c is not None:
  if not isinstance(c,dict) or c.get('confirmed') is not True or c.get('basis') not in ('manual','known_anchor','two_anchors') or not num(c.get('offsetS')) or not num(c.get('errorS')) or c['errorS']<0:return None,None,'unconfirmed_clock'
  drift=c.get('driftPpm',0)
  if not num(drift) or abs(drift)>1000:return None,None,'invalid_drift'
  if drift:
   anchor=instant(c.get('anchorTime'));until=instant(c.get('untilTime'))
   if c['basis']!='two_anchors' or anchor is None or until is None or not anchor<=t<=until:return None,None,'unconfirmed_drift'
   t+=(t-anchor)*drift/1e6
  t+=c['offsetS'];er+=c['errorS']
 return t,er,None
def route_for(t,er,tracks):
 # Match a unique session/active segment, never extrapolate or bridge pauses.
 results=[];reasons=[]
 for route in tracks:
  if route.get('synthetic') is not True:raise ValueError('synthetic only')
  pts=route.get('points',[]);ts=[instant(q.get('time')) for q in pts]
  if any(k is None for k in ts) or any(b<=a for a,b in zip(ts,ts[1:])):
   return review('invalid_track_order')
  if not ts or t<ts[0] or t>ts[-1]:continue
  # At an exact point, adjacent active/time-valid interval is still necessary for
  # uncertainty and jump check. At segment boundary only one side is admissible.
  pairs=[i for i in range(len(ts)-1) if ts[i]<=t<=ts[i+1]]
  eligible_pairs=[]
  for i in pairs:
   a,b=pts[i:i+2];x,y=ts[i:i+2];span=y-x
   if a.get('paused') or b.get('paused') or not a.get('segment') or a.get('segment')!=b.get('segment'):
    reasons.append('paused_or_segment_boundary');continue
   if span>RULES['max_gap_s']:reasons.append('gap');continue
   if not point(a) or not point(b):reasons.append('accuracy_or_invalid_point');continue
   v=distance(a,b)/span
   if v>RULES['max_speed_mps']:reasons.append('jump_or_speed');continue
   if er>RULES['max_time_error_s']:reasons.append('time_precision');continue
   # Use endpoints in same continuous segment to bracket uncertainty.
   if t-er<x-1e-6 or t+er>y+1e-6:
    if t==x and i>0:
     prev=pts[i-1];gap=x-ts[i-1]
     if not(point(prev) and prev.get('segment')==a.get('segment') and not prev.get('paused') and gap<=RULES['max_gap_s'] and distance(prev,a)/gap<=RULES['max_speed_mps'] and t-er>=ts[i-1]):reasons.append('uncertainty_boundary');continue
    elif t==y and i+2<len(pts):
     nxt=pts[i+2];gap=ts[i+2]-y
     if not(point(nxt) and nxt.get('segment')==b.get('segment') and not nxt.get('paused') and gap<=RULES['max_gap_s'] and distance(b,nxt)/gap<=RULES['max_speed_mps'] and t+er<=ts[i+2]):reasons.append('uncertainty_boundary');continue
    else:reasons.append('uncertainty_boundary');continue
   f=(t-x)/span
   if abs(b['lon']-a['lon'])>180:reasons.append('antimeridian');continue
   bound=max(a['accuracy'],b['accuracy'])+v*er+distance(a,b)/2
   if bound>RULES['max_bound_m']:reasons.append('uncertainty_bound');continue
   eligible_pairs.append({'routeId':route['id'],'sessionId':route['sessionId'],'segmentId':a['segment'],'pointIds':[a['id'],b['id']],'lat':a['lat']+(b['lat']-a['lat'])*f,'lon':a['lon']+(b['lon']-a['lon'])*f,'altitude':a['altitude']+(b['altitude']-a['altitude'])*f if num(a.get('altitude')) and num(b.get('altitude')) else None,'horizontalBoundM':bound,'timeDifferenceS':min(t-x,y-t),'interpolated':0<f<1,'device':route.get('device'),'source':'route_time'})
  if eligible_pairs:results.append(min(eligible_pairs,key=lambda x:x['horizontalBoundM']))
  else:reasons.append('inside_session_without_reliable_pair')
 if len(results)>1:return review('multiple_sessions')
 if len(results)==1 and len([r for r in tracks if r['points'] and instant(r['points'][0]['time'])<=t<=instant(r['points'][-1]['time'])])>1:return review('overlapping_sessions')
 return eligible('route_candidate',candidate=results[0]) if results else review(reasons[0] if reasons else 'outside_exploration')
def assess(photo,tracks):
 if photo.get('synthetic') is not True:raise ValueError('synthetic only')
 if photo.get('manualConfirmed') is not None:return {'decision':'protected','reason':'manual_confirmed_preserved','manual':photo['manualConfirmed']}
 t,er,why=corrected(photo)
 if why:return review(why)
 b=route_for(t,er,tracks)
 a=photo.get('photoGPS')
 if a is None:return b
 if not point(a):return review('photo_gps_accuracy_unknown_or_poor',route=b)
 at=instant(a.get('time'))
 if at is None or abs(t-at)>RULES['max_photo_age_s'] or er>RULES['max_time_error_s']:return review('photo_gps_freshness_unknown_or_stale',route=b)
 if b['decision']!='eligible_synthetic_only':return review('photo_only_requires_confirmation',photoGPS=a,route=b)
 c=b['candidate'];gap=distance(a,c);corr='shared_or_unknown' if not a.get('device') or not c.get('device') or a['device']==c['device'] else 'different_devices_not_proof_of_independence'
 if gap>max(15,a['accuracy']+c['horizontalBoundM']):return review('photo_route_conflict',differenceM=gap,correlation=corr)
 return eligible('consistent_sources_not_independent',candidate=c,differenceM=gap,correlation=corr)
def pair_identity(p):
 # Exact proven group ID from RAW/JPEG association; never use date/name alone.
 if not p.get('synthetic') or not p.get('pairVerified') or not p.get('pairId'):raise ValueError('unverified pair')
 return p['pairId']
def photo_link(raw,public):
 # Results derive from the existing visual/exact match subsystem. No date-only link.
 if not raw.get('synthetic') or not public.get('synthetic'):raise ValueError('synthetic only')
 if raw.get('exactDigest') and raw['exactDigest']==public.get('exactDigest'):return 'linked_exact'
 if raw.get('imageCandidate') is True:return 'manual_image_review'
 return 'unlinked'
