package jp.kinoko.hybrid

// Actual host time, synthetic source, no Android or device power claims.
fun main(){
    val origin=System.nanoTime()
    fun stampMs()=(System.nanoTime()-origin)/1_000_000
    val t=Track(false,0)
    val q=Trial(5,false)
    t.trial=q
    q.arm(0,System.currentTimeMillis(),"host",0)
    var n=0
    while(true) {
        val now=stampMs()
        if(q.observe(now,false))break
        t.sample(now,System.currentTimeMillis())
        if(t.path.size>t.marks.size && t.marks.size<2)t.mark(now,System.currentTimeMillis())
        if(t.path.size>n){
            n=t.path.size
            if(n%12==0)println("JVM @${now}ms n=$n")
        }
        Thread.sleep(minOf(t.nextDelay(now),q.deadline-now))
    }
    val now=stampMs()
    q.close(now,true,"host")
    t.finish(now,System.currentTimeMillis())
    println(q.report(t,now,false))
    println("host measured ms=$now marks=${t.marks.size} segments=${t.segments} gap=${t.gapMs(now)}")
    check(t.ended && q.done && t.marks.size==2 && Track.restore(t.checkpoint(now)).trial==null)
}
