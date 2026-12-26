package jp.kinoko.hybrid
import java.io.File
import java.nio.file.Files
import java.security.KeyPairGenerator

fun main() {
    val t=Track(false,0)
    val s=RunStats(t,0)
    t.sample(0,0)
    s.screen(false,true,false,0,0)
    s.pulse(5000);t.sample(5000,5);s.observe(5000)
    t.mark(5000,5)
    s.screen(true,false,false,300000,10000)
    check(t.path.size==2 && t.marks.size==1)
    val msg=s.report(300000,10000)
    check(listOf("予定 60 ・ 生成 1","有効 1→2","休止推定 290000ms","欠測増 290000ms","非対話計 300秒").all {it in msg}) {msg}
    val before=t.metres
    s.pulse(300000);t.age(300000);t.sample(300000,6)
    repeat(100){t.sample(300000,7)}
    check(t.path.size==3 && t.segments==2 && before==t.metres)
    t.pause(301000,8);s.screen(true,false,false,301000,11000)
    t.resume(361000,9);s.screen(true,false,false,361000,71000)
    check("一時停止 60秒" in s.report(361000,71000))
    val dir=Files.createTempDirectory("gaps").toFile()
    try {
        val pair=KeyPairGenerator.getInstance("RSA").apply{ initialize(2048) }.generateKeyPair()
        val store=Store(dir,pair.public)
        store.save(t.checkpoint(361000))
        val recovered=Track.restore(Store(dir,pair.public).read(pair.private).first)
        check(recovered.paused && recovered.path==t.path && recovered.marks==t.marks &&
            recovered.gapMs(0)==290000L && recovered.metres==before)
        t.finish(361000,10);store.save(t.checkpoint(361000))
        val done=Track.restore(Store(dir,pair.public).read(pair.private).first)
        check(done.ended && done.path==t.path && done.marks==t.marks)
        check(dir.listFiles()!!.size==2)
    } finally {dir.deleteRecursively()}
    val r=Track(true,0)
    val mock=Fix(0.0,0.0,5.0,null,10,0)
    r.live(mock,0)
    r.live(mock.copy(tick=10000,lon=0.00008),10000)
    r.live(mock.copy(tick=10000),12000)
    r.live(mock.copy(tick=15000),50000)
    check(r.segments==2 && r.metres in 8.8..9.0 && r.received==4 && r.rejected==1 && !r.valid())
    check(r.summary(50000).contains("同時刻競合 1") && r.summary(50000).contains("5秒超 1"))
    println("PASS independent screen duration and suspension delta, no burst, gap+mark encrypted recovery, real callback counters")
}
