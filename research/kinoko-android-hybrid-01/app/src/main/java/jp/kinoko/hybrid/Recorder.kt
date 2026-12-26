package jp.kinoko.hybrid

import android.Manifest.permission.*
import android.app.*
import android.content.*
import android.content.pm.PackageManager.PERMISSION_GRANTED
import android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION
import android.location.*
import android.os.*
import java.util.concurrent.Executors

fun tick() = SystemClock.elapsedRealtime()
fun utc() = System.currentTimeMillis()
fun Context.allowed(p:String) = checkSelfPermission(p)==PERMISSION_GRANTED
const val CHANNEL="record022"
const val EVENTS="events022"
fun Context.signal(title:String,warning:Boolean=false) {
    runCatching {
        if(!noticeOK())return
        val manager=getSystemService(NotificationManager::class.java)!!
        val open=PendingIntent.getActivity(this,0,Intent(this,Main::class.java),PendingIntent.FLAG_IMMUTABLE)
        val event=Notification.Builder(this,EVENTS)
            .setSmallIcon(android.R.drawable.ic_menu_mylocation)
            .setVisibility(Notification.VISIBILITY_PRIVATE)
            .setContentTitle(title).setContentIntent(open).setAutoCancel(true)
        if(!warning)event.setTimeoutAfter(6000)
        manager.notify(if(warning) 3 else 2,event.build())
    }
}
fun Context.noticeOK():Boolean {
    val n=getSystemService(NotificationManager::class.java)!!
    return n.areNotificationsEnabled() && n.getNotificationChannel(CHANNEL)?.importance!=NotificationManager.IMPORTANCE_NONE
}
fun Context.problem(real:Boolean):String?=when {
    Build.VERSION.SDK_INT>=33 && !allowed(POST_NOTIFICATIONS) -> "設定 → このアプリ → 通知を許可してください"
    !noticeOK() -> "通知設定で「探索の記録」をONにしてください"
    real && !allowed(ACCESS_COARSE_LOCATION) -> "設定 → このアプリ → 位置情報を使用中に許可してください"
    real && !allowed(ACCESS_FINE_LOCATION) -> "位置情報の「正確な位置情報」をONにしてください"
    real && !getSystemService(LocationManager::class.java)!!.isLocationEnabled -> "端末の位置情報をONにしてください"
    else -> null
}
fun Context.ready(real:Boolean)=problem(real)==null

// Confined to the application main looper, except immutable snapshots sent to one writer.
object Session {
    var current:Track?=null
    var pending:Track?=null
    var message=""
    var visible=false
    var service:Recorder?=null
    var lifecycle="このプロセスでは未開始"
    var lastPower="CPU保持なし"
    var runs=0
    val worker=Executors.newSingleThreadExecutor()
    val ui=Handler(Looper.getMainLooper())
    var writes=0
    var busy=false
    var savedAt:Long?=null
    var savedPoints=0
    var successes=0
    var failures=0
    var maxSave=0L
    var saveFailed=false
    var noteFailed=false
    fun resetSave() { noteFailed=false; successes=0;failures=0;maxSave=0; savedAt=null; savedPoints=0; saveFailed=false }
    fun save(c:Context,t:Track,n:Checkpoint?=null) {
        if (t.real) return
        val data=t.checkpoint(tick())
        val count=t.path.size
        val app=c.applicationContext
        val queued=tick()
        writes++
        worker.execute {
            val result=runCatching { Vault.save(app,data,n) }.getOrNull()
            val done=result?.first
            ui.post {
                writes--
                noteFailed=result?.second!=true
                maxSave=maxOf(maxSave,tick()-queued)
                if(done==null) {
                    failures++
                    if(!saveFailed)app.signal("自動保存に失敗しました。アプリを確認",true)
                } else successes++
                saveFailed=done==null
                if(done!=null) { savedAt=done; savedPoints=count }
                if(t.ended && current==null && message=="合成終了・保存を確認中" && writes==0)
                    message=if(done==null) "終了時保存に失敗。直前の確定分のみ" else "合成終了。復元で内容を確認できます"
            }
        }
    }
}

