package jp.kinoko.hybrid

// Test-only. Artificial relative grid, no provider access or persistence.
// Evaluate delayed history separately from the freshness contract of the live marker.
private fun compare(label:String,batches:List<Pair<Long,List<Long>>>) {
    val current=Track(true,0)
    val history=Track(true,0)
    var liveAt=-1L
    var latest=-1L
    var rejected=0
    for((receipt,points) in batches){
        val rows=points.map{ms->Fix(0.0,(ms/5000)*6.0/111195,5.0,750.0,ms,ms)}
        rows.filter { receipt-it.tick in 0L..20000L }.sortedBy { it.tick }.forEach { current.live(it,receipt) }
        for(f in rows.sortedBy{it.tick}) {
            if(receipt-f.tick !in 0L..120000L || f.tick<=latest || f.tick<0) {
                rejected++; continue
            }
            val n=history.path.size
            // Replay at fix time *only* in the history evaluator, never set a stale live position.
            history.live(f,f.tick)
            if(history.path.size==n){rejected++;continue}
            latest=f.tick
            if(receipt-f.tick<=20000)liveAt=f.tick
        }
        if(receipt-liveAt>20000)liveAt=-1
    }
    fun result(t:Track)="${t.path.size} pts, ${t.segments} segments, ${t.metres.toInt()}m"
    check(history.path.zipWithNext().all{(a,b)->a.elapsed<b.elapsed})
    check(history.path.all { row -> batches.any { row.elapsed in it.second } })
    check(history.path.size+rejected==batches.sumOf{it.second.size})
    check(runCatching{history.checkpoint(999000)}.isFailure)
    println("$label baseline=${result(current)} history=${result(history)} liveFresh=${liveAt>=0} dropped=$rejected")
    when(label) {
        "normal" -> check(history.path==current.path)
        "batch60" -> check(current.path.size==5 && history.path.size==12)
        "batch180" -> check(history.path.size==25)
        "staleOnly" -> check(liveAt<0 && history.path.size==3)
        "missing" -> check(history.path.size==4 && history.segments==2 && history.metres<13)
        "badOrder" -> check(history.path.size==3 && rejected==3)
    }
}
fun main(){
    val minute=(5000L..60000L step 5000L).toList()
    compare("normal",minute.map{it to listOf(it)})
    compare("batch60",listOf(60000L to minute))
    compare("batch180",listOf(180000L to (5000L..180000L step 5000L).toList()))
    compare("staleOnly",listOf(60000L to minute.take(3)))
    compare("missing",listOf(60000L to listOf(5000L,10000L,55000L,60000L)))
    compare("badOrder",listOf(15000L to listOf(10000L,5000L,10000L,15000L,20000L),25000L to listOf(5000L)))
}
