package jp.kinoko.hybrid

/** Main-looper owner. A new bounded lock is acquired before retiring the old one. */
interface CpuToken {
    val held:Boolean
    fun acquire(ms:Long)
    fun release()
}
class Lease(private val create:()->CpuToken) {
    companion object { const val TIMEOUT=300_000L; const val RENEW=240_000L }
    private var token:CpuToken?=null
    private var acquired=0L
    private var retired=0L
    var starts=0; private set
    var releases=0; private set
    var losses=0; private set
    var failures=0; private set
    val held get()=token?.held==true
    fun duration(now:Long)=retired+if(held) (now-acquired).coerceIn(0,TIMEOUT) else 0
    private fun retire(old:CpuToken?, now:Long) {
        if(old==null)return
        retired+=(now-acquired).coerceIn(0,TIMEOUT)
        if(old.held) { old.release(); releases++ } else losses++
    }
    fun reconcile(wanted:Boolean, now:Long) {
        val old=token
        if(!wanted) {
            retire(old,now)
            token=null
            return
        }
        if(held && now-acquired<RENEW)return
        var fresh:CpuToken?=null
        try {
            fresh=create()
            fresh.acquire(TIMEOUT)
            check(fresh.held)
            retire(old,now)
            acquired=now
            token=fresh
            starts++
        } catch(e:Exception) {
            failures++
            runCatching { if(fresh?.held==true) fresh.release() }
            runCatching { reconcile(false,now) }
            throw e
        }
    }
    fun summary(now:Long)="CPU保持 "+(if(held)"あり" else "なし")+
        " 約${duration(now)/1000}秒　取得$starts 解放$releases 失効$losses エラー$failures"
}
