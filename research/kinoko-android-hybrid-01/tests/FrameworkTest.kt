package jp.kinoko.hybrid

import android.app.*
import android.content.*
import android.Manifest.permission.*
import android.location.*
import android.os.*
import android.view.*
import android.webkit.WebView
import org.junit.*
import org.junit.runner.RunWith
import org.robolectric.*
import org.robolectric.annotation.*

@RunWith(RobolectricTestRunner::class)
@Config(sdk=[30,36],manifest=Config.NONE)
@LooperMode(LooperMode.Mode.PAUSED)
class FrameworkTest {
    private val app:Application get() = RuntimeEnvironment.getApplication()
    private val gps get() = app.getSystemService(LocationManager::class.java)!!
    private val notifications get() = app.getSystemService(NotificationManager::class.java)!!
    private fun enable() {
        Shadows.shadowOf(app).grantPermissions(ACCESS_COARSE_LOCATION,ACCESS_FINE_LOCATION,POST_NOTIFICATIONS)
        Shadows.shadowOf(gps).setLocationEnabled(true)
        Shadows.shadowOf(gps).setProviderEnabled(LocationManager.GPS_PROVIDER,true)
        Shadows.shadowOf(notifications).setNotificationsEnabled(true)
    }
    private fun service()=Robolectric.buildService(Recorder::class.java).create()
    private fun web(v:View):WebView? {
        if(v is WebView)return v
        if(v is ViewGroup)for(i in 0 until v.childCount)web(v.getChildAt(i))?.let{return it}
        return null
    }
    @After fun clear() {
        Session.service?.command("end")
        Session.current=null;Session.pending=null;Session.visible=false
    }
    @Test fun activityAndDenial(){
        val a=Robolectric.buildActivity(Main::class.java).setup()
        val w=web(a.get().window.decorView)!!
        check(!w.settings.allowFileAccess && !w.settings.allowContentAccess && w.settings.blockNetworkLoads)
        check(Session.current==null && Session.visible)
        enable()
        check(app.ready(true))
        Shadows.shadowOf(app).denyPermissions(ACCESS_FINE_LOCATION)
        check(!app.ready(true) && app.ready(false))
        Shadows.shadowOf(app).denyPermissions(ACCESS_COARSE_LOCATION)
        check(app.ready(false))
        Shadows.shadowOf(gps).setLocationEnabled(false)
        check(app.ready(false))
        Shadows.shadowOf(notifications).setNotificationsEnabled(false)
        val c=service()
        Session.pending=Track(false,tick())
        c.get().onStartCommand(Intent("begin"),0,1)
        check(Session.service==null && Session.current==null)
        c.destroy()
        enable()
        Shadows.shadowOf(notifications).setNotificationsEnabled(false)
        check(!app.ready(false) && !app.ready(true))
        a.pause().stop().destroy()
    }
    @Test fun mockProviderAndLifecycle(){
        enable()
        val a=Robolectric.buildActivity(Main::class.java).setup()
        val c=service()
        val svc=c.get()
        val t=Track(true,tick())
        Session.pending=t
        check(svc.onStartCommand(Intent("begin"),0,1)==android.app.Service.START_NOT_STICKY)
        check(Session.service===svc && Session.current===t)
        val n=Shadows.shadowOf(svc).lastForegroundNotification
        check(n.visibility==Notification.VISIBILITY_PRIVATE && n.contentIntent!=null)
        fun fix(){
            SystemClock.sleep(6000)
            Shadows.shadowOf(gps).simulateLocation(Location("gps").apply {
                latitude=0.0;longitude=0.0;accuracy=5f;altitude=100.0
                elapsedRealtimeNanos=SystemClock.elapsedRealtimeNanos()
                time=utc()
            })
            Shadows.shadowOf(Looper.getMainLooper()).idle()
        }
        fix();check(t.path.size==1)
        a.pause().stop()
        fix();check(t.path.size==2 && !Session.visible)
        a.restart().start().resume().visible()
        a.recreate()
        check(Session.current===t && t.path.size==2)
        svc.command("pause");fix();check(t.path.size==2)
        svc.command("resume");fix();check(t.path.size==3 && t.path.last().segment==2)
        svc.command("end")
        check(Session.current==null && Session.service==null && Session.writes==0 && !Vault.exists(app))
        c.destroy()
        val fresh=service()
        fresh.get().onStartCommand(null,0,1)
        check(Session.current==null && Session.service==null)
        fresh.destroy()
        a.pause().stop().destroy()
    }

