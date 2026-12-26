package jp.kinoko.hybrid
import java.io.File
import java.nio.file.Files
import java.security.*
import java.security.spec.X509EncodedKeySpec

// Fault sites exist only in a disposable compilation of Store.kt produced by cut.sh.
fun main(args:Array<String>){
    if(args.isNotEmpty()){
        val key=KeyFactory.getInstance("RSA").generatePublic(X509EncodedKeySpec(System.`in`.readBytes()))
        val store=Store(File(args[0]),key)
        val t=Track(false,0)
        for(i in 0..6){
            val now=i*5000L
            t.sample(now,now)
            if(i==1 || i==6)t.mark(now,now)
            if(i%3==0) {
                if(i==6)System.setProperty("cut.phase",args[1])
                val d=t.checkpoint(now)
                store.save(d)
                store.writeNote(d,Checkpoint("unit",1,now,"探索中","ok"),now+1)
            }
        }
        error("unreached")
    }
    val keys=KeyPairGenerator.getInstance("RSA").apply{initialize(2048)}.generateKeyPair()
    for(phase in listOf("before","partial","synced","committed","diagnosed")){
        val folder=Files.createTempDirectory("cut").toFile()
        try{
            val child=ProcessBuilder(File(System.getProperty("java.home"),"bin/java").path,
                "-Xmx64m","-cp",System.getProperty("java.class.path"),"jp.kinoko.hybrid.PowerCutKt",folder.path,phase)
                .redirectError(ProcessBuilder.Redirect.INHERIT).start()
            child.outputStream.use{it.write(keys.public.encoded)}
            check(child.waitFor()==46)
            val s=Store(folder,keys.public)
            val t=Track.restore(s.read(keys.private).first)
            val committed=phase=="committed" || phase=="diagnosed"
            val note=runCatching{s.readNote(keys.private,31000)}.isSuccess
            check(t.paused && !t.ended && t.segments==1)
            check(t.path.size==(if(committed)7 else 4) && t.marks.size==(if(committed)2 else 1))
            check(note==(phase!="committed"))
            println("PASS cut=$phase lostMs=${30000-t.elapsed(31000)} lostPoints=${7-t.path.size} lostMarks=${2-t.marks.size} matchedNote=$note")
        }finally{folder.deleteRecursively()}
    }
}
