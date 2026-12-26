package jp.kinoko.hybrid
import kotlin.math.*
fun main(){
    for(minutes in listOf(5,10,30,60,180,300)){
        val t=Track(false,0)
        val trial=Trial(minutes,true)
        trial.arm(0,0,"",0)
        t.sample(0,0);t.mark(0,0)
        trial.observe(0,false)
        trial.observe(2100,true)
        var lastLap=0
        var ms=0L
        for(i in 1..minutes*12){
            ms+=t.nextDelay(ms)+(i*37L%130)
            t.sample(ms,ms)
            if(i==1)t.mark(ms,ms)
            val p=t.path.last()
            val lap=floor(p.elapsed/(Math.PI*320000)).toInt()
            check(lap in lastLap..lastLap+1 && p.elapsed==ms && abs(ms-i*5000L)<130)
            check(abs(p.fix.alt!!-(780+32*sin(ms/160000.0*1.8)))<0.00001)
            lastLap=lap
        }
        val end=trial.deadline
        check(trial.observe(end,true));trial.close(end,true,"")
        t.finish(end,end)
        check("合格・" in trial.report(t,end,false) && t.segments==1 && t.path.size==minutes*12+1)
        check(t.path.zipWithNext().all{(a,b)->b.elapsed-a.elapsed in 4870..5130 && vector(a.fix,b.fix).first<9})
        check(t.marks.map{it.index}==listOf(0,1))
        println("PASS jitter min=$minutes total=${t.path.size} window=${trial.inWindow(t)} lap=$lastLap metres=${t.metres.toInt()} lastMs=$ms")
    }
    val t=Track(false,0)
    val q=Trial(10,false)
    q.arm(0,0,"",0);t.sample(0,0)
    t.sample(421600,0);repeat(20){t.sample(421600,0)}
    check(t.path.size==2 && t.segments==2 && t.metres==0.0 && t.gapMs(421600)==416600L)
    q.close(421600,false,"");check("ユーザーによる中断" in q.report(t,421600,false))
    val r=Trial(5,false)
    r.arm(0,0,"",0);r.close(500,false,"",true);check("異常終了" in r.report(t,500,false))
    println("PASS no catch-up after clock jump; user stop and service loss labelled separately")
}
