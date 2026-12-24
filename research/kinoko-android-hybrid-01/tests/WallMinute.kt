package jp.kinoko.hybrid

// Real wall duration on the host JVM. No Android power state or device sensors.
fun main() {
    val start=System.nanoTime()
    fun elapsed()=(System.nanoTime()-start)/1_000_000L
    val t=Track(false,0)
    t.sample(0,System.currentTimeMillis())
    val stats=RunStats(t,0)
    while(elapsed()<60_000) {
        Thread.sleep(t.nextDelay(elapsed()))
        val at=elapsed()
        t.age(at);t.sample(at,System.currentTimeMillis())
        stats.pulse(at)
    }
    println("Host JVM real duration ms=${elapsed()} samples=${t.path.size} segments=${t.segments} metres=${t.metres}")
    check(t.path.size==13 && t.segments==1)
}
