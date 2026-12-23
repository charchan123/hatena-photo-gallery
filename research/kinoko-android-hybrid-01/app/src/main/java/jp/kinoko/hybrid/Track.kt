package jp.kinoko.hybrid

import kotlin.math.*
import java.util.UUID

data class Fix(val lat: Double, val lon: Double, val accuracy: Double, val alt: Double?,
               val utc: Long, val tick: Long)
data class Sample(val fix: Fix, val segment: Int, val elapsed: Long)
data class Mark(val id: String, val index: Int, val elapsed: Long)
data class Row(val elapsed: Long, val utc: Long, val kind: Int)

fun vector(a: Fix, b: Fix): Pair<Double, Double> {
    val u = Math.toRadians(a.lat)
    val v = Math.toRadians(b.lat)
    val l = Math.toRadians(b.lon - a.lon)
    val h = sin((v-u)/2).pow(2) + cos(u)*cos(v)*sin(l/2).pow(2)
    val bearing = atan2(sin(l)*cos(v), cos(u)*sin(v)-sin(u)*cos(v)*cos(l))
    return 12742017.6*asin(sqrt(h.coerceIn(0.0,1.0))) to (Math.toDegrees(bearing)+360)%360
}

class Track(val real: Boolean, now: Long, val id: String = UUID.randomUUID().toString()) {
    val path = ArrayList<Sample>()
    val marks = ArrayList<Mark>()
    var paused = false
        private set
    var ended = false
        private set
    var status = "測位待ち"
        private set
    var metres = 0.0
        private set
    private var base = 0L
    private var since = now
    private var lastTick = -1L
    private var segment = 0
    private var gap = true
    private var anchor: Fix? = null
    // Only generated events enter the journal. No API accepts location payloads for disk.
    private val journal = ArrayList<Row>()
    fun elapsed(now: Long) = base + if (paused || ended) 0 else max(0,now-since)
    fun missing(reason: String) { status = reason; gap = true }
    fun age(now: Long) {
        // Real fixes use boot time. Synthetic replay and fixes use active session time.
        val at = if (real) now else elapsed(now)
        if (!paused && !ended && !gap && at-lastTick>20000) missing("信号消失")
    }
    fun live(f: Fix, now: Long) {
        require(real)
        if (paused || ended || f.tick<since || f.tick<=lastTick) return
        if (now-f.tick !in 0..20000) return missing("時刻異常")
        accept(f, elapsed(f.tick))
    }
    private fun accept(f: Fix, t: Long) {
        if (f.lat !in -85.05112878..85.05112878 || f.lon !in -180.0..180.0 ||
            !f.accuracy.isFinite() || f.accuracy<=0) return missing("測位不能")
        if (f.accuracy>35) return missing("精度低下")
        val prev = path.lastOrNull()?.fix
        if (prev!=null && !gap) {
            val dt = (f.tick-prev.tick)/1000.0
            if (dt>20) missing("信号消失")
            if (vector(prev,f).first>max(15.0,dt*3.5+max(f.accuracy,prev.accuracy)))
                return missing("位置飛び")
        }
        if (gap) { segment++; anchor=f }
        val a = checkNotNull(anchor)
        val d = vector(a,f).first
        if (d>=max(4.0,0.85*max(f.accuracy,a.accuracy))) { metres+=d; anchor=f }
        lastTick=f.tick
        gap=false
        status=if (f.accuracy>15) "精度注意" else "測位中"
        path.add(Sample(f,segment,t))
    }
    fun valid() = !gap && !paused && !ended
    fun sample(now: Long, utc: Long) {
        require(!real)
        if (paused || ended) return
        val t=elapsed(now)
        if (t-(journal.lastOrNull { it.kind==0 }?.elapsed ?: -5000)<5000) return
        applyRow(Row(t,utc,0))
    }
    private fun applyRow(r: Row) {
        if (!real) journal.add(r)
        val t=r.elapsed
        when(r.kind) {
            0 -> {
                require(!real)
                val q=t/160000.0
                // Deterministic loop on the fictitious equatorial grid. No mock device provider.
                val x=190*sin(q)
                val y=145*(1-cos(q))+24*sin(2*q)
                when ((t/1000)%600) {
                    in 90..104 -> missing("信号消失")
                    in 180..189 -> missing("精度低下")
                    else -> accept(Fix(y/111195,x/111195,6.0,780+32*sin(q*1.8),r.utc,t),t)
                }
            }
            1 -> missing("一時停止")
            2 -> missing("再測位待ち")
            3 -> if (path.isNotEmpty()) marks.add(Mark("$id-${marks.size+1}",path.lastIndex,t))
            4 -> missing("終了")
            else -> error("schema")
        }
    }
    fun mark(now: Long, utc: Long) {
        age(now)
        if (valid()) applyRow(Row(elapsed(now),utc,3))
    }
    fun pause(now: Long, utc: Long) {
        if (paused || ended) return
        base=elapsed(now); paused=true; applyRow(Row(base,utc,1))
    }
    fun resume(now: Long, utc: Long) {
        if (!paused || ended) return
        since=now; paused=false; applyRow(Row(base,utc,2))
    }
    fun finish(now: Long, utc: Long) {
        if (ended) return
        base=elapsed(now); ended=true; paused=false; applyRow(Row(base,utc,4))
    }
    fun checkpoint(now: Long): Demo {
        check(!real)
        return Demo(id,elapsed(now),journal.toList())
    }
    companion object {
        fun restore(d: Demo): Track = Track(false,0,d.id).apply {
            d.rows.forEach { applyRow(it) }
            base=d.elapsed
            ended=d.rows.lastOrNull()?.kind==4
            paused=!ended
            missing(if (ended) "終了" else "復元・停止中")
        }
    }
}
data class Demo(val id:String,val elapsed:Long,val rows:List<Row>)