class Recorder:Service() {
    private val gps by lazy { getSystemService(LocationManager::class.java)!! }
    private var listener: LocationListener?=null
    private val h=Handler(Looper.getMainLooper())
    private val screen by lazy { ScreenMonitor(this) { screenChanged() } }
    internal val lease=Lease(::tick) { screen.newToken() }
    private lateinit var stats:RunStats
    private var began=0L
    private val events=ArrayDeque<String>()
    private var lastState=""
    fun event(name:String) {
        if(!::track.isInitialized || track.real)return
        if(events.size>=12)events.removeFirst()
        events.addLast(stamp(utc())+" "+name)
    }
    private fun snapshot():Checkpoint {
        check(!track.real)
        val state=when {
            track.ended && Session.lifecycle=="明示終了" -> "終了"
            stopped -> "サービス停止"
            track.paused -> "一時停止"
            else -> "探索中"
        }
        val now=tick()
        val body=buildString {
            appendLine("Lab 3 / API ${Build.VERSION.SDK_INT}")
            appendLine(powerFlags())
            if(track.trial!=null && (Session.failures>0 || Session.noteFailed))appendLine("保存判定・不合格（過去の失敗または診断不足）")
            appendLine("FGS "+Session.lifecycle)
            appendLine(report(now))
            appendLine(track.summary(now))
            appendLine("発見 ${track.marks.size}件 ・ 累積 ${track.metres.toInt()}m")
            appendLine("今回保存前 成功${Session.successes} 失敗${Session.failures}")
            append(events.joinToString("\n"))
        }
        return Checkpoint(ExitHistory.current,began,utc(),state,body)
    }
    fun report(now:Long)=(track.trial?.report(track,now,lease.held)?.plus("\n")?:"")+stats.report(now,SystemClock.uptimeMillis())+lease.summary(now,SystemClock.uptimeMillis())
    private fun trialPoint(now:Long) {
        if(track.trial!=null && track.valid() && track.marks.size<2 && track.path.size>track.marks.size)
            track.mark(now,utc())
    }
    private fun due(now:Long):Boolean {
        val trial=track.trial?:return false
        if(!trial.observe(now,!screen.interactive && screen.displayState==android.view.Display.STATE_OFF))return false
        trial.close(now,true,trialInfo())
        stop("")
        return true
    }
    private fun screenChanged() {
        if(stopped || Session.service!==this)return
        try {
            val now=tick()
            syncPower(now)
            if(due(now))return
            // Re-evaluate an overdue sample at the next power transition.
            // Never replay undispatched points or start a stopped session.
            if(!track.real && !track.paused && track.nextDelay(now)<=1L) {
                h.removeCallbacks(pulse)
                h.post(pulse)
            }
        } catch(_:Exception) { stop("電源監視エラー・停止") }
    }
    private fun syncPower(now:Long) {
        val interactive=screen.interactive
        val state="対話$interactive Doze${screen.idle}"
        if(state!=lastState) { lastState=state;event(state) }
        stats.screen(interactive,screen.displayState==android.view.Display.STATE_OFF,screen.idle,
            now,SystemClock.uptimeMillis())
        lease.reconcile(!track.real && !track.paused && !track.ended && !interactive,now,SystemClock.uptimeMillis())
    }
    private fun shutdown() {
        stopped=true
        h.removeCallbacksAndMessages(null)
        runCatching { lease.reconcile(false,tick(),SystemClock.uptimeMillis()) }
        if(::track.isInitialized) {
            runCatching { screen.close() }
            Session.lastPower=lease.summary(tick(),SystemClock.uptimeMillis())
        }
        unlisten()
    }
    private var saved=0L
    private var notice=0L
    private var stopped=false
    private lateinit var track:Track
    override fun onBind(i:Intent?)=null
    override fun onStartCommand(i:Intent?,flags:Int,startId:Int):Int {
        if (i?.action=="begin" && !::track.isInitialized) {
            val t=Session.pending
            Session.pending=null
            if (t==null || !Session.visible || !ready(t.real) || t.ended || stopped) {
                Session.message=t?.let { problem(it.real) } ?: "開始を取り消しました。画面を開いて開始してください"
                stopSelf()
                return START_NOT_STICKY
            }
            track=t
            try {
                val kind=when {
                    t.real -> FOREGROUND_SERVICE_TYPE_LOCATION
                    Build.VERSION.SDK_INT>=34 -> android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE
                    else -> 0
                }
                startForeground(1,notification(),kind)
                Session.service=this
                Session.current=t
                Session.runs++
                Session.lifecycle="明示開始・稼働中"
                if (t.paused) t.resume(tick(),utc())
                Session.message=if(t.real) "実GPS・終了すると消去" else "通知欄の「探索の記録」から戻れます"
                stats=RunStats(t,tick())
                if(!t.real) {
                    began=utc()
                    ExitHistory.begin(this)
                    event("FGS開始")
                }
                track.trial?.let { val now=tick(); it.arm(now,utc(),trialInfo(),track.elapsed(now)) }
                screen.open(h)
                syncPower(tick())
                if (t.real) listen() else t.sample(tick(),utc())
                trialPoint(tick())
                save()
                h.post(pulse)
                signal("探索を開始しました")
            } catch (_:Exception) { stop("記録サービス開始失敗。権限と端末の制限を確認してください") }
        } else if (::track.isInitialized && i?.getStringExtra("run")==track.id) {
            if (i.action=="pause" || i.action=="end") command(i.action!!)
        } else if (!::track.isInitialized) stopSelf()
        return START_NOT_STICKY
    }
    private fun save() {
        saved=tick()
        if (!track.real) Session.save(this,track,runCatching { snapshot() }.getOrNull())
    }
    fun command(op:String) {
        if(stopped) return
        try {
            if(track.trial!=null && op=="pause")return stop("")
            when(op) {
                "end" -> return stop("")
                "pause" -> {
                    if(track.paused) return
                    unlisten()
                    track.pause(tick(),utc())
                }
                "resume" -> {
                    if(!track.paused || !Session.visible || !ready(track.real)) return
                    track.resume(tick(),utc())
                    if(track.real) listen() else track.sample(tick(),utc())
                }
                "mark" -> if(Session.visible) track.mark(tick(),utc()) else return
                else -> return
            }
            event(op)
            if(op=="pause" || op=="resume") {
                syncPower(tick())
                h.removeCallbacks(pulse)
                h.post(pulse)
            }
            save()
            update()
        } catch (_:Exception) { stop("権限・サービスを確認") }
    }
    private fun stop(reason:String) {
        if (stopped) return
        shutdown()
        if(reason.isEmpty()) signal("探索を終了しました") else signal("探索サービスが停止しました",true)
        Session.lifecycle=reason.ifEmpty { "明示終了" }
        track.trial?.close(tick(),false,trialInfo(),reason.isNotEmpty())
        track.finish(tick(),utc())
        if (track.real) {
            Session.current=null
            Session.message="実GPS終了・記録を消去"
        } else {
            event("FGS停止")
            save()
            ExitHistory.close(this)
            Session.current=null
            Session.message="合成終了・保存を確認中"
        }
        if(reason.isNotEmpty()) Session.message=reason
        Session.service=null
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
    }
    override fun onDestroy() {
        if(!stopped)shutdown()
        if(Session.service===this) {
            signal("探索サービスが停止しました",true)
            Session.lifecycle="サービス破棄・自動再開なし"
            Session.service=null
            if(!track.real) {
                track.trial?.close(tick(),false,trialInfo(),true)
                if(!track.paused)track.pause(tick(),utc())
                event("サービス破棄")
                save()
                ExitHistory.close(this)
            }
            Session.current=null
            Session.message="サービス停止・自動再開なし"
        }
        super.onDestroy()
    }
    private fun listen() {
        check(track.real && listener==null)
        val l=object:LocationListener {
            override fun onLocationChanged(p:Location) {
                if(listener!==this || stopped || track.paused) return
                track.deliver(p,tick(),utc())
                stats.observe(tick())
            }
            override fun onLocationChanged(locations:MutableList<Location>) {
                locations.sortedBy { it.elapsedRealtimeNanos }.forEach { onLocationChanged(it) }
            }
            override fun onProviderDisabled(provider:String) {
                if(listener===this) track.missing("GPS無効")
            }
        }
        listener=l
        if(Build.VERSION.SDK_INT>=31) {
            val request=LocationRequest.Builder(5000L).setMinUpdateIntervalMillis(5000L)
                .setMaxUpdateDelayMillis(0L).setQuality(LocationRequest.QUALITY_HIGH_ACCURACY).build()
            gps.requestLocationUpdates(LocationManager.GPS_PROVIDER,request,mainExecutor,l)
        } else gps.requestLocationUpdates(LocationManager.GPS_PROVIDER,5000L,0f,l,mainLooper)
    }
    private fun unlisten() {
        val old=listener
        listener=null
        if(old!=null) runCatching { gps.removeUpdates(old) }
    }
    private val pulse=object:Runnable {
        override fun run() {
            if(stopped) return
            try {
                if(!ready(track.real)) return stop("権限または設定変更・停止")
                val now=tick()
                syncPower(now)
                stats.pulse(now)
                if(due(now))return
                if(!track.paused) {
                    track.age(now)
                    if(!track.real) {
                        track.sample(now,utc())
                        val before=track.marks.size
                        trialPoint(now)
                        // Commit the automatic discovery without moving the regular save deadline.
                        if(track.marks.size>before) Session.save(this@Recorder,track,runCatching { snapshot() }.getOrNull())
                        stats.observe(now)
                        if(now-saved>=14900 && Session.writes==0) save()
                    }
                }
                if(!track.paused && now-notice>=5000) update()
                val delay=when { track.paused -> 15000L; track.real -> 1000L; else -> track.nextDelay(tick()) }
                h.postDelayed(this,track.trial?.let { minOf(delay,maxOf(1L,it.deadline-tick())) }?:delay)
            } catch (_:Exception) { stop("サービス停止") }
        }
    }
    private fun update() {
        notice=tick()
        getSystemService(NotificationManager::class.java)!!.notify(1,notification())
    }
    private fun notification():Notification {
        val flags=PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        val open=PendingIntent.getActivity(this,0,Intent(this,Main::class.java),flags)
        fun action(op:String)=PendingIntent.getService(this,track.id.hashCode(),
            Intent(this,Recorder::class.java).setAction(op).putExtra("run",track.id),flags)
        val state=if(track.paused) "一時停止中" else "探索中"
        val b=Notification.Builder(this,CHANNEL).setSmallIcon(android.R.drawable.ic_menu_mylocation)
            .setContentTitle((if(track.real) "GPS " else "合成 ")+state+(if(lease.held)" ・ CPU保持要求中" else ""))
            .setContentText("${track.elapsed(tick())/60000}分 ・ ${track.status}　タップで戻る")
            .setContentIntent(open).setOngoing(true).setOnlyAlertOnce(true)
            .setVisibility(Notification.VISIBILITY_PRIVATE)
        if(Build.VERSION.SDK_INT>=31) b.setForegroundServiceBehavior(Notification.FOREGROUND_SERVICE_IMMEDIATE)
        if(track.trial==null && !track.paused) b.addAction(0,"一時停止",action("pause"))
        else if(track.paused) b.addAction(0,"再開画面",open)
        return b.addAction(0,"終了",action("end")).build()
    }
}

// Android adapter shared by single and list callbacks. Never consult the wall clock for age.
fun Track.deliver(p:Location,received:Long,wall:Long) {
    if(p.elapsedRealtimeNanos<=0L)return
    live(Fix(p.latitude,p.longitude,if(p.hasAccuracy())p.accuracy.toDouble() else Double.NaN,
        if(p.hasAltitude() && p.altitude.isFinite())p.altitude else null,
        p.time,p.elapsedRealtimeNanos/1000000),received,wall)
}
