package jp.kinoko.hybrid

// Same order as Recorder.pulse. Boot and start are deliberately far apart.
fun main() {
    val start = 86_400_000L
    val t = Track(false,start)
    repeat(61) { i ->
        val now = start+i*1000L
        t.age(now)
        t.sample(now,1000000L-i*1000L)
        t.mark(now,0L)
    }
    println("points=${t.path.size} segments=${t.path.last().segment} distance=${t.metres} marks=${t.marks.size}/61")
    check(t.path.size==13 && t.path.last().segment==1 && t.metres in 70.0..100.0 && t.marks.size==61)
}
