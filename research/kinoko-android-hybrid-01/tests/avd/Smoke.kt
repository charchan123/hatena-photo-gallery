package jp.kinoko.avd

import android.app.*
import android.location.*
import android.content.*
import android.os.*
import android.view.*
import android.webkit.WebView
import jp.kinoko.hybrid.*
import java.util.concurrent.atomic.AtomicReference

// Install only into an empty disposable Android emulator. Provider phase uses only the emulator console.
class Smoke:Instrumentation() {
    override fun onCreate(args:Bundle?) { super.onCreate(args);minutes=args?.getString("minutes")?.toIntOrNull()?:5;phase=args?.getString("phase")?:"run";start() }
    private var minutes=5
    private var phase="run"
    private var step="launch"
    private fun main(op:()->Unit) {
        val err=AtomicReference<Throwable?>()
        runOnMainSync { try {op()}catch(e:Throwable){err.set(e)} }
        err.get()?.let { throw it }
    }
    private fun await(name:String,condition:()->Boolean) {
        step=name
        for(i in 1..(if(name=="auto ended")minutes*60+110 else 75)) {
            var good=false
            main { good=condition() }
            if(good){sendStatus(1,Bundle().apply{putString("pass",name)});return}
            Thread.sleep(1000)
        }
        error("timeout")
    }
    private fun view(v:View):WebView? {
        if (v is WebView) return v
        if (v is ViewGroup) for(i in 0 until v.childCount) view(v.getChildAt(i))?.let {return it}
        return null
    }
    @Volatile private var count=-1
    override fun onStart() {
        try {
            val c=targetContext
            check(Build.FINGERPRINT.contains("generic") || Build.MODEL.contains("sdk") || Build.HARDWARE.startsWith("ranchu"))
            check(c.packageName=="jp.kinoko.hybrid.lab03")
            check(runCatching { c.classLoader.loadClass("jp.kinoko.avd.Smoke") }.isFailure || c.packageManager.queryInstrumentation(c.packageName,0).none { it.packageName==c.packageName })
            if(phase=="proof"){
                step="generated envelope"
                syntheticEnvelope(c)
                finish(Activity.RESULT_OK,Bundle().apply{putString("fixture","pass")})
                return
            }
            if(phase in setOf("kill","force","service","renderer","restart","trim")) {
                step="fresh disposable journal"
                if(Vault.exists(c)) {
                    val x=Vault.restore(c).first
                    check(!x.real && x.marks.isNotEmpty())
                    Vault.clear(c)
                }
                Vault.prepare(c)
                val a=startActivitySync(Intent(c,Main::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                await("visible"){Session.visible}
                val t=Track(false,tick()).apply {trial=Trial(5,false)}
                main {
                    Session.resetSave();Session.pending=t
                    a.startForegroundService(Intent(c,Recorder::class.java).setAction("begin"))
                }
                await("live"){Session.service!=null && t.marks.size==2 && Session.writes==0}
                if(phase=="renderer"){
                    val web=view(a.window.decorView)!!
                    step="renderer stop"
                    main { check(web.webViewRenderProcess?.terminate()==true) }
                    await("renderer gone"){view(a.window.decorView)==null}
                    await("record continued"){t.path.size>=4 && Session.writes==0 && Session.service!=null}
                    main {Main::class.java.getDeclaredMethod("browser").apply{isAccessible=true}.invoke(a)}
                    await("web replacement"){
                        view(a.window.decorView)?.evaluateJavascript("typeof track==='undefined'?-1:track.length"){count=it.toIntOrNull()?:-1}
                        count==t.path.size
                    }
                    main {Session.service!!.command("end")}
                    await("end"){Session.writes==0 && Session.service==null}
                    finish(Activity.RESULT_OK,Bundle().apply{putString("renderer","pass")})
                    return
                }
                // One or two actual samples after the 15-second commit. Capture before stopping.
                await("between saves"){t.path.size>=6 && Session.savedPoints>=4 && Session.writes==0}
                main {
                    sendStatus(1,Bundle().apply{
                        putString("snapshot",listOf(t.elapsed(tick()),t.path.size,t.marks.size,t.segments,t.metres.toInt(),Session.savedPoints).joinToString(","))
                    })
                }
                when(phase) {
                    "kill" -> android.os.Process.killProcess(android.os.Process.myPid())
                    "service" -> {
                        main {check(a.stopService(Intent(c,Recorder::class.java)))}
                        await("service stopped"){Session.service==null && Session.current==null && Session.writes==0}
                        finish(Activity.RESULT_OK,Bundle().apply{putString("service","pass")})
                    }
                    else -> {Thread.sleep(30000);error("host stop not received")}
                }
                return
            }
            if(phase in setOf("inspect","continue","close","damage","keyloss")) {
                step="stopped archive"
                check(Session.service==null && Session.current==null)
                if(phase=="keyloss"){
                    val ks=java.security.KeyStore.getInstance("AndroidKeyStore").apply{load(null)}
                    check(ks.containsAlias("kinoko.demo.022"))
                    ks.deleteEntry("kinoko.demo.022")
                    check(runCatching{Vault.restore(c)}.isFailure && Vault.exists(c))
                    finish(Activity.RESULT_OK,Bundle().apply{putString("keyloss","pass")})
                    return
                }
                if(phase=="damage"){
                    val slots=(0..1).map{java.io.File(c.noBackupFilesDir,"demo$it.bin")}
                    check(slots.all {it.exists()} && slots[0].lastModified()!=slots[1].lastModified())
                    slots.maxBy{it.lastModified()}.writeBytes(byteArrayOf(1))
                }
                val (t,warn)=Vault.restore(c)
                if(phase=="damage")check(warn && t.marks.size==2 && t.path.size>=2)
                else check(!warn && t.paused && !t.ended && t.trial==null && t.marks.size==2)
                check(t.recoveredReport?.contains("FGS")==true)
                val snapshot=listOf(t.elapsed(tick()),t.path.size,t.marks.size,t.segments,t.metres.toInt()).joinToString(",")
                val reason=Regex("OS終了情報 [^\\n]+\\(([0-9]+)\\)").find(t.recoveredReport!!)?.groupValues?.get(1)?:"unknown"
                if(phase=="close"){
                    t.finish(tick(),utc())
                    Vault.save(c,t.checkpoint(tick()),Checkpoint("",0,utc(),"終了","FGSなし・明示終了"))
                    check(Vault.restore(c).first.ended && Session.service==null)
                }
                if(phase=="continue"){
                    val n=t.path.size
                    val a=startActivitySync(Intent(c,Main::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                    await("visible"){ Session.visible && Session.current==null }
                    main {
                        Session.pending=t
                        a.startForegroundService(Intent(c,Recorder::class.java).setAction("begin"))
                    }
                    await("explicit resume"){Session.service!=null && t.path.size>n && t.segments>=2}
                    main { Session.service!!.command("end") }
                    await("ended"){Session.service==null && Session.writes==0}
                    check(Vault.restore(c).first.ended)
                }
                finish(Activity.RESULT_OK,Bundle().apply{
                    putString("after",snapshot);putString("exitReason",reason);putString("inspect","pass")
                })
                return
            }
            if(phase=="power") {
                // Isolated app-UID comparison, not the FGS trial. Never run on a phone.
                val power=c.getSystemService(PowerManager::class.java)!!
                await("noninteractive"){!power.isInteractive}
                val lock=power.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK,"Kinoko:Comparison")
                lock.setReferenceCounted(false)
                for(mode in listOf("none","bounded","renew","delivery")) {
                    step=mode
                    val start=tick()
                    val up=SystemClock.uptimeMillis()
                    var acquisitions=0;var releases=0;var seen=0
                    fun get(ms:Long){check(!lock.isHeld);lock.acquire(ms);acquisitions++}
                    fun drop(){if(lock.isHeld){lock.release();releases++}}
                    val t=Track(false,start)
                    try {
                        if(mode=="bounded" || mode=="renew")get(22000)
                        for(i in 0..3){
                            if(i>0)Thread.sleep(5000)
                            if(mode=="renew" && i==2){drop();get(12000)}
                            if(mode=="delivery")get(1500)
                            if(lock.isHeld)seen++
                            t.sample(tick(),utc())
                            if(mode=="delivery")drop()
                        }
                    } finally {drop()}
                    check(!lock.isHeld && acquisitions==releases)
                    sendStatus(1,Bundle().apply {
                        putString("comparison",listOf(mode,tick()-start,SystemClock.uptimeMillis()-up,t.path.size,acquisitions,releases,seen).joinToString(","))
                    })
                }
                finish(Activity.RESULT_OK,Bundle().apply{putString("power","pass")})
                return
            }
            if(phase=="controlled") {
                step="isolated idle"
                val previous=Vault.restore(c).first
                check(previous.ended && previous.marks.size==2)
                Vault.clear(c);Vault.prepare(c)
                val a=startActivitySync(Intent(c,Main::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                await("idle visible"){Session.visible}
                val t=Track(false,tick())
                main {
                    Session.pending=t
                    a.startForegroundService(Intent(c,Recorder::class.java).setAction("begin"))
                }
                await("idle service"){Session.service!=null && t.path.isNotEmpty()}
                val svc=Session.service!!
                step="initial visible marks"
                main {check(Session.visible);svc.command("mark");svc.command("mark");check(t.marks.size==2)}
                step="idle counters"
                for(i in 1..16) {
                    Thread.sleep(5000)
                    main {
                        check(Session.current===t && Session.service===svc)
                        sendStatus(1,Bundle().apply{putString("counter",listOf(t.elapsed(tick()),t.path.size,t.gapMs(tick()),if(c.getSystemService(PowerManager::class.java)!!.isDeviceIdleMode)1 else 0).joinToString(","))})
                    }
                }
                main {svc.command("end")}
                await("complete"){Session.writes==0 && Session.service==null}
                check(!Session.saveFailed && !Session.noteFailed)
                finish(Activity.RESULT_OK,Bundle().apply {putString("controlled","pass")})
                return
            }
            if(phase=="mixed"){
                step="mixed isolated setup"
                check(!Vault.exists(c))
                val a=startActivitySync(Intent(c,Main::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                val manager=c.getSystemService(LocationManager::class.java)!!
                val pm=c.getSystemService(PowerManager::class.java)!!
                manager.addTestProvider("gps",false,true,false,false,true,true,true,3,1)
                manager.setTestProviderEnabled("gps",true)
                await("visible for mixed"){Session.visible && c.ready(true)}
                val begin=tick()
                val t=Track(true,begin)
                main {
                    Session.pending=t
                    a.startForegroundService(Intent(c,Recorder::class.java).setAction("begin"))
                }
                await("mixed listener"){Session.current===t && Session.service!=null}
                val svc=Session.service!!
                val setupMs=tick()-begin
                val queued=ArrayList<Location>()
                var lit=0;var dark=0;var hiddenStale=0;var resumed=0
                var maxOpen=0L
                step="mixed time"
                for(i in 1..360){
                    step="mixed schedule"
                    Thread.sleep(maxOf(1L,begin+i*5000L-tick()))
                    // Each fixture exists in RAM at actual capture time. No catch-up generation.
                    check(tick()-begin-i*5000L<1000)
                    val sample=Location("gps").apply {
                        latitude=0.002;longitude=0.001+6.0*i/111195;accuracy=5f;altitude=700.0+i
                        time=utc();elapsedRealtimeNanos=SystemClock.elapsedRealtimeNanos()
                    }
                    queued.add(sample)
                    step="mixed service"
                    main {
                        check(Session.service===svc && Session.current===t && !Vault.exists(c))
                        if(!Session.visible) { if(pm.isInteractive)lit++ else dark++ }
                        if(i==55 || i==160){
                            if(t.current(tick())==null)hiddenStale++
                            maxOpen=maxOf(maxOpen,t.gapMs(tick()))
                        }
                    }
                    if(i in 40..74 || i in 120..238)continue
                    step="mixed delivery"
                    for(q in queued) {
                        manager.setTestProviderLocation("gps",q)
                        if(queued.size>1)Thread.sleep(25)
                    }
                    queued.clear()
                    if(i==76 || i==240) {
                        Thread.sleep(450)
                        main { if(t.current(tick())!=null && t.path.size==i)resumed++ }
                    }
                }
                Thread.sleep(900)
                step="mixed results"
                main {
                    val maxDelay=t.path.maxOfOrNull{it.receivedTick-it.fix.tick}?:0
                    val old=t.path.count{it.receivedTick-it.fix.tick>20000}
                    sendStatus(1,Bundle().apply {
                        putString("mixedStat",listOf(tick()-begin,t.received,t.path.size,old,t.segments,t.metres.toInt(),maxDelay,
                            maxOpen,t.gapMs(tick()),lit,dark,hiddenStale,resumed, setupMs,t.path.firstOrNull()?.elapsed?:0).joinToString(","))
                    })
                    check(t.path.size==360 && t.received==360 && t.segments==1 && t.metres in 2153.0..2155.0)
                    check(t.gapMs(tick())==0L && hiddenStale==2 && resumed==2 && old>=140 && lit>=10 && dark>=200)
                    check(t.current(tick())!=null && Session.visible && !Vault.exists(c))
                    svc.command("mark")
                    check(t.marks.single().index==359)
                }
                await("mixed WebView sync"){
                    view(a.window.decorView)?.evaluateJavascript("typeof track!=='undefined' && track.length===360 && marks[0]===359 && track[359][3]===1060"){if(it=="true")count=360}
                    count==360
                }
                main {svc.command("pause")}
                check(t.paused)
                Thread.sleep(5050)
                manager.setTestProviderLocation("gps",Location("gps").apply {
                    latitude=0.002;longitude=0.001;accuracy=5f;time=utc();elapsedRealtimeNanos=SystemClock.elapsedRealtimeNanos()
                })
                Thread.sleep(550)
                main {
                    check(t.received==360 && t.path.size==360 && t.current(tick())==null)
                    svc.command("end")
                    check(Session.current==null && !Vault.exists(c) && Session.writes==0)
                }
                manager.removeTestProvider("gps")
                finish(Activity.RESULT_OK,Bundle().apply{putString("mixed","pass")})
                return
            }
            if(phase=="queued"){
                step="guest isolation"
                val previous=Vault.restore(c).first
                check(previous.ended && previous.marks.size==2)
                Vault.clear(c)
                val a=startActivitySync(Intent(c,Main::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                val manager=c.getSystemService(LocationManager::class.java)!!
                step="historical mock setup"
                manager.addTestProvider("gps",false,true,false,false,true,true,true,3,1)
                manager.setTestProviderEnabled("gps",true)
                await("provider ready"){Session.visible && c.ready(true)}
                val origin=tick()-300000
                check(origin>0)
                // The measurement times and subscription start are fixtures. Android supplies
                // the delivery clock through the same callback as on a device.
                val t=Track(true,origin)
                main {
                    Session.pending=t
                    a.startForegroundService(Intent(c,Recorder::class.java).setAction("begin"))
                }
                await("listening"){Session.current===t && Session.service!=null}
                main { a.moveTaskToBack(true) }
                await("hidden"){!Session.visible}
                Thread.sleep(2300)
                fun submit(n:Int) {
                    manager.setTestProviderLocation("gps",Location("gps").apply {
                        latitude=0.002;longitude=0.001+n*6.0/111195;accuracy=5f;altitude=700.0+n
                        time=utc()-300000+5000*n
                        elapsedRealtimeNanos=(origin+5000L*n)*1000000
                    })
                    Thread.sleep(100)
                }
                step="submit history"
                for(n in 1..55) submit(n)
                Thread.sleep(1000)
                var stale=false
                main {stale=t.path.isNotEmpty() && t.current(tick())==null}
                for(n in 56..60)submit(n)
                Thread.sleep(1500)
                step="receipt proof"
                main {
                    val old=t.path.count{it.receivedTick-it.fix.tick>20000}
                    val window=t.path.count{it.fix.tick>origin+120000}
                    val minute=t.path.count{it.fix.tick>origin+240000}
                    val ok=t.path.size==60 && old>0 && stale && t.current(tick())!=null &&
                        t.segments==1 && !Session.visible && !Vault.exists(c) && Session.writes==0
                    sendStatus(1,Bundle().apply {
                        putString("receipt",listOf(t.received,t.path.size,old,window,minute,t.segments,if(stale)1 else 0,
                            if(t.valid())1 else 0,t.metres.toInt(),t.path.maxOfOrNull{it.receivedTick-it.fix.tick}?:0).joinToString(","))
                    })
                    Session.service!!.command("end")
                    check(ok && Session.current==null && !Vault.exists(c))
                }
                manager.removeTestProvider("gps")
                finish(Activity.RESULT_OK,Bundle().apply{putString("queued","pass")})
                return
            }
            if(phase=="delivery") {
                step="delayed adapter"
                check(!Vault.exists(c))
                val a=startActivitySync(Intent(c,Main::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                await("active"){Session.visible}
                val web=view(a.window.decorView)!!
                fun point(i:Int)=Location("gps").apply {
                    latitude=0.002; longitude=0.001+i*6.0/111195
                    accuracy=5f; altitude=700.0+i; time=86400000L-i
                    elapsedRealtimeNanos=(10000L+i*5000L)*1000000L
                }
                for(n in listOf(12,36,120)) {
                    val q=Track(true,10000)
                    for(i in 1..n)q.deliver(point(i),10000L+n*5000L,1)
                    check(q.path.size==n && q.segments==1 && q.gapMs(10000L+n*5000L)==0L)
                    check(q.current(31000L+n*5000L)==null)
                }
                val t=Track(true,10000)
                t.deliver(point(1),70000,1);check(!t.valid())
                t.deliver(point(12),70000,1);t.mark(70000,1)
                val id=t.marks.single().id
                check(t.segments==2 && t.metres==0.0)
                main { Session.current=t }
                fun sync(n:Int) {
                    count=-1
                    await("web positions"){
                        web.evaluateJavascript("typeof track!=='undefined' && track.length==="+n+" && marks[0]==="+(n-1)+" && track[marks[0]][3]===712 && document.getElementById('graph').width>0"){if(it=="true")count=n}
                        count==n
                    }
                }
                sync(2)
                main {
                    for(i in 11 downTo 2)t.deliver(point(i),71000,1)
                    t.deliver(point(1),71000,1)
                    t.deliver(point(13).apply{accuracy=60f},76000,2)
                    check(t.segments==1 && t.metres in 65.9..66.1 && t.rejected==2 && t.marks.single().id==id)
                }
                sync(12)
                main {web.reload()}
                Thread.sleep(1500);sync(12)
                main {
                    t.pause(77000,2); t.resume(81000,3)
                    t.deliver(point(14),86000,3);t.deliver(point(15),86000,3)
                    t.finish(87000,3);t.deliver(point(16),91000,4)
                    check(t.segments==2 && t.path.size==13 && t.current(91000)==null)
                    Session.save(c,t);Session.current=null
                }
                check(!Vault.exists(c) && Session.writes==0)
                finish(Activity.RESULT_OK,Bundle().apply{putString("delivery","pass")})
                return
            }
            if(phase=="recover" || phase=="verify") {
                step="read after guest unlock"
                check(Session.current==null && Session.service==null)
                val restored=Vault.restore(c).first
                check(restored.ended && restored.marks.size==2 && restored.path.size>=4)
                check(restored.recoveredReport?.contains("FGS")==true)
                if(phase=="verify"){
                    step="restored window"
                    check(restored.recoveredReport!!.contains("自動検証") && restored.trial==null)
                    val a=startActivitySync(Intent(c,Main::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                    await("visible after unlock"){Session.visible}
                    val web=view(a.window.decorView)!!
                    main { Main::class.java.getDeclaredField("review").apply{isAccessible=true}.set(a,restored) }
                    await("full history"){
                        web.evaluateJavascript("typeof track==='undefined' || marks.length!==2 ? -1 : track.length"){count=it.toIntOrNull()?:-1}
                        count==restored.path.size
                    }
                    sendStatus(1,Bundle().apply{
                        putInt("web",count); putInt("restoredPoints",restored.path.size)
                        putLong("restoredMetres",restored.metres.toLong());putInt("restoredMarks",restored.marks.size)
                        putInt("restoredSegments",restored.segments)
                    })
                }
                val exits=c.getSystemService(ActivityManager::class.java)!!.getHistoricalProcessExitReasons(null,0,10)
                finish(Activity.RESULT_OK,Bundle().apply {
                    putString("restored","pass")
                    putBoolean("hasExit",exits.isNotEmpty())
                })
                return
            }
            if(phase=="timed" || phase=="regular"){
                // Only discard this run's own synthetic smoke record, never an end-user install.
                check(c.packageName=="jp.kinoko.hybrid.lab03")
                val previous=Vault.restore(c).first
                check(previous.ended && previous.marks.size==2 && previous.recoveredReport?.contains("FGS")==true)
                Vault.clear(c)
                Vault.prepare(c)
                val a=startActivitySync(Intent(c,Main::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                await("timed visible"){Session.visible && c.ready(false)}
                val t=Track(false,tick()).apply {trial=Trial(minutes,phase!="regular")}
                main {
                    Session.resetSave()
                    Session.pending=t
                    a.startForegroundService(Intent(c,Recorder::class.java).setAction("begin"))
                }
                await("timed running"){Session.current===t && Session.service!=null}
                val service=Session.service!!
                var sampled=false
                await("auto ended"){
                    if(minutes==300 && !sampled && !t.ended) {
                        val origin=t.trial!!.windowStart
                        val now=tick()
                        if(origin>=0 && now-origin>=10800000L){
                            val start=t.elapsed(origin)
                            val first=t.path.filter{it.elapsed>=start && it.elapsed<start+10800000L}
                            sendStatus(1,Bundle().apply{
                                putString("threeHour",listOf(now-origin,first.size,t.segments,t.marks.size,
                                    t.gapMs(now),Session.successes,Session.failures,if(Session.service===service)1 else 0,
                                    first.zipWithNext().maxOfOrNull{(a,b)->b.elapsed-a.elapsed}?:0).joinToString(","))
                            })
                            sampled=true
                        }
                    }
                    t.ended && Session.service==null && Session.writes==0
                }
                val report=service.report(tick())
                if(phase=="regular"){
                    check(report.contains("普段使い") && report.contains("開始設定") && report.contains("終了設定"))
                    val env=Regex("電池([0-9]{1,3})%.*?熱状態 ([0-6])").findAll(report).toList()
                    check(env.size==2)
                    sendStatus(1,Bundle().apply {
                        putInt("batteryStart",env.first().groupValues[1].toInt())
                        putInt("batteryEnd",env.last().groupValues[1].toInt())
                        putInt("thermalStart",env.first().groupValues[2].toInt())
                        putInt("thermalEnd",env.last().groupValues[2].toInt())
                    })
                }
                val count=Regex("取得([0-9]+) 解放([0-9]+)").find(report)!!.groupValues
                sendStatus(1,Bundle().apply{
                    putInt("points",t.path.size); putInt("marks",t.marks.size); putInt("segments",t.segments)
                    putInt("requests",count[1].toInt());putInt("releases",count[2].toInt())
                    putLong("seconds",t.elapsed(tick())/1000);putLong("missing",t.gapMs(tick()))
                    putBoolean("match","観測点・区間・解放条件一致" in report)
                    putInt("saved",Session.successes);putInt("failures",Session.failures)
                    putLong("window",t.trial!!.inWindow(t).toLong());putLong("metres",t.metres.toLong())
                    putLong("maxGap",t.path.zipWithNext().maxOf{(a,b)->b.elapsed-a.elapsed})
                    putLong("offMs",Regex("画面OFF計 ([0-9]+)").find(report)!!.groupValues[1].toLong()*1000)
                    putLong("lateMs",Regex("更新期超過最大 ([0-9]+)").find(report)!!.groupValues[1].toLong())
                    putLong("overMs",Regex("超過([0-9]+)ms").find(report)!!.groupValues[1].toLong())
                    putLong("cpuMs",android.os.Process.getElapsedCpuTime())
                    putInt("pssKiB",Debug.getPss().toInt())
                    putInt("enable",Regex("有効通知([0-9]+)").find(report)!!.groupValues[1].toInt())
                    putInt("disable",Regex("無効通知([0-9]+)").find(report)!!.groupValues[1].toInt())
                    putBoolean("idle","端末アイドル観測 あり" in report)
                    putBoolean("standby","待機節電設定 はい" in report)
                })
                check("CPU保持 なし" in report && count[1]==count[2] && t.marks.size==2 && t.elapsed(tick())>=minutes*60000L)
                check(!Session.noteFailed && !Session.saveFailed && Session.failures==0)
                finish(Activity.RESULT_OK,Bundle().apply{putString("timed","pass")})
                return
            }
            check(!Vault.exists(c))
            if(phase=="provider") {
                step="provider foreground"
                val a=startActivitySync(Intent(c,Main::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                val loc=c.getSystemService(LocationManager::class.java)!!
                if(Build.VERSION.SDK_INT==30){
                    step="mock setup"
                    loc.addTestProvider("gps",false,true,false,false,true,true,true,3,1)
                    loc.setTestProviderEnabled("gps",true)
                }
                await("provider ready"){Session.visible && c.ready(true)}
                main {
                    Session.pending=Track(true,tick())
                    a.startForegroundService(Intent(c,Recorder::class.java).setAction("begin"))
                }
                await("provider active"){ Session.current?.real==true && Session.service!=null }
                main { a.moveTaskToBack(true) }
                if(Build.VERSION.SDK_INT==30) {
                    step="mock delivery"
                    repeat(3) {
                        Thread.sleep(5050)
                        loc.setTestProviderLocation("gps",Location("gps").apply {
                            latitude=0.002; longitude=0.001; accuracy=6f; altitude=750.0
                            time=System.currentTimeMillis();elapsedRealtimeNanos=SystemClock.elapsedRealtimeNanos()
                        })
                    }
                }
                await("provider accepted"){ Session.current!!.path.size>=2 && !Session.visible }
                main { Session.service!!.command("end") }
                if(Build.VERSION.SDK_INT==30)loc.removeTestProvider("gps")
                check(!Vault.exists(c) && Session.writes==0)
                finish(Activity.RESULT_OK,Bundle().apply{putString("provider","pass")})
                return
            }
            step="prepare keystore"
            Vault.prepare(c)
            val intent=Intent(c,Main::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            val activity=startActivitySync(intent)
            await("visible"){Session.visible && Session.current==null}
            val web=view(activity.window.decorView)!!
            await("web ready"){
                web.evaluateJavascript("typeof receive==='function'"){if(it=="true") count=0}
                count==0
            }
            step="prerequisites"
            check(c.ready(false))
            main {
                Session.pending=Track(false,tick())
                activity.startForegroundService(Intent(c,Recorder::class.java).setAction("begin"))
            }
            await("synthetic foreground"){Session.service!=null && Session.current?.real==false && Session.current!!.path.isNotEmpty()}
            val t=Session.current!!
            main { Session.service!!.command("mark") }
            await("mark"){t.marks.size==1}
            main { Session.service!!.command("mark") }
            await("two marks"){t.marks.size==2}
            main { count=-1; web.reload() }
            await("web reload and sync"){
                web.evaluateJavascript("typeof track==='undefined'?-1:track.length"){count=it.toIntOrNull()?:-1}
                count>=1 && t===Session.current
            }
            main {activity.moveTaskToBack(true)}
            await("hidden"){!Session.visible}
            var n=0
            main { n=t.path.size }
            await("hidden samples"){t.path.size>=n+5 && t.segments>=1 && t.metres>10 && t.valid() && t===Session.current}
            sendStatus(1,Bundle().apply {
                putInt("points",t.path.size)
                putInt("segments",t.segments)
                putLong("missing",t.gapMs(tick()))
            })
            main { Session.service!!.command("pause") }
            await("pause"){t.paused}
            await("save finished"){Session.writes==0}
            val saved=Vault.exists(c)
            main {Session.service!!.command("end")}
            await("ended"){Session.service==null && Session.current==null && Session.writes==0}
            finish(Activity.RESULT_OK,Bundle().apply {putString("synthetic","pass");putBoolean("hasCheckpoint",saved)})
        } catch(e:Throwable) {
            main {Session.service?.command("end")}
            finish(Activity.RESULT_CANCELED,Bundle().apply {putString("failed",step);putString("type",e.javaClass.simpleName)})
        }
    }
}
