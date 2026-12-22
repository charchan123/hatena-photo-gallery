package jp.kinoko.hybrid

import java.io.File
import java.nio.file.Files
import java.security.KeyPairGenerator
import kotlin.math.abs

fun main(){
    val gen=KeyPairGenerator.getInstance("RSA").apply { initialize(2048) }
    val pair=gen.generateKeyPair()
    val dir=Files.createTempDirectory("demo").toFile()
    try {
        val zero=Fix(0.0,0.0,5.0,null,10,0)
        val live=Track(true,0)
        fun point(t:Long,x:Double,a:Double=5.0)=zero.copy(tick=t,lon=x/111195,accuracy=a)
        live.live(zero,0)
        live.live(point(5000,2.0),5000)
        check(live.metres==0.0 && live.path.last().fix.alt==null)
        live.live(point(10000,10.0),10000)
        check(abs(live.metres-10)<.01 && vector(live.path.last().fix,zero).second==270.0)
        live.live(point(15000,900.0),15000)
        check(!live.valid() && live.status=="位置飛び")
        live.live(point(20000,19.0,36.0),20000)
        check(live.status=="精度低下")
        live.live(point(25000,23.0),25000)
        check(live.path.last().segment==2 && live.metres<11)
        live.age(46000);check(!live.valid())
        live.pause(47000,3000);live.resume(50000,2000)
        live.live(point(48000,31.0),52000)
        check(live.path.size==4 && live.elapsed(53000)==50000L)
        check(runCatching { live.checkpoint(0) }.isFailure)
        check(runCatching { Track(false,0).live(zero,0) }.isFailure)
        println("PASS geometry, jitter, accuracy, jump, gap, stale fix, clock rollback, live journal denial")
        val demo=Track(false,0)
        demo.sample(0,11);demo.mark(1,12);demo.pause(2,13)
        val store=Store(dir,pair.public)
        val d1=demo.checkpoint(100)
        store.save(d1);store.save(d1)
        check(dir.listFiles()!!.size==1)
        demo.resume(100,20);demo.sample(5100,24)
        val d2=demo.checkpoint(5200)
        store.save(d2)
        val file=File(dir,"demo1.bin")
        check(!String(file.readBytes()).contains(d2.id))
        check(Store(dir,pair.public).read(pair.private).first==d2)
        check(runCatching{Store(dir,pair.public).read(gen.generateKeyPair().private)}.isFailure)
        check(runCatching{Store(dir,pair.public){0L}.save(d1)}.isFailure)
        File(dir,".demo-new").writeBytes(byteArrayOf(1))
        check(Store(dir,pair.public).read(pair.private).first==d2)
        fun damage(f:File) {val b=f.readBytes();b[b.lastIndex]=(b.last().toInt() xor 1).toByte();f.writeBytes(b)}
        damage(file)
        check(Store(dir,pair.public).read(pair.private)==(d1 to true))
        damage(File(dir,"demo0.bin"))
        check(runCatching { Store(dir,pair.public).read(pair.private) }.isFailure)
        println("PASS duplicate suppression, wrong key, quota injection, orphan temp, one/both corrupted")
        for(hours in listOf(1,3,5)){
            val start=System.nanoTime()
            val t=Track(false,0)
            val s=Store(dir,pair.public)
            var count=0;var total=0L
            val end=hours*3600000L
            for(ms in 0..end step 5000L){
                t.sample(ms,1760000000000L+ms)
                if(ms%600000==0L)t.mark(ms,1760000000000L+ms)
                if(ms%15000==0L){
                    s.save(t.checkpoint(ms))
                    total+=File(dir,"demo${count%2}.bin").length();count++
                }
            }
            val restored=Track.restore(Store(dir,pair.public).read(pair.private).first)
            check(restored.paused && restored.elapsed(end*2)==end && restored.path==t.path &&
                restored.marks==t.marks && restored.metres==t.metres)
            check(t.path.last().segment>1 && t.path.size==hours*690+1)
            restored.resume(end+1000,0); restored.sample(end+7000,0)
            check(restored.path.last().segment>t.path.last().segment)
            restored.finish(end+8000,0)
            val done=Track.restore(restored.checkpoint(end+10000))
            done.resume(end+11000,0);check(done.ended)
            println("PASS ${hours}h simulated points=${t.path.size} segments=${t.path.last().segment} saves=$count bytesWritten=$total twoSlots=${dir.listFiles()!!.sumOf{it.length()}} runMs=${(System.nanoTime()-start)/1000000}")
        }
    }finally {dir.deleteRecursively()}
}
