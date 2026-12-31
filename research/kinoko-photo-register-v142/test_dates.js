const {day,stamp}=require('./model'),assert=require('node:assert/strict');
for(const d of ['2030-02-31','2030-02-29','1900-02-29','2030-04-31','2030-00-01','2030-13-10','2030-01-00','2030-01-32','0000-01-01']){
 assert(!day(d));assert(!stamp(d+'T00:00:00Z'))
}
for(const d of ['2028-02-29','2000-02-29','1999-12-31']){assert(day(d));assert(stamp(d+'T23:59:59.001+09:00'));assert(!stamp(d))}
for(const t of ['24:00:00Z','02:60:00Z','23:59:60Z','10:00:00+14:01','10:00:00+09:60','10:00:00+33:33','10:00:00'])assert(!stamp('2000-02-29T'+t));
assert(stamp(null)&&day(null)); console.log('calendar OK')
