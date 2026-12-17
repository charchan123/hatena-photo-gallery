"""Read-only local photo inventory. Python 3.10+ / ExifTool. No networking."""
import argparse, html, datetime as dt, hashlib, json, math, os, pathlib, re, shutil, sqlite3, stat, subprocess, sys, tempfile, threading, time
P=pathlib.Path
JPEG={'.jpg','.jpeg','.jpe'}
RAW={'.arw','.cr2','.cr3','.nef','.nrw','.raf','.rw2','.orf','.dng','.pef','.srw','.raw','.rwl','.3fr','.iiq','.mrw','.sr2','.x3f'}
SCHEMA=1
class Cancelled(Exception): pass
class SafeError(Exception): pass
def linked(p):
    try:
        s=p.lstat();return p.is_symlink() or bool(getattr(s,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024))
    except OSError:return True
def category(p):return 'JPEG' if p.suffix.lower() in JPEG else 'RAW'
def hash_file(p,stop):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while True:
            if stop.is_set():raise Cancelled()
            b=f.read(1024*1024)
            if not b:break
            h.update(b)
    return h.hexdigest()
def tag(m,name,groups=None):
    for k,v in m.items():
        if k.split(':')[-1]==name and (groups is None or k.split(':')[0] in groups):return v
def number(v):
    try:
        v=float(v);return v if math.isfinite(v) else None
    except (TypeError,ValueError):return None
def coord(m,a,limit,refs):
    n=number(tag(m,'GPS'+a,{'GPS'}));r=tag(m,'GPS'+a+'Ref',{'GPS'})
    if n is None or abs(n)>limit or r not in refs:return None
    return abs(n)*(-1 if r==refs[1] else 1)
def clean_model(v):
    s=str(v or '').strip()
    # Only ordinary camera model labels, no two-number coordinates, URLs, newline or arbitrary long strings.
    if len(s)>60 or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 _+().-]*',s) or re.search(r'[-+]?\d{1,3}\.\d{3,}',s):return '不明・要確認'
    return s
def parse_meta(m):
    lat=coord(m,'Latitude',90,['N','S']);lon=coord(m,'Longitude',180,['E','W'])
    if lat is None or lon is None:lat=lon=None
    alt=number(tag(m,'GPSAltitude',{'GPS'}));ref=tag(m,'GPSAltitudeRef',{'GPS'})
    if alt is not None:
        if str(ref)=='1':alt=-abs(alt)
        elif str(ref)=='0':alt=abs(alt)
        else:alt=None
        if alt is not None and abs(alt)>20000:alt=None
    raw=tag(m,'DateTimeOriginal',{'ExifIFD','IFD0'});date=None
    try:date=dt.datetime.strptime(str(raw)[:19],'%Y:%m:%d %H:%M:%S').isoformat()
    except (TypeError,ValueError):pass
    offset=tag(m,'OffsetTimeOriginal',{'ExifIFD','IFD0'})
    if not isinstance(offset,str) or not re.fullmatch(r'[+-](?:0\d|1[0-4]):[0-5]\d',offset) or (offset[1:3]=='14' and offset[4:]!='00'):offset=None
    subsec=tag(m,'SubSecTimeOriginal',{'ExifIFD','IFD0'})
    subsec=str(subsec) if subsec is not None and re.fullmatch(r'\d{1,9}',str(subsec)) else None
    # MakerNote flags are hints only; numerical values vary by camera, never infer focus automatically.
    hints={k.split(':')[-1]:str(v)[:30] for k,v in m.items() if k.split(':')[-1] in ('DriveMode','BurstMode','SequenceNumber','FocusBracket','FocusBracketing','FocusBracketStep','FocusBracketCount') and isinstance(v,(int,float,str))}
    return dict(lat=lat,lon=lon,alt=alt,date=date,offset=offset,subsec=subsec,hints=json.dumps(hints,ensure_ascii=False),model=clean_model(tag(m,'Model',{'IFD0','ExifIFD'})),format=str(tag(m,'FileType',{'File'}) or '')[:20],
                exif=any(k.split(':')[0] in ('GPS','ExifIFD','IFD0') for k in m),
                warning=bool(tag(m,'Warning')),error=bool(tag(m,'Error')) or not bool(tag(m,'FileType',{'File'})))
