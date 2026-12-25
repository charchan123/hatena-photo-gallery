package jp.kinoko.hybrid

import kotlin.math.roundToInt

/** Volatile counters, scoped to one explicit service run. No coordinates or absolute time. */
class RunStats(private val track:Track, start:Long) {
    private data class Reading(val at:Long,val up:Long,val active:Long,val generated:Int,val count:Int,
        val rx:Int,val metres:Int,val segments:Int,val waits:Long,val marked:Int)
    private fun read(now:Long,up:Long)=Reading(now,up,track.elapsed(now),track.generated,track.path.size,
        track.received,track.metres.roundToInt(),track.segments,track.gapMs(now),track.marks.size)
    private val first=read(start,0)
    private var from:Reading?=null
    private var darkSince:Long?=null
    private var dark=0L
    private var nonInteractive=0L
    private var idleObserved=false
    private var windowIdle=false
    private var priorIdle:Boolean?=null
    private val idleEvents=ArrayDeque<String>()
    private val windows=ArrayDeque<String>()
    private var previous=start
    private var longest=0L
    private var longestOff=0L
    private var lastOffPulse=0L
    private var lastPoint=0L
    private var maxPoint=0L
    private var accepted=0
    private var pauseAt:Long?=null
    private var pausedMs=0L
    private fun plan(a:Long,b:Long)=b/5000-a/5000
    fun pulse(now:Long) {
        if(!track.paused && pauseAt==null) {
            longest=maxOf(longest,now-previous)
            if(from!=null) {
                longestOff=maxOf(longestOff,now-lastOffPulse)
                lastOffPulse=now
            }
        }
        previous=now
    }
    fun observe(now:Long) {
        if(from!=null && track.path.size!=accepted) {
            maxPoint=maxOf(maxPoint,now-lastPoint)
            lastPoint=now;accepted=track.path.size
        }
    }
    fun screen(interactive:Boolean, displayOff:Boolean, idle:Boolean, now:Long, up:Long) {
        if(priorIdle!=idle) {
            if(idleEvents.size==6)idleEvents.removeFirst()
            idleEvents.addLast("+${now-first.at}ms "+if(idle)"ON" else "OFF")
            priorIdle=idle
        }
        if(idle)idleObserved=true
        if(from!=null && idle)windowIdle=true
        if(displayOff && darkSince==null)darkSince=now
        if(!displayOff)darkSince?.let { dark+=now-it;darkSince=null }
        if(track.paused && pauseAt==null)pauseAt=now
        if(!track.paused)pauseAt?.let { pausedMs+=now-it;pauseAt=null;previous=now;lastOffPulse=now }
        if(!interactive && from==null) {
            from=read(now,up);windowIdle=idle
            lastOffPulse=now; longestOff=0;lastPoint=now;maxPoint=0;accepted=track.path.size
        }
        from?.let { a ->
            observe(now)
            if(interactive) {
                val b=read(now,up)
                if(windows.size==3)windows.removeFirst()
                windows.addLast(window(a,b))
                nonInteractive+=now-a.at
                from=null
            }
        }
    }
    private fun window(a:Reading,b:Reading)=buildString {
        val span=b.at-a.at
        appendLine("消灯（非対話）${span/1000}秒 ・ 休止推定 ${maxOf(0L,span-(b.up-a.up))}ms")
        if(!track.real)appendLine("予定 ${plan(a.active,b.active)} ・ 生成 ${b.generated-a.generated}")
        appendLine("受信 +${b.rx-a.rx} ・ 有効 ${a.count}→${b.count}（+${b.count-a.count}）")
        val wanted=plan(a.active,b.active)
        if(!track.real && wanted>0) appendLine("記録率 "+String.format(java.util.Locale.ROOT,"%.1f%%",100.0*(b.count-a.count)/wanted))
        appendLine("発見 ${a.marked}→${b.marked}件 ・ Doze "+if(windowIdle)"観測あり" else "ON未観測")
        appendLine("累積 ${a.metres}→${b.metres}m ・ 区間 ${a.segments}→${b.segments}")
        appendLine("有効点の最大空白 ${maxOf(maxPoint,b.at-lastPoint)}ms ・ 監視最大 ${maxOf(longestOff,b.at-lastOffPulse)}ms")
        append("欠測増 ${(b.waits-a.waits).coerceAtLeast(0)}ms ・ 一時停止 ${(span-(b.active-a.active)).coerceAtLeast(0)/1000}秒")
    }
    fun report(now:Long,up:Long)=buildString {
        val current=read(now,up)
        val elapsed=now-first.at
        val active=current.active-first.active
        appendLine("今回の実経過 ${elapsed/1000}秒 ・ 有効 ${active/1000}秒 ・ 一時停止 ${(pausedMs+(pauseAt?.let{now-it}?:0))/1000}秒")
        appendLine("非対話計 ${(nonInteractive+(from?.let{now-it.at}?:0))/1000}秒 ・ 画面OFF計 ${(dark+(darkSince?.let{now-it}?:0))/1000}秒")
        appendLine("監視最大 ${longest}ms ・ 端末アイドル観測 "+if(idleObserved)"あり" else "なし")
        appendLine("Doze観測 "+idleEvents.joinToString(" / "))
        if(!track.real)appendLine("予定＝有効時間の5秒単位の切捨て差")
        from?.let {appendLine("消灯途中・観測分のみ "+window(it,current))}
        for(i in windows.indices.reversed()) appendLine("前${windows.size-i}回　"+windows[i])
        if(from==null && windows.isEmpty())appendLine("消灯記録なし")
    }
}
