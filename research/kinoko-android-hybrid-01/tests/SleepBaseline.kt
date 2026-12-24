package jp.kinoko.hybrid

// Scripted dispatch times, not telemetry or an inference of the OPPO sleep schedule.
fun main() {
    val boot=86_400_000L
    val t=Track(false,boot)
    for(i in 0..175) { t.age(boot+i*1000); t.sample(boot+i*1000,i*1000L) }
    val before=t.path.size
    val meters=t.metres
    check(before==36 && t.segments==1)
    for(i in listOf(5,10,100,105,195,200,295,300)) {
        val at=boot+(175+i)*1000L
        t.age(at)
        t.sample(at,1000L*i)
    }
    println("Injected 300s: points=$before -> ${t.path.size}, deltaMetres=${t.metres-meters}, segments=${t.segments}")
    check(t.path.size==44 && t.segments==4 && t.metres-meters<40)
}