def exif_batch(exe,paths,stop):
    # ExifTool read-only arguments, no shell, no assignment/write tags, no network.
    args=['-j','-n','-G1','-charset','filename=UTF8','-FileType','-Error','-Warning','-EXIF:Model','-EXIF:DateTimeOriginal','-EXIF:OffsetTimeOriginal','-EXIF:SubSecTimeOriginal','-DriveMode','-BurstMode','-SequenceNumber','-FocusBracket','-FocusBracketing','-FocusBracketStep','-FocusBracketCount','-EXIF:GPSLatitude','-EXIF:GPSLatitudeRef','-EXIF:GPSLongitude','-EXIF:GPSLongitudeRef','-EXIF:GPSAltitude','-EXIF:GPSAltitudeRef','-@','-']
    # ExifTool argfile input, each absolute name a separate line. Newlines refused at inventory.
    data=('\n'.join(str(p).replace('\\','/') for p in paths)+'\n').encode('utf-8')
    proc=subprocess.Popen([str(exe),*args],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    deadline=time.monotonic()+180
    try:
        while True:
            if stop.is_set():raise Cancelled()
            if time.monotonic()>deadline:raise SafeError('ExifTool応答なし。再開してください。')
            try:
                out,_=proc.communicate(data,timeout=.25);break
            except subprocess.TimeoutExpired:data=None
        try:items=json.loads(out)
        except (ValueError,UnicodeError):raise SafeError('ExifTool出力を解析できません。実行ファイルを確認してください。')
        if not isinstance(items,list):raise SafeError('ExifTool応答形式が不正です。')
        def norm(s):return os.path.normcase(os.path.abspath(s))
        index={norm(m['SourceFile']):m for m in items if isinstance(m,dict) and isinstance(m.get('SourceFile'),str)}
        return [parse_meta(index.get(norm(str(p)),{})) for p in paths]
    finally:
        if proc.poll() is None:proc.kill();proc.communicate()
def valid_paths(root,out):
    if not root.is_dir() or linked(root):raise SafeError('写真フォルダを確認してください。')
    root=root.resolve();out=out.resolve()
    if root==out or root in out.parents or out in root.parents:raise SafeError('保存先は元写真と完全に別のフォルダにしてください。')
    return root,out
def open_db(root,out):
    out.mkdir(parents=True,exist_ok=True)
    dbfile=out/'private.sqlite3'
    if dbfile.is_symlink() or (dbfile.exists() and linked(dbfile)):raise SafeError('保存先のリンクは利用できません。')
    if not dbfile.exists() and any(p.name!='.scan.lock' for p in out.iterdir()):raise SafeError('新しい空の保存フォルダを選択してください。')
    db=sqlite3.connect(dbfile)
    db.execute('PRAGMA journal_mode=DELETE')
    db.execute('CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT)')
    db.execute('CREATE TABLE IF NOT EXISTS photos(path TEXT PRIMARY KEY, stem TEXT NOT NULL,kind TEXT NOT NULL,size INTEGER,mtime INTEGER,seen INTEGER,status TEXT,sha TEXT,lat REAL,lon REAL,alt REAL,date TEXT,offset TEXT,model TEXT,format TEXT,exif INTEGER,warning INTEGER)')
    cols={r[1] for r in db.execute('PRAGMA table_info(photos)')}
    for col in ('subsec','hints'):
        if col not in cols:
            db.execute('ALTER TABLE photos ADD COLUMN '+col+' TEXT');db.execute("UPDATE photos SET status='pending'")
    db.execute('CREATE INDEX IF NOT EXISTS photo_sha ON photos(sha)')
    db.execute('CREATE INDEX IF NOT EXISTS photo_stem ON photos(stem,kind)')
    row=db.execute("SELECT v FROM settings WHERE k='root'").fetchone()
    if row and row[0]!=str(root):db.close();raise SafeError('別の写真フォルダの解析結果です。別の保存フォルダを選択してください。')
    db.execute("INSERT OR IGNORE INTO settings VALUES ('root',?)",(str(root),));db.commit();return db
def atomic_json(path,data):
    # Files in the selected, local output directory only; replace after successful write.
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.scan-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def inventory(db,root,stop,progress):
    generation=time.time_ns();count=0;skipped=0;scan_errors=0
    def fail(_):
        nonlocal scan_errors
        scan_errors+=1
    for cur,dirs,files in os.walk(root,followlinks=False,onerror=fail):
        if stop.is_set():raise Cancelled()
        dirs[:]=[d for d in dirs if not linked(P(cur)/d)]
        for name in files:
            if stop.is_set():raise Cancelled()
            p=P(cur)/name
            if p.suffix.lower() not in JPEG|RAW:continue
            if linked(p) or '\n' in name or '\r' in name:skipped+=1;continue
            try:s=p.stat()
            except OSError:scan_errors+=1;continue
            if not stat.S_ISREG(s.st_mode):skipped+=1;continue
            rel=p.relative_to(root).as_posix();stem=str(P(rel).with_suffix('')).casefold()
            db.execute("""INSERT INTO photos(path,stem,kind,size,mtime,seen,status) VALUES(?,?,?,?,?,?,'pending')
            ON CONFLICT(path) DO UPDATE SET stem=excluded.stem,kind=excluded.kind,seen=excluded.seen,
            status=CASE WHEN photos.size=excluded.size AND photos.mtime=excluded.mtime AND photos.status='ok' THEN 'ok' ELSE 'pending' END,
            size=excluded.size,mtime=excluded.mtime""",(rel,stem,category(p),s.st_size,s.st_mtime_ns,generation))
            count+=1
            if count%250==0:db.commit();progress(f'写真一覧を確認中：{count:,} 枚')
    # If scan errors, do not delete records that might be inaccessible; omit stale entries from this scan.
    if not scan_errors:db.execute('DELETE FROM photos WHERE seen<>?',(generation,))
    db.commit();return generation,count,skipped,scan_errors
def summary(db,generation,total,skipped,scan_errors,complete):
    where="seen=? AND status='ok'"
    q=lambda sql:db.execute(sql,(generation,)).fetchall()
    ok,gps,alt,date,off,exif,warnings=q(f'SELECT COUNT(*),COUNT(lat),COUNT(alt),COUNT(date),COUNT(offset),COALESCE(SUM(exif),0),COALESCE(SUM(warning),0) FROM photos WHERE {where}')[0]
    counts=dict(q('SELECT kind,COUNT(*) FROM photos WHERE seen=? GROUP BY kind'))
    errors=q("SELECT COUNT(*) FROM photos WHERE seen=? AND status='error'")[0][0]
    dup=q(f'SELECT COALESCE(SUM(n-1),0),COUNT(*) FROM (SELECT COUNT(*) n FROM photos WHERE {where} AND sha IS NOT NULL GROUP BY sha HAVING n>1)')[0]
    pairs=q(f'SELECT COUNT(*) FROM (SELECT stem FROM photos WHERE {where} GROUP BY stem HAVING COUNT(DISTINCT kind)=2)')[0][0]
    pct=lambda n:round(100*n/total,2) if total else 0
    cams=[dict(model=m,photos=n,gps=g,gps_percent=round(100*g/n,2)) for m,n,g in q(f'SELECT model,COUNT(*),COUNT(lat) FROM photos WHERE {where} GROUP BY model ORDER BY COUNT(*) DESC')]
    return dict(schema='photo-scan-summary-v1',complete=complete,total_photos=total,jpeg=counts.get('JPEG',0),raw=counts.get('RAW',0),parsed=ok,gps=gps,gps_percent=pct(gps),altitude=alt,altitude_percent=pct(alt),capture_time=date,capture_time_percent=pct(date),offset_time=off,exif_missing=ok-exif,exact_duplicate_extra_files=dup[0],exact_duplicate_groups=dup[1],raw_jpeg_candidate_groups=pairs,analysis_errors=errors,metadata_warnings=warnings,unprocessed=total-ok-errors,skipped_links_or_special=skipped,directory_errors=scan_errors,year_month=dict(q(f"SELECT substr(date,1,7),COUNT(*) FROM photos WHERE {where} AND date IS NOT NULL GROUP BY substr(date,1,7) ORDER BY 1")),camera_models=cams)
def write_summary(out,r):
    atomic_json(out/'summary-shareable.json',r)
    def esc(x):return html.escape(str(x),quote=True)
    rows=[('写真総数',r['total_photos']),('JPEG',r['jpeg']),('RAW',r['raw']),('解析済み',r['parsed']),('GPS情報あり',f"{r['gps']} 枚（{r['gps_percent']}%）"),('標高あり',f"{r['altitude']} 枚（{r['altitude_percent']}%）"),('撮影日時あり',f"{r['capture_time']} 枚（{r['capture_time_percent']}%）"),('時差情報あり',r['offset_time']),('Exif欠損候補',r['exif_missing']),('完全一致の追加ファイル数',r['exact_duplicate_extra_files']),('完全一致グループ数',r['exact_duplicate_groups']),('RAW/JPEG同名候補グループ',r['raw_jpeg_candidate_groups']),('解析エラー',r['analysis_errors']),('メタデータ警告',r['metadata_warnings']),('未処理',r['unprocessed']),('読み取り不可ディレクトリ',r['directory_errors'])]
    def table(head,body):
        return '<table><thead><tr>'+''.join('<th>'+esc(x)+'</th>' for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(x)+'</td>' for x in row)+'</tr>' for row in body)+'</tbody></table>'
    h="""<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><title>写真調査・集計結果</title><style>body{max-width:800px;margin:24px auto;padding:0 14px;font:16px system-ui;color:#284438;background:#f6f7f1}table{width:100%;border-collapse:collapse;background:white}th,td{padding:9px;border:1px solid #d8e3d7;text-align:left}th{background:#e7efe5}h1{font-size:25px}h2{font-size:19px}p{line-height:1.5}</style><h1>写真GPS調査・集計結果</h1><p>"""+('調査完了（エラー件数も確認してください）' if r['complete'] else '中断・部分集計です。')+'</p><p>写真ごとの座標・パス・時刻は含みません。共有前にカメラ名称等を確認してください。</p><h2>全体集計</h2>'+table(['項目','結果'],rows)+'<h2>年月別の写真枚数</h2>'+table(['年月','枚数'],r['year_month'].items())+'<h2>機種別のGPS保有率</h2>'+table(['機種','写真枚数','GPSあり','割合'],[(c['model'],c['photos'],c['gps'],str(c['gps_percent'])+'%') for c in r['camera_models']])+'</html>'
    path=out/'summary-shareable.html';fd,tmp=tempfile.mkstemp(dir=out,prefix='.summary-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(h)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def export_private(db,generation,out,stop):
    # Private PC-only manifest: capped to keep browser memory bounded. No paths, hashes or coordinates in shared summary.
    # Whole SHA used as stable id; exact byte duplicates collapsed; RAW/JPEG remain candidates.
    rows=db.execute("""SELECT sha,kind,lat,lon,alt,date,offset,model,subsec,hints,stem FROM photos WHERE seen=? AND status='ok' AND sha IS NOT NULL
    GROUP BY sha ORDER BY date IS NULL,date,sha LIMIT 20001""",(generation,))
    target=out/'PRIVATE-review.json';fd,tmp=tempfile.mkstemp(dir=out,prefix='.private-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            f.write('{"schema":"kinoko-photo-review-v1","synthetic":false,"photos":[');n=0
            for sha,kind,lat,lon,alt,date,offset,model,subsec,hints,stem in rows:
                if stop.is_set():raise Cancelled()
                if n==20000:raise SafeError('復元用出力は20,000枚までです。集計は完了済み。小分けのフォルダで再調査してください。')
                if n:f.write(',')
                m=re.match(r'^(.*?)(\d{1,12})$',stem)
                series=hashlib.sha256(m[1].encode()).hexdigest() if m else None
                seq=int(m[2]) if m else None
                json.dump(dict(id=sha,kind=kind,lat=lat,lon=lon,alt=alt,date=date,offset=offset,camera=model,
                    subsec=subsec,series=series,sequence=seq,series_hint=bool(hints and hints!='{}'),focus_hint=bool(hints and 'FocusBracket' in hints)),f,ensure_ascii=False);n+=1
            f.write(']}')
        os.replace(tmp,target)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def run(root,out,exe,stop=None,progress=print,private=False,reader=exif_batch):
    stop=stop or threading.Event();root,out=valid_paths(P(root),P(out));out.mkdir(parents=True,exist_ok=True)
    # An OS lock is released automatically even after a forced interruption.
    lockpath=out/'.scan.lock'
    if lockpath.is_symlink() or (lockpath.exists() and linked(lockpath)):raise SafeError('保存先のリンクは利用できません。')
    if not (out/'private.sqlite3').exists() and any(p.name!='.scan.lock' for p in out.iterdir()):raise SafeError('新しい空の保存フォルダを選択してください。')
    with lockpath.open('a+b') as lock:
        lock.seek(0,2)
        if lock.tell()==0:lock.write(b'0');lock.flush()
        lock.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:raise SafeError('この保存先は別の調査で使用中です。')
        return run_locked(root,out,exe,stop,progress,private,reader)
def run_locked(root,out,exe,stop,progress,private,reader):
    db=open_db(root,out)
    try:
        gen,total,skipped,scan_errors=inventory(db,root,stop,progress)
        done=db.execute("SELECT COUNT(*) FROM photos WHERE seen=? AND status='ok'",(gen,)).fetchone()[0]
        progress(f'解析済み {done:,} / {total:,} 枚（再開分を含む）')
        try:
            while True:
                if stop.is_set():raise Cancelled()
                batch=db.execute("SELECT path,size,mtime FROM photos WHERE seen=? AND status='pending' ORDER BY path LIMIT 24",(gen,)).fetchall()
                if not batch:break
                valid=[];bad=[]
                for rel,size,mtime in batch:
                    f=root/rel
                    try:
                        s=f.stat()
                        if linked(f) or s.st_size!=size or s.st_mtime_ns!=mtime:raise OSError()
                        sha=hash_file(f,stop);valid.append((rel,size,mtime,sha,f))
                    except OSError:bad.append(rel)
                meta=reader(exe,[r[-1] for r in valid],stop) if valid else []
                if len(meta)!=len(valid):raise SafeError('ExifTool応答件数が異なります。')
                for (rel,size,mtime,sha,f),m in zip(valid,meta):
                    try:
                        s=f.stat()
                        if linked(f) or s.st_size!=size or s.st_mtime_ns!=mtime:raise OSError()
                        if m['error']:raise OSError()
                    except OSError:bad.append(rel);continue
                    db.execute("""UPDATE photos SET status='ok',sha=?,lat=?,lon=?,alt=?,date=?,offset=?,model=?,format=?,exif=?,warning=?,subsec=?,hints=? WHERE path=?""",
                        (sha,m['lat'],m['lon'],m['alt'],m['date'],m['offset'],m['model'],m['format'],int(m['exif']),int(m['warning']),m.get('subsec'),m.get('hints'),rel))
                db.executemany("UPDATE photos SET status='error',sha=NULL WHERE path=?",[(x,) for x in bad])
                db.commit();done+=len(batch);progress(f'処理 {done:,} / {total:,} 枚')
        except Cancelled:
            write_summary(out,summary(db,gen,total,skipped,scan_errors,False));raise
        result=summary(db,gen,total,skipped,scan_errors,not bool(scan_errors))
        write_summary(out,result)
        if private:export_private(db,gen,out,stop)
        return result
    finally:db.close()
def locate_exif():
    here=P(__file__).resolve().parent
    for n in (here/'exiftool.exe',here/'exiftool'/'exiftool.exe'):
        if n.is_file():return str(n)
    return shutil.which('exiftool') or shutil.which('exiftool.exe') or ''
def gui():
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    import queue
    w=tk.Tk();w.title('キノコ写真調査 Preview 3');w.geometry('770x515');w.minsize(650,480)
    box=ttk.Frame(w,padding=20);box.pack(fill='both',expand=True)
    ttk.Label(box,text='写真のGPS・Exif一括調査',font=('',18,'bold')).pack(anchor='w')
    ttk.Label(box,text='元写真は読み取り専用。解析結果はPCの選んだ別フォルダに保存します。',wraplength=680).pack(anchor='w',pady=(6,16))
    src=tk.StringVar();dst=tk.StringVar();exe=tk.StringVar(value=locate_exif());priv=tk.BooleanVar();status=tk.StringVar(value='写真フォルダ・保存先・ExifToolを指定してください。')
    def row(label,var,choose):
        ttk.Label(box,text=label).pack(anchor='w');f=ttk.Frame(box);f.pack(fill='x',pady=(0,10));ttk.Entry(f,textvariable=var).pack(side='left',fill='x',expand=True);ttk.Button(f,text='選択',command=lambda:var.set(choose() or var.get())).pack(side='right')
    row('1. 写真のあるフォルダ',src,lambda:filedialog.askdirectory())
    row('2. 別の空フォルダ（再開時は前回の保存先）',dst,lambda:filedialog.askdirectory())
    row('3. ExifTool実行ファイル',exe,lambda:filedialog.askopenfilename())
    ttk.Checkbutton(box,text='PC専用の復元用JSONも出力する（座標を含む非公開・平文ファイル）',variable=priv).pack(anchor='w',pady=6)
    ttk.Label(box,text='閲覧用 summary-shareable.html、共有用 summary-shareable.json。共有前に確認。\nprivate.sqlite3 と PRIVATE-review.json は絶対にアップロードしないでください。',wraplength=680).pack(anchor='w',pady=6)
    queue_=queue.Queue();stop=threading.Event();active=False
    def start():
        nonlocal active
        if active:return
        args=(src.get(),dst.get(),exe.get());want=priv.get()
        if not all(args) or not P(args[2]).is_file():messagebox.showerror('確認','3項目を指定してください。');return
        if not messagebox.askyesno('ローカル解析','選択した元写真を読み取り、PC内の別フォルダに位置情報を含む解析DBを保存します。クラウド同期対象外の保存先ですか？'):return
        active=True;stop.clear();go.config(state='disabled');cancel.config(state='normal');status.set('開始中…')
        def work():
            try:
                r=run(*args,stop=stop,progress=lambda x:queue_.put(('progress',x)),private=want)
                queue_.put(('done',f"完了：{r['total_photos']:,}枚、GPSあり {r['gps']:,}枚（{r['gps_percent']}%）、エラー {r['analysis_errors']}件"))
            except Cancelled:queue_.put(('done','中断しました。同じフォルダで「開始・再開」を押してください。'))
            except SafeError as e:queue_.put(('done',str(e)))
            except Exception:queue_.put(('done','処理できませんでした。ExifTool・アクセス権・保存先を確認してください。'))
        threading.Thread(target=work,daemon=True).start()
    def poll():
        nonlocal active
        try:
            while True:
                kind,msg=queue_.get_nowait();status.set(msg)
                if kind=='done':active=False;go.config(state='normal');cancel.config(state='disabled')
        except queue.Empty:pass
        w.after(150,poll)
    buttons=ttk.Frame(box);buttons.pack(fill='x',pady=10);go=ttk.Button(buttons,text='開始・再開',command=start);go.pack(side='left');cancel=ttk.Button(buttons,text='中断',state='disabled',command=stop.set);cancel.pack(side='left',padx=8)
    ttk.Label(box,textvariable=status,wraplength=680,font=('',11,'bold')).pack(anchor='w',pady=6)
    def close():
        if active:stop.set();status.set('中断処理中。完了後に閉じてください。')
        else:w.destroy()
    w.protocol('WM_DELETE_WINDOW',close);w.after(150,poll);w.mainloop()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--source');ap.add_argument('--output');ap.add_argument('--exiftool',default=locate_exif());ap.add_argument('--private-review',action='store_true');a=ap.parse_args()
    if not a.source and not a.output:gui();return
    if not a.source or not a.output or not a.exiftool:ap.error('source, output, exiftool required')
    stop=threading.Event()
    import signal
    signal.signal(signal.SIGINT,lambda *_:stop.set())
    try:
        r=run(a.source,a.output,a.exiftool,stop=stop,private=a.private_review);print('完了：',r['total_photos'],'枚 / GPSあり',r['gps'],'枚')
    except Cancelled:print('中断済み。同じ保存先を指定して再開できます。')
    except SafeError as e:print(str(e),file=sys.stderr);sys.exit(1)
    except Exception:print('処理に失敗しました。ExifTool・アクセス権・保存先を確認してください。',file=sys.stderr);sys.exit(1)
if __name__=='__main__':main()
