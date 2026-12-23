package jp.kinoko.hybrid

// Test-only path, no arguments accepting a device trace. Share the native model with Chromium.
fun exportTrace() {
    val file=System.getenv("SYNTHETIC_FIXTURE") ?: return
    val rows=mutableListOf<String>()
    for(faults in listOf(false,true)){
        val t=Track(false,9000000,faults=faults)
        for(i in 0..(if(faults) 180 else 18000)){
            val ms=i*1000L
            val now=9000000+ms
            val utc=1760000000000L+ms
            t.age(now); t.sample(now,utc)
            if(i==15 || i==50 || i>0 && i%600==0) t.mark(now,utc)
            if(i !in (if(faults) listOf(45,180) else listOf(60,600,1800,3600,10800,18000)))continue
            val points=t.path.joinToString(",") {
                val f=it.fix
                "[${f.lat},${f.lon},${f.accuracy},${f.alt},${f.utc},${it.segment},${it.elapsed}]"
            }
            val (home,angle)=vector(t.path.last().fix,t.path.first().fix)
            val marks=t.marks.map{it.index}
            rows.add("""{"v":1,"mode":"run","real":false,"faults":$faults,"ms":$ms,"from":0,"more":false,"accepted":${t.path.size},"segments":${t.segments},"distance":${t.metres},"angle":$angle,"home":$home,"status":"${t.status}","next":"${t.scenario(now)}","valid":${t.valid()},"points":[$points],"marks":$marks}""")
        }
    }
    java.io.File(file).writeText(rows.joinToString("\n"))
}
