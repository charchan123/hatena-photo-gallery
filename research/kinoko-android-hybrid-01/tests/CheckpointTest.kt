package jp.kinoko.hybrid

import java.nio.file.Files
import java.security.KeyPairGenerator

fun main() {
    val dir=Files.createTempDirectory("checkpoint").toFile()
    try {
        val keys=KeyPairGenerator.getInstance("RSA").apply{initialize(2048)}.generateKeyPair()
        val store=Store(dir,keys.public)
        val t=Track(false,0)
        for(i in listOf(0L,5000L,10000L,30000L)) {
            t.sample(i,i);if(i in 5000L..10000L)t.mark(i,i)
        }
        val now=System.currentTimeMillis()
        val c=Checkpoint("opaque",now-30000,now-100,"探索中","診断保存試験")
        val d=t.checkpoint(30001)
        store.save(d);store.writeNote(d,c,now)
        fun reader()=Store(dir,keys.public).apply { read(keys.private) }
        check(reader().readNote(keys.private,now+1)==(c to now))
        val restored=Track.restore(reader().read(keys.private).first)
        check(restored.paused && restored.marks.size==2 && restored.marks==t.marks &&
            restored.path==t.path && restored.segments==2 && restored.gapMs(0)==t.gapMs(30001))
        val n=dir.resolve("note0.bin")
        check(!n.readBytes().decodeToString().contains(c.body))
        check(runCatching{store.writeNote(d,c.copy(body="a".repeat(16385)),now)}.isFailure)
        check(runCatching{reader().readNote(keys.private,now+Checkpoint.LIFE)}.isFailure)
        val two=t.checkpoint(31000)
        store.save(two)
        n.copyTo(dir.resolve("note1.bin"))
        check(runCatching{reader().readNote(keys.private,now)}.isFailure)
        store.writeNote(two,c,now)
        fun damage(file:java.io.File) {
            val x=file.readBytes()
            x[300]=(x[300].toInt() xor 2).toByte()
            file.writeBytes(x)
        }
        damage(dir.resolve("note1.bin"))
        check(reader().read(keys.private).first==two && runCatching{reader().readNote(keys.private,now)}.isFailure)
        damage(dir.resolve("demo1.bin"))
        check(reader().read(keys.private)==(d to true) && reader().readNote(keys.private,now).first==c)
        val reboot=reader()
        for(i in 1..18) {
            val row=t.checkpoint(32000L+i)
            reboot.save(row);reboot.writeNote(row,c,now)
        }
        check(dir.listFiles()!!.size==4)
        dir.resolve(".note1.bin-new").writeBytes(byteArrayOf(5))
        Store.expire(dir,now+Checkpoint.LIFE+60000)
        check(dir.listFiles()!!.size==2 && reader().read(keys.private).first.rows==d.rows)
        println("PASS note integrity, matching revision, independent damage, atomic fallback, quota, expiry, two marks and altitude/segments")
        val e=ExitFact("opaque",now+50,6,1,2,3,4)
        fun explain(vararg rows:ExitFact)=exitReport(c,now,now+100,false,rows.toList())
        check("ANR" in explain(e) && "低メモリ" in explain(e.copy(reason=3)))
        for(bad in listOf(e.copy(run="old"),e.copy(at=now-100),e.copy(at=now+101)))
            check("不明" in explain(bad))
        check("不明" in explain(e,e) && "不明" in explain())
        check("同一" in exitReport(c,now,now+100,true,listOf(e)))
        check("分離" in exitReport(c.copy(state="終了"),now,now+100,false,listOf(e)))
        println("PASS OS exit attribution with token, time, missing, duplicate, normal and same-process guards")
    } finally { dir.deleteRecursively() }

    class Logical:CpuToken {
        override var held=false
        override fun acquire(ms:Long){held=true}
        override fun release(){held=false}
    }
    val lease=Lease{Logical()}
    lease.reconcile(true,0,0);lease.reconcile(true,240000,240000);lease.reconcile(false,601000,311859)
    val log=lease.summary(601000,311859)
    check(lease.losses==0 && lease.duration(601000)==601000L && "311859ms" in log && "121000ms" in log)
    check(240000+minOf(361000,300000)==540000)
    val g=Track(false,0)
    val stats=RunStats(g,0)
    g.sample(0,0)
    stats.screen(false,true,false,0,0)
    for(i in 1..63){
        val ms=i*5000L+when { i>55->285000L;i>40->150000L;else->0L }
        stats.screen(false,true,i in 39..56,ms,ms.coerceAtMost(310000))
        stats.pulse(ms);g.sample(ms,ms);stats.observe(ms)
    }
    stats.screen(true,false,false,601000,311859)
    val report=stats.report(601000,311859)
    check(listOf("52.5%","289141ms","予定 120 ・ 生成 63","Doze 観測あり","区間 1→3").all { it in report }){report}
    repeat(6){ stats.screen(false,true,false,602000L+it*2,312000);stats.screen(true,false,false,602001L+it*2,312001) }
    check("前3回" in stats.report(603000,313000) && "前4回" !in stats.report(603000,313000))
    println("PASS simulated 601s +63/120 52.5%, two splits, no backfill, old cap 540s vs request 601s and suspend estimate 289141ms, 3 windows")
    val r=Track(true,0)
    for(i in listOf(0,5000,10000,15000,20000,25000))r.live(Fix(0.0,i*1e-8,4.0,100.0,0,i.toLong()),25000)
    check(r.path.map{it.elapsed}==listOf(0L,5000L,10000L,15000L,20000L,25000L) && r.rejected==0 && "25000ms" in r.summary(25000))
    check(runCatching {r.checkpoint(25000)}.isFailure)
    println("PASS simulated delayed real provider batch, per-fix time vs delivery clock, stale retained, RAM only")
}