    @Test fun backgroundStartAndRevocation(){
        enable()
        val c=service()
        Session.visible=false
        Session.pending=Track(true,tick())
        c.get().onStartCommand(Intent("begin"),0,1)
        check(Session.service==null && Session.current==null)
        c.destroy()
        val a=Robolectric.buildActivity(Main::class.java).setup()
        val d=service()
        Session.pending=Track(true,tick())
        d.get().onStartCommand(Intent("begin"),0,2)
        check(Session.service!=null)
        Shadows.shadowOf(app).denyPermissions(ACCESS_FINE_LOCATION)
        Shadows.shadowOf(Looper.getMainLooper()).idleFor(2,java.util.concurrent.TimeUnit.SECONDS)
        check(Session.service==null && Session.current==null && !Vault.exists(app))
        d.destroy()
        a.pause().stop().destroy()
    }

    @Test fun syntheticServiceLifecycle(){
        enable()
        val a=Robolectric.buildActivity(Main::class.java).setup()
        val c=service()
        SystemClock.sleep(90000)
        val t=Track(false,tick())
        Session.pending=t
        val svc=c.get()
        svc.onStartCommand(Intent("begin"),0,1)
        check(Session.current===t && t.path.size==1)
        svc.command("mark")
        check(t.marks.size==1)
        val n=Shadows.shadowOf(svc).lastForegroundNotification
        check(n.actions.size==2 && n.visibility==Notification.VISIBILITY_PRIVATE)
        check(Shadows.shadowOf(n.contentIntent).savedIntent.component?.className==Main::class.java.name)
        val pause=Shadows.shadowOf(n.actions[0].actionIntent).savedIntent
        val end=Shadows.shadowOf(n.actions[1].actionIntent).savedIntent
        check(pause.action=="pause" && end.action=="end")
        val loop=Shadows.shadowOf(Looper.getMainLooper())
        a.pause().stop()
        loop.idleFor(16,java.util.concurrent.TimeUnit.SECONDS)
        check(!Session.visible && t.path.size>=4 && t.segments==1 && t.metres>10 && t.valid())
        svc.onStartCommand(pause,0,2)
        val before=t.path.size
        loop.idleFor(6,java.util.concurrent.TimeUnit.SECONDS)
        check(t.paused && before==t.path.size)
        svc.command("resume")
        check(t.paused)
        a.restart().start().resume().visible()
        svc.command("resume")
        loop.idleFor(6,java.util.concurrent.TimeUnit.SECONDS)
        check(!t.paused && t.path.last().segment==2)
        svc.onStartCommand(end,0,3)
        check(t.ended && Session.current==null && Session.service==null)
        Session.worker.submit {}.get()
        loop.idle()
        check(Session.writes==0)
        c.destroy()
        a.pause().stop().destroy()
    }

    @Test fun serviceDeath(){
        enable()
        val a=Robolectric.buildActivity(Main::class.java).setup()
        val c=service()
        Session.pending=Track(true,tick())
        c.get().onStartCommand(Intent("begin"),0,1)
        check(Session.current!=null)
        c.destroy()
        check(Session.current==null && Session.service==null)
        val fresh=service()
        fresh.get().onStartCommand(Intent("resume"),0,2)
        check(Session.current==null && Session.service==null && !Vault.exists(app))
        fresh.destroy()
        a.pause().stop().destroy()
    }

