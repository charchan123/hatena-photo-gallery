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
    override fun onCreate(args:Bundle?) { super.onCreate(args);phase=args?.getString("phase")?:"run";start() }
    private var phase="run"
    private var step="launch"
    private fun main(op:()->Unit) {
        val err=AtomicReference<Throwable?>()
        runOnMainSync { try {op()}catch(e:Throwable){err.set(e)} }
        err.get()?.let { throw it }
    }
    private fun await(name:String,condition:()->Boolean) {
        step=name
        for(i in 1..(if(name=="auto ended")370 else 75)) {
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
            if(phase=="recover" || phase=="verify") {
                step="read after guest unlock"
                check(Session.current==null && Session.service==null)
                val restored=Vault.restore(c).first
                check(restored.ended && restored.marks.size==2 && restored.path.size>=4)
                check(restored.recoveredReport?.contains("FGS")==true)
                if(phase=="verify")check(restored.recoveredReport!!.contains("自動検証") && restored.trial==null)
                val exits=c.getSystemService(ActivityManager::class.java)!!.getHistoricalProcessExitReasons(null,0,10)
                finish(Activity.RESULT_OK,Bundle().apply {
                    putString("restored","pass")
                    putBoolean("hasExit",exits.isNotEmpty())
                })
                return
            }
            if(phase=="timed"){
                // Only discard this run's own synthetic smoke record, never an end-user install.
                check(c.packageName=="jp.kinoko.hybrid.lab02")
                val previous=Vault.restore(c).first
                check(previous.ended && previous.marks.size==2 && previous.recoveredReport?.contains("FGS")==true)
                Vault.clear(c)
                Vault.prepare(c)
                val a=startActivitySync(Intent(c,Main::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                await("timed visible"){Session.visible && c.ready(false)}
                val t=Track(false,tick()).apply {trial=Trial(5,true)}
                main {
                    Session.resetSave()
                    Session.pending=t
                    a.startForegroundService(Intent(c,Recorder::class.java).setAction("begin"))
                }
                await("timed running"){Session.current===t && Session.service!=null}
                val service=Session.service!!
                await("auto ended"){t.ended && Session.service==null && Session.writes==0}
                val report=service.report(tick())
                val count=Regex("取得([0-9]+) 解放([0-9]+)").find(report)!!.groupValues
                sendStatus(1,Bundle().apply{
                    putInt("points",t.path.size); putInt("marks",t.marks.size); putInt("segments",t.segments)
                    putInt("requests",count[1].toInt());putInt("releases",count[2].toInt())
                    putLong("seconds",t.elapsed(tick())/1000);putLong("missing",t.gapMs(tick()))
                    putBoolean("match","観測点・区間・解放条件一致" in report)
                    putInt("saved",Session.successes)
                })
                check("CPU保持 なし" in report && count[1]==count[2] && t.marks.size==2 && t.elapsed(tick())>=300000)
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
                        Thread.sleep(6100)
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
