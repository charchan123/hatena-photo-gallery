package jp.kinoko.hybrid
import java.nio.file.Files
import java.security.KeyPairGenerator

fun main(){
    val dir=Files.createTempDirectory("demo").toFile()
    try {
        val k=KeyPairGenerator.getInstance("RSA").apply{initialize(2048)}.generateKeyPair()
        val t=Track(false,0)
        for(i in 0L..20L)t.sample(i*5000,i*5000)
        t.mark(100000,100000)
        val a=t.checkpoint(100001)
        Before(dir,k.public).save(a)
        val store=Store(dir,k.public)
        check(store.read(k.private)==(a to false))
        val first=dir.resolve("demo0.bin").readBytes()
        t.sample(105000,105000); t.mark(105000,105000)
        val b=t.checkpoint(105001)
        check(a!=b)
        store.save(b)
        check(dir.resolve("demo0.bin").readBytes().contentEquals(first))
        val current=Store(dir,k.public).read(k.private)
        val live=Track.restore(current.first)
        check(current==(b to false) && live.paused && live.marks.size==2 && live.path==t.path)
        println("PASS legacy synthetic journal → tagged v3 on next save, previous slot intact, paused, two marks")
        dir.resolve("demo1.bin").writeBytes(byteArrayOf(1))
        check(Store(dir,k.public).read(k.private)==(a to true))
        val future=Future(dir,k.public)
        future.read(k.private); future.save(b)
        val image=dir.resolve("demo1.bin").readBytes()
        check(runCatching{Store(dir,k.public).read(k.private)}.exceptionOrNull() is UnsupportedOperationException)
        check(dir.resolve("demo1.bin").readBytes().contentEquals(image))
        println("PASS corrupt v3 → previous slot with warning; authenticated unknown schema → block restore")
    } finally {dir.deleteRecursively()}
}
