package jp.kinoko.hybrid

interface CpuToken {
    val held:Boolean
    fun acquire(ms:Long)
    fun release()
    fun watch(change: (Boolean)->Unit) {}
}

// Main looper only. A transition entry describes a request, not CPU execution.
class Lease(private val clock:(()->Long)?=null,private val create:()->CpuToken) {
    companion object { const val TIMEOUT=300_000L; const val RENEW=240_000L }
    private var token:CpuToken?=null
    private var acquired=0L
    private var acquiredUp=0L
    private var retired=0L
    private var retiredUp=0L
    private var origin=-1L
    private val callbacks=ArrayDeque<String>()
    private val history=ArrayDeque<String>()
    private var maxLate=0L
    var starts=0; private set
    var releases=0; private set
    var losses=0; private set
    var failures=0; private set
    var disabled=0; private set
    var enabled=0; private set
    val held get()=token?.held==true
    fun duration(now:Long)=retired+if(token!=null) (now-acquired).coerceAtLeast(0) else 0
    private fun event(s:String) {
        if(history.size>=8)history.removeFirst()
        history.addLast(s)
    }
    private fun retire(old:CpuToken?,now:Long,up:Long,renew:Boolean) {
        if(old==null)return
        val span=(now-acquired).coerceAtLeast(0)
        val awake=(up-acquiredUp).coerceAtLeast(0)
        val late=(span-RENEW).coerceAtLeast(0)
        maxLate=maxOf(maxLate,late)
        val found=old.held
        if(found) {old.release();releases++} else losses++
        retired+=span; retiredUp+=awake
        event("+${now-origin}ms "+(if(renew)"更新" else "解放")+" 経過$span 稼働時計$awake 更新期超過$late 取得表示$found")
        token=null
    }
    fun reconcile(wanted:Boolean, now:Long,up:Long=now) {
        val old=token
        if(!wanted) { retire(old,now,up,false);return }
        if(held && now-acquired<RENEW)return
        var fresh:CpuToken?=null
        try {
            val next=create()
            fresh=next
            val serial=starts+1
            next.watch { on ->
                val current=token===next
                if(current) { if(on)enabled++ else disabled++ }
                clock?.let {
                    if(callbacks.size>=10)callbacks.removeFirst()
                    callbacks.addLast("+${it()-origin}ms #$serial ${if(on)"有効" else "無効"}${if(current)"" else "（交換・解放済等）"}")
                }
            }
            next.acquire(TIMEOUT)
            check(next.held)
            retire(old,now,up,true)
            acquired=now;acquiredUp=up
            token=next
            starts++
            if(origin<0)origin=now
            if(old==null)event("+${now-origin}ms 取得")
        } catch(e:Exception) {
            failures++
            runCatching { if(fresh?.held==true) fresh.release() }
            runCatching { reconcile(false,now,up) }
            throw e
        }
    }
    fun summary(now:Long,up:Long=now)=buildString {
        appendLine("CPU保持 "+(if(held)"あり" else "なし")+"（API）取得$starts 解放$releases 失効観測$losses エラー$failures")
        val awake=retiredUp+if(token!=null)(up-acquiredUp).coerceAtLeast(0) else 0
        appendLine("要求区間 ${duration(now)}ms ・ 稼働時計 ${awake}ms（CPU保持実効は不明）")
        appendLine("有効通知$enabled 無効通知$disabled（0は未観測） 更新240秒 期限300秒")
        appendLine("更新期超過最大 ${maxOf(maxLate,if(token!=null)now-acquired-RENEW else 0L)}ms")
        if(callbacks.isNotEmpty())appendLine("通知受領（初回取得基準）"+callbacks.joinToString(" / "))
        if(history.isNotEmpty())append("初回取得から "+history.joinToString("\n"))
    }
}
