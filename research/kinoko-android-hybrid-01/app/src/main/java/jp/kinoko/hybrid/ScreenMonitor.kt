package jp.kinoko.hybrid

import android.content.*
import android.hardware.display.DisplayManager
import android.os.*
import android.view.Display

/** SCREEN_OFF is non-interactive, not necessarily panel off (e.g. ambient display). */
class ScreenMonitor(private val app:Context, private val change:()->Unit) {
    private val power=app.getSystemService(PowerManager::class.java)!!
    private val displays=app.getSystemService(DisplayManager::class.java)!!
    private var registered=false
    private var watching=false
    val interactive get()=power.isInteractive
    val displayState get()=displays.getDisplay(Display.DEFAULT_DISPLAY)?.state ?: Display.STATE_UNKNOWN
    val idle get()=power.isDeviceIdleMode
    private val receiver=object:BroadcastReceiver(){
        override fun onReceive(context:Context,intent:Intent) { if(registered)change() }
    }
    private val display=object:DisplayManager.DisplayListener {
        override fun onDisplayAdded(id:Int) {}
        override fun onDisplayRemoved(id:Int) {}
        override fun onDisplayChanged(id:Int) { if(watching && id==Display.DEFAULT_DISPLAY)change() }
    }
    fun open(h:Handler) {
        val filter=IntentFilter(Intent.ACTION_SCREEN_OFF).apply {
            addAction(Intent.ACTION_SCREEN_ON)
            addAction(PowerManager.ACTION_DEVICE_IDLE_MODE_CHANGED)
            addAction(PowerManager.ACTION_POWER_SAVE_MODE_CHANGED)
        }
        if(Build.VERSION.SDK_INT>=33)app.registerReceiver(receiver,filter,Context.RECEIVER_NOT_EXPORTED)
        else app.registerReceiver(receiver,filter)
        registered=true
        displays.registerDisplayListener(display,h)
        watching=true
    }
    fun close(){
        if(registered) { registered=false;runCatching { app.unregisterReceiver(receiver) } }
        if(watching) { watching=false;runCatching { displays.unregisterDisplayListener(display) } }
    }
    fun newToken():CpuToken=object:CpuToken {
        private val lock=power.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK,"Kinoko:OfflineSimulation")
            .apply { setReferenceCounted(false) }
        override val held get()=lock.isHeld
        override fun watch(change:(Boolean)->Unit) {
            if(Build.VERSION.SDK_INT>=33) runCatching {
                lock.setStateListener(app.mainExecutor) { on -> change(on) }
            }
        }
        override fun acquire(ms:Long)=lock.acquire(ms)
        override fun release()=lock.release()
    }
}
