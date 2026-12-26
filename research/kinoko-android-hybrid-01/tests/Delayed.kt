package jp.kinoko.hybrid
import kotlin.math.abs
import java.util.TimeZone
fun main() {
    val start=10_000L
    fun fix(i:Int)=Fix(0.0,6.0*i/111195,5.0,750.0+i,86400000L-i,start+i*5000L)
    for(n in listOf(12,36,120,3600)) {
        val a=Track(true,start)
        val b=Track(true,start)
        val end=fix(n).tick
        for(i in 1..n) {
            a.live(fix(i),fix(i).tick)
            b.live(fix(i),end,2000)
        }
        check(b.path.size==n && a.path.map{it.fix}==b.path.map{it.fix})
        check(a.metres==b.metres && b.segments==1 && b.gapMs(end)==0L)
        check(b.path.first().receivedTick==end && b.path.first().receivedUtc==2000L)
        println("PASS normal and batch seconds=${n*5} accepted=$n metres=${b.metres.toInt()} gap=0")
    }
    val t=Track(true,start)
    t.live(fix(1),70000);t.live(fix(2),70000);t.live(fix(3),70000)
    check(t.current(70000)==null && t.path.size==3)
    t.mark(70000,1);check(t.marks.isEmpty())
    t.live(fix(12),70000); t.mark(70000,2)
    val mark=t.marks.single()
    check(t.segments==2 && t.gapMs(70000)==40000L && abs(t.metres-12)<0.1)
    TimeZone.setDefault(TimeZone.getTimeZone("Pacific/Honolulu"))
    for(i in 11 downTo 4)t.live(fix(i),71000)
    check(t.segments==1 && t.gapMs(71000)==0L && abs(t.metres-66)<0.1)
    check(t.current(71000)==fix(12) && t.marks.single().id==mark.id && t.marks.single().index==11)
    check(t.path.map { it.fix.alt }==(1..12).map { fix(it).alt })
    listOf(fix(6),fix(6).copy(lon=1.0),fix(-1),fix(14),fix(1).copy(tick=-1),
        fix(13).copy(accuracy=80.0),fix(13).copy(lon=1.0)).forEach {t.live(it,75000)}
    check(t.rejected==7 && t.path.size==12)
    t.pause(76000,2); t.live(fix(13),77000); t.resume(81000,0)
    t.live(fix(14),86000);t.live(fix(13),86000);t.live(fix(15),86000)
    check(t.path.size==13 && t.segments==2 && t.path.last().elapsed==70000L)
    t.finish(87000,1);t.live(fix(16),91000)
    check(t.current(91000)==null && t.path.size==13 && runCatching{t.checkpoint(92000)}.isFailure)
    println("PASS stale-only 3/3 no marker, 40s gap healed, stable mark and altitude, bad input, boundaries, wall rollback, zone change, no checkpoint")
}
