package jp.kinoko.avd

import android.app.*
import android.content.*
import android.os.*
import android.view.*
import android.webkit.WebView
import jp.kinoko.hybrid.*
import java.util.concurrent.atomic.AtomicReference

// Install only into an empty disposable Android emulator. No live location calls.
class Smoke:Instrumentation() {
    override fun onCreate(args:Bundle?) { super.onCreate(args);start() }
    private var step="launch"
    private fun main(op:()->Unit) {
        val err=AtomicReference<Throwable?>()
        runOnMainSync { try {op()}catch(e:Throwable){err.set(e)} }
        err.get()?.let { throw it }
    }
    private fun await(name:String,condition:()->Boolean) {
        step=name
        for(i in 1..120) {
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
            check(!Vault.exists(c))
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
            main { count=-1; web.reload() }
            await("web reload and sync"){
                web.evaluateJavascript("typeof track==='undefined'?-1:track.length"){count=it.toIntOrNull()?:-1}
                count>=1 && t===Session.current
            }
            main {activity.moveTaskToBack(true)}
            await("hidden"){!Session.visible}
            var n=0
            main { n=t.path.size }
            await("hidden samples"){t.path.size>=n+3 && t.segments==1 && t.metres>10 && t.valid() && t===Session.current}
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
