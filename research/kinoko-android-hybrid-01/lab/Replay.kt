package jp.kinoko.hybrid

import kotlin.math.*
private class Token:CpuToken {
    override var held=false
    override fun acquire(ms:Long){held=true}
    override fun release(){held=false}
}
fun main() {
    val t=Track(false,0)
    fun point(ms:Long){t.age(ms);t.sample(ms,ms)}
    for(i in 0L..54)point(i*5000)
    repeat(3){t.mark(270000,270000)}
    val before=t.path.size
    // One constructed timeline, NOT recovered event times.
    for(i in 55L..114)point(i*5000)
    point(904830)
    check(t.path.size-before==61 && t.segments==2)
    println("constructed window 731313ms expected=146 actual=${t.path.size-before} segments=${t.segments} gap=${t.gapMs(1001313)}")
    point(1001593)
    for(i in 1L..106) point(1001593+i*5000)
    check(t.segments==3 && t.gapMs(1531593)==421593L)
    val photo=t.path[209]
    val nearest=t.path.take(100).minBy{vector(it.fix,photo.fix).first}
    println("sample210 ms=${photo.elapsed} alt=${photo.fix.alt} home=${vector(t.path.first().fix,photo.fix).first} priorMs=${nearest.elapsed} deltaM=${vector(nearest.fix,photo.fix).first} marks=${t.marks.map{it.index}}")
    check(vector(nearest.fix,photo.fix).first<3 && t.marks.map{it.id}.distinct().size==3)
    val period=2*PI*160000
    val exact=Track(false,0)
    for(x in listOf(0L, (1468000-period).roundToLong(),1468000L)) exact.sample(x,x)
    val f=exact.path.last().fix
    println("1468s same XY distance=${vector(exact.path[1].fix,f).first}m alt=${f.alt} home=${vector(exact.path.first().fix,f).first}")
    check(vector(exact.path[1].fix,f).first<0.001)
    val l=Lease{Token()}
    l.reconcile(true,0,0);l.reconcile(true,244632,244600)
    l.reconcile(true,731188,308957);l.reconcile(false,731313,309105)
    println(l.summary(731313,309105))
    check(l.duration(731313)==731313L && !l.held)
    for(periodMs in listOf(240000L,120000L,Long.MAX_VALUE)) {
        var last=0L;var late=0L;var count=1
        for(ms in (0L..309000L step 5000L)+731188L) {
            if(ms-last>=periodMs){late=max(late,ms-last-periodMs);last=ms;count++}
        }
        println("fixed sleep input 309s..731.188s strategy=${if(periodMs==Long.MAX_VALUE)"session" else periodMs.toString()} requests=$count maxLate=$late missedSlots=${731188/5000-309000/5000-1}")
    }
    for(minutes in listOf(1,2,5,10,30,60,180,300)) {
        val end=minutes*60000L
        for(aligned in listOf(false,true)){
            val a=Track(false,0)
            var at=0L;var slot=0L
            while(at<=end) {
                a.sample(at,at)
                slot+=5000
                at=(if(aligned)slot else at+5000)+20
            }
            check(a.segments==1 && a.gapMs(end)==0L)
            println("virtual min=$minutes +20ms/dispatch ${if(aligned)"grid" else "relative"} points=${a.path.size}/${1+end/5000} last=${a.path.last().elapsed} distance=${a.metres.toInt()}")
        }
    }
    val live=Track(true,0)
    for(ms in 5000L..35000L step 5000L) live.live(Fix(0.0,0.0,5.0,null,ms,ms),35000)
    check(live.path.size==7 && live.rejected==0)
    check(runCatching{live.checkpoint(35000)}.isFailure)
    println("artificial location callbacks batch=7 accepted=7 historyOnly=2 checkpoint denied")
}