    @Test fun sleepFlagsAndPageResync(){
        enable()
        val a=Robolectric.buildActivity(Main::class.java).setup()
        val c=service()
        SystemClock.sleep(90000)
        val t=Track(false,tick())
        Session.pending=t
        c.get().onStartCommand(Intent("begin"),0,1)
        val w=web(a.get().window.decorView)!!
        val shadow=Shadows.shadowOf(w)
        val url="https://hybrid.invalid/index.html"
        check(shadow.lastLoadedUrl==url)
        w.webViewClient.onPageFinished(w,url)
        check(shadow.lastEvaluatedJavascript.startsWith("receive("))
        val power=Shadows.shadowOf(app.getSystemService(PowerManager::class.java)!!)
        val lock=Shadows.shadowOf(app.getSystemService(KeyguardManager::class.java)!!)
        power.setIsInteractive(false)
        lock.setIsDeviceLocked(true)
        a.pause().stop()
        check(shadow.lastEvaluatedJavascript=="resetView()")
        val loop=Shadows.shadowOf(Looper.getMainLooper())
        loop.idleFor(12,java.util.concurrent.TimeUnit.SECONDS)
        check(t.path.size>=3 && t.segments==1 && t.metres>5 && Session.current===t)
        lock.setIsDeviceLocked(false)
        power.setIsInteractive(true)
        a.restart().start().resume().visible()
        check(t.lastHidden.contains("有効 +2"))
        w.reload()
        w.webViewClient.onPageFinished(w,url)
        val call=shadow.lastEvaluatedJavascript
        check(call.startsWith("receive("))
        val packet=org.json.JSONObject(call.removePrefix("receive(").removeSuffix(")"))
        check(packet.getInt("from")==0 && packet.getJSONArray("points").length()==t.path.size)
        check(shadow.reloadInvocations==1)
        c.get().command("end")
        Session.worker.submit {}.get()
        loop.idle()
        c.destroy()
        a.pause().stop().destroy()
    }

    @Test fun cancelAuthenticationPreservesArchive() {
        val a=Robolectric.buildActivity(Main::class.java).setup()
        val f=java.io.File(app.noBackupFilesDir,"demo0.bin")
        val dummy=byteArrayOf(2,4,9)
        f.writeBytes(dummy)
        try {
            val callback=Main::class.java.getDeclaredMethod("onActivityResult",Int::class.javaPrimitiveType,
                Int::class.javaPrimitiveType,Intent::class.java).apply { isAccessible=true }
            callback.invoke(a.get(),9,android.app.Activity.RESULT_CANCELED,null)
            check(f.readBytes().contentEquals(dummy) && Session.pending==null && Session.current==null && !Session.busy)
            callback.invoke(a.get(),9,android.app.Activity.RESULT_OK,null)
            Session.worker.submit {}.get()
            Shadows.shadowOf(Looper.getMainLooper()).idle()
            check(f.readBytes().contentEquals(dummy) && Session.pending==null && Session.current==null && !Session.busy)
        } finally { f.delete();a.pause().stop().destroy() }
    }

    @Test fun syntheticWithoutLocationAndAfterTaskRemoval() {
        enable()
        Shadows.shadowOf(app).denyPermissions(ACCESS_COARSE_LOCATION,ACCESS_FINE_LOCATION)
        Shadows.shadowOf(gps).setLocationEnabled(false)
        val a=Robolectric.buildActivity(Main::class.java).setup()
        val c=service()
        val t=Track(false,tick())
        Session.pending=t
        val svc=c.get()
        svc.onStartCommand(Intent("begin"),0,1)
        check(Session.current===t && t.path.size==1)
        a.pause().stop()
        svc.onTaskRemoved(Intent())
        val loop=Shadows.shadowOf(Looper.getMainLooper())
        loop.idleFor(31,java.util.concurrent.TimeUnit.SECONDS)
        check(t.path.size==7 && t.segments==1 && t.metres>30 && t.valid())
        a.restart().start().resume().visible()
        check(t.lastHidden.contains("有効 +6"))
        svc.command("end")
        Session.worker.submit {}.get()
        loop.idle()
        c.destroy()
        a.pause().stop().destroy()
    }

    @Test fun permissionResultConsumesOneExplicitStart() {
        enable()
        Shadows.shadowOf(app).denyPermissions(ACCESS_COARSE_LOCATION,ACCESS_FINE_LOCATION)
        val a=Robolectric.buildActivity(Main::class.java).setup()
        val screen=a.get()
        val start=Main::class.java.getDeclaredMethod("start",Boolean::class.javaPrimitiveType,
            Track::class.java,Boolean::class.javaPrimitiveType,Boolean::class.javaPrimitiveType,Trial::class.java).apply { isAccessible=true }
        // Robolectric only. A direct callback leaves Activity's request-in-flight flag set.
        val dispatch=Activity::class.java.getDeclaredMethod("dispatchRequestPermissionsResult",
            Int::class.javaPrimitiveType,Intent::class.java).apply { isAccessible=true }
        fun reply(value:Int) {
            val intent=Intent()
                .putExtra("android.content.pm.extra.REQUEST_PERMISSIONS_NAMES",arrayOf(ACCESS_COARSE_LOCATION,ACCESS_FINE_LOCATION))
                .putExtra("android.content.pm.extra.REQUEST_PERMISSIONS_RESULTS",intArrayOf(value,value))
            dispatch.invoke(screen,3,intent)
        }
        // A grant callback on its own cannot issue a service request.
        reply(0)
        check(Session.pending==null)
        start.invoke(screen,true,null,false,true,null)
        reply(-1)
        check(Session.pending==null)
        start.invoke(screen,true,null,false,true,null)
        a.pause()
        enable()
        reply(0)
        check(Session.pending==null)
        a.resume().visible()
        check(Session.pending?.real==true && Session.current==null)
        Session.pending=null
        reply(0)
        check(Session.pending==null)
        a.pause().stop().destroy()
    }

