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
const val CHANNEL="record02"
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
    val worker=Executors.newSingleThreadExecutor()
    val ui=Handler(Looper.getMainLooper())
    var writes=0
    var busy=false
    var savedAt:Long?=null
    var savedPoints=0
    var saveFailed=false
    fun resetSave() { savedAt=null; savedPoints=0; saveFailed=false }
    fun save(c:Context,t:Track) {
        if (t.real) return
        val data=t.checkpoint(tick())
        val count=t.path.size
        val app=c.applicationContext
        writes++
        worker.execute {
            val done=runCatching { Vault.save(app,data); utc() }.getOrNull()
            ui.post {
                writes--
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
                if (t.paused) t.resume(tick(),utc())
                Session.message=if(t.real) "実GPS・終了すると消去" else "通知欄の「探索の記録」から戻れます"
                if (t.real) listen() else t.sample(tick(),utc())
                save()
                h.post(pulse)
            } catch (_:Exception) { stop("記録サービス開始失敗。権限と端末の制限を確認してください") }
        } else if (::track.isInitialized && i?.getStringExtra("run")==track.id) {
            if (i.action=="pause" || i.action=="end") command(i.action!!)
        } else if (!::track.isInitialized) stopSelf()
        return START_NOT_STICKY
    }
    private fun save() {
        saved=tick()
        if (!track.real) Session.save(this,track)
    }
    fun command(op:String) {
        if(stopped) return
        try {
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
            save()
            update()
        } catch (_:Exception) { stop("権限・サービスを確認") }
    }
    private fun stop(reason:String) {
        if (stopped) return
        stopped=true
        h.removeCallbacksAndMessages(null)
        unlisten()
        track.finish(tick(),utc())
        if (track.real) {
            Session.current=null
            Session.message="実GPS終了・記録を消去"
        } else {
            save()
            Session.current=null
            Session.message="合成終了・保存を確認中"
        }
        if(reason.isNotEmpty()) Session.message=reason
        Session.service=null
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
    }
    override fun onDestroy() {
        h.removeCallbacksAndMessages(null)
        unlisten()
        if(Session.service===this) {
            Session.service=null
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
                if(!p.hasAccuracy()) return track.badAccuracy(p.time)
                track.live(Fix(p.latitude,p.longitude,p.accuracy.toDouble(),
                    if(p.hasAltitude() && p.altitude.isFinite()) p.altitude else null,
                    p.time,p.elapsedRealtimeNanos/1000000),tick())
            }
            override fun onProviderDisabled(provider:String) {
                if(listener===this) track.missing("GPS無効")
            }
        }
        listener=l
        gps.requestLocationUpdates(LocationManager.GPS_PROVIDER,5000L,0f,l,mainLooper)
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
                if(!track.paused) {
                    track.age(now)
                    if(!track.real) {
                        track.sample(now,utc())
                        if(now-saved>=15000 && Session.writes==0) save()
                    }
                }
                if(now-notice>=5000) update()
                h.postDelayed(this,1000)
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
            .setContentTitle((if(track.real) "GPS " else "合成 ")+state)
            .setContentText("${track.elapsed(tick())/60000}分 ・ ${track.status}　タップで戻る")
            .setContentIntent(open).setOngoing(true).setOnlyAlertOnce(true)
            .setVisibility(Notification.VISIBILITY_PRIVATE)
        if(Build.VERSION.SDK_INT>=31) b.setForegroundServiceBehavior(Notification.FOREGROUND_SERVICE_IMMEDIATE)
        if(!track.paused) b.addAction(0,"一時停止",action("pause"))
        else b.addAction(0,"再開画面",open)
        return b.addAction(0,"終了",action("end")).build()
    }
}
