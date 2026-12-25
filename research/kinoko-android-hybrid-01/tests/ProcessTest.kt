package jp.kinoko.hybrid

import java.io.File
import java.nio.file.Files
import java.security.*
import java.security.spec.X509EncodedKeySpec

// Child receives only the public key over stdin. Halt between the two atomic commits.
fun main(args:Array<String>) {
    if(args.size==2 && args[0]=="child") {
        val key=KeyFactory.getInstance("RSA").generatePublic(X509EncodedKeySpec(System.`in`.readBytes()))
        val s=Store(File(args[1]),key)
        val t=Track(false,0)
        for(i in 0..3600) {
            val ms=i*5000L
            t.sample(ms,ms)
            if(i==1 || i==2)t.mark(ms,ms)
            if(i%3==0) {
                val d=t.checkpoint(ms)
                s.save(d)
                if(i==3600)Runtime.getRuntime().halt(47)
                s.writeNote(d,Checkpoint("test",1,ms,"探索中","観測".repeat(760)),ms+1)
            }
        }
        error("halt not reached")
    }
    val dir=Files.createTempDirectory("child-run").toFile()
    try {
        val pair=KeyPairGenerator.getInstance("RSA").apply {initialize(2048)}.generateKeyPair()
        val p=ProcessBuilder(File(System.getProperty("java.home"),"bin/java").path,
            "-Xmx64m","-cp",System.getProperty("java.class.path"),"jp.kinoko.hybrid.ProcessTestKt","child",dir.path)
            .redirectError(ProcessBuilder.Redirect.INHERIT).start()
        p.outputStream.use {it.write(pair.public.encoded)}
        check(p.waitFor()==47)
        val s=Store(dir,pair.public)
        val t=Track.restore(s.read(pair.private).first)
        check(t.path.size==3601 && t.paused && t.marks.size==2 && t.segments==1)
        check(runCatching{s.readNote(pair.private,18000001)}.isFailure)
        val latest=dir.resolve("demo0.bin")
        latest.writeBytes(byteArrayOf(1))
        val prev=s.read(pair.private)
        check(prev.second && Track.restore(prev.first).path.size==3598 && s.readNote(pair.private,18000001).second==17985001L)
        println("PASS child JVM halt after 1201 track writes and 1200 diagnostic writes, 3601 fixes, two marks, reject stale note, matched recovery after corruption")
    } finally {dir.deleteRecursively()}
}