    @Test fun timedCpuHoldOnlyForScreenOffSimulation() {
        enable()
        val power=Shadows.shadowOf(app.getSystemService(PowerManager::class.java)!!)
        power.setIsInteractive(true)
        val a=Robolectric.buildActivity(Main::class.java).setup()
        val c=service()
        val svc=c.get()
        val t=Track(false,tick())
        Session.pending=t
        svc.onStartCommand(Intent("begin"),0,1)
        val loop=Shadows.shadowOf(Looper.getMainLooper())
        fun waitSec(n:Long)=loop.idleFor(n,java.util.concurrent.TimeUnit.SECONDS)
        fun state(wanted:Boolean) {
            val report=svc.report(tick())
            check((if(wanted)"CPU保持 あり" else "CPU保持 なし") in report) {report}
        }
        val events=notifications.getNotificationChannel(EVENTS)
        check(events.importance==NotificationManager.IMPORTANCE_DEFAULT)
        check(notifications.getNotificationChannel(CHANNEL).importance==NotificationManager.IMPORTANCE_LOW)
        a.pause().stop()
        waitSec(10)
        state(false)
        power.setIsInteractive(false)
        app.sendBroadcast(Intent(Intent.ACTION_SCREEN_OFF))
        loop.idle()
        val n=t.path.size
        waitSec(300)
        state(true)
        check(t.path.size-n==60 && t.segments==1 && t.metres>250)
        check("取得2" in svc.report(tick()))
        power.setIsInteractive(true)
        app.sendBroadcast(Intent(Intent.ACTION_SCREEN_ON))
        loop.idle()
        state(false)
        val msg=svc.report(tick())
        check("予定 60 ・ 生成 60" in msg && "（+60）" in msg) {msg}
        a.restart().start().resume().visible()
        power.setIsInteractive(false)
        waitSec(5);state(true)
        svc.command("pause");state(false)
        power.setIsInteractive(true)
        svc.command("resume")
        power.setIsInteractive(false)
        waitSec(5);state(true)
        svc.command("end");state(false)
        check(Session.service==null && "CPU保持 なし" in Session.lastPower)
        Session.worker.submit {}.get();loop.idle()
        c.destroy()
        a.pause().stop().destroy()
    }
    @Test fun releaseOnServiceDeathAndDenial() {
        enable()
        val a=Robolectric.buildActivity(Main::class.java).setup()
        val power=Shadows.shadowOf(app.getSystemService(PowerManager::class.java)!!)
        power.setIsInteractive(false)
        val loop=Shadows.shadowOf(Looper.getMainLooper())
        for(i in 0..2) {
            enable()
            val c=service()
            val svc=c.get()
            Session.pending=Track(i==2,tick())
            svc.onStartCommand(Intent("begin"),0,1)
            check(("CPU保持 あり" in svc.report(tick()))==(i!=2))
            if(i==1) {
                Shadows.shadowOf(notifications).setNotificationsEnabled(false)
                loop.idleFor(6,java.util.concurrent.TimeUnit.SECONDS)
                check(Session.service==null)
            }
            c.destroy()
            check("CPU保持 なし" in Session.lastPower)
            Session.worker.submit {}.get();loop.idle()
        }
        a.pause().stop().destroy()
    }
    @Test fun powerSettingsAndLongWindow() {
        enable()
        val a=Robolectric.buildActivity(Main::class.java).setup()
        val pm=Shadows.shadowOf(app.getSystemService(PowerManager::class.java)!!)
        val am=Shadows.shadowOf(app.getSystemService(ActivityManager::class.java)!!)
        pm.setIsInteractive(true)
        pm.setIsPowerSaveMode(true)
        pm.setIgnoringBatteryOptimizations(app.packageName,false)
        am.setBackgroundRestricted(true)
        val flags=app.powerFlags()
        check("除外 いいえ" in flags && "省電力 はい" in flags && "背景制限 はい" in flags){flags}
        pm.setIgnoringBatteryOptimizations(app.packageName,true)
        am.setBackgroundRestricted(false)
        check("除外 はい" in app.environmentReport())
        val c=service()
        val svc=c.get()
        val t=Track(false,tick())
        Session.pending=t
        svc.onStartCommand(Intent("begin"),0,1)
        val loop=Shadows.shadowOf(Looper.getMainLooper())
        loop.idle()
        a.pause().stop()
        val n=t.path.size
        pm.setIsInteractive(false)
        app.sendBroadcast(Intent(Intent.ACTION_SCREEN_OFF))
        loop.idle()
        loop.idleFor(245,java.util.concurrent.TimeUnit.SECONDS)
        pm.setIsDeviceIdleMode(true)
        loop.idleFor(355,java.util.concurrent.TimeUnit.SECONDS)
        check("Doze はい" in app.powerFlags())
        pm.setIsDeviceIdleMode(false)
        pm.setIsInteractive(true)
        app.sendBroadcast(Intent(Intent.ACTION_SCREEN_ON))
        loop.idle()
        val msg=svc.report(tick())
        check(t.path.size-n==120 && t.segments==1 && "記録率 100.0%" in msg && "Doze 観測あり" in msg && "取得3 解放3" in msg) {msg}
        svc.command("end")
        check("CPU保持 なし" in Session.lastPower)
        Session.worker.submit {}.get();loop.idle()
        c.destroy();a.destroy()
    }
    @Test fun liveNeverCreatesCheckpointsOrCopies() {
        enable()
        val a=Robolectric.buildActivity(Main::class.java).setup()
        val t=Track(true,tick())
        val count=Session.writes
        Session.save(app,t)
        check(Session.writes==count)
        Session.current=t
        Main::class.java.getDeclaredMethod("diagnostics").apply{isAccessible=true}.invoke(a.get())
        val dialog=org.robolectric.shadows.ShadowAlertDialog.getLatestAlertDialog()
        check(dialog.getButton(DialogInterface.BUTTON_NEUTRAL).visibility!=View.VISIBLE)
        dialog.dismiss()
        Session.current=null
        a.pause().stop().destroy()
    }

    @Test fun timedLabStopsAndNeverRestoresArmedState() {
        enable()
        val power=Shadows.shadowOf(app.getSystemService(PowerManager::class.java)!!)
        power.setIsInteractive(true)
        val a=Robolectric.buildActivity(Main::class.java).setup()
        val c=service()
        val t=Track(false,tick()).apply { trial=Trial(5,false) }
        Session.pending=t
        val svc=c.get()
        svc.onStartCommand(Intent("begin"),0,1)
        val loop=Shadows.shadowOf(Looper.getMainLooper())
        loop.idleFor(12,java.util.concurrent.TimeUnit.SECONDS)
        check(t.marks.size==2)
        power.setIsInteractive(false)
        app.sendBroadcast(Intent(Intent.ACTION_SCREEN_OFF))
        loop.idleFor(290,java.util.concurrent.TimeUnit.SECONDS)
        check(t.ended && Session.service==null && Session.current==null)
        val s=svc.report(tick())
        check("60/60" in s && "CPU保持 なし" in s) {s}
        check(Track.restore(t.checkpoint(tick())).trial==null)
        c.destroy();a.pause().stop().destroy()
    }

    @Test fun strictTrialRejectsInterruptionsAndLateReturn() {
        val t=Track(false,0)
        fun trial()=Trial(5,true).apply { arm(0,1,"test",0);check(!observe(1000,true)) }
        val early=trial()
        check(early.observe(5000,false))
        early.close(5000,true,"test")
        check("途中点灯" in early.report(t,5000,false))
        val late=trial()
        check(late.observe(900000,true))
        late.close(900000,true,"test")
        check("終了遅延" in late.report(t,900000,false))
        check(runCatching{Track(true,0).trial=trial()}.isFailure)
        check(runCatching{early.report(Track(true,0),0,false)}.isFailure)
    }
}
