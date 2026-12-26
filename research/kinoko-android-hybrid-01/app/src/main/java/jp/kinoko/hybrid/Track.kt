package jp.kinoko.hybrid

import kotlin.math.*
import java.util.UUID

data class Fix(val lat: Double, val lon: Double, val accuracy: Double, val alt: Double?,
               val utc: Long, val tick: Long, val source:String="gps")
data class Sample(val fix: Fix, val segment: Int, val elapsed: Long, val receivedTick:Long=fix.tick, val receivedUtc:Long=fix.utc)
data class Mark(val id: String, val index: Int, val elapsed: Long)
data class Row(val elapsed: Long, val utc: Long, val kind: Int)

fun vector(a: Fix, b: Fix): Pair<Double, Double> {
    val u = Math.toRadians(a.lat)
    val v = Math.toRadians(b.lat)
    val l = Math.toRadians(b.lon - a.lon)
    val h = sin((v-u)/2).pow(2) + cos(u)*cos(v)*sin(l/2).pow(2)
    val bearing = atan2(sin(l)*cos(v), cos(u)*sin(v)-sin(u)*cos(v)*cos(l))
    return 12742017.6*asin(sqrt(h.coerceIn(0.0,1.0))) to (Math.toDegrees(bearing)+360)%360
}

class Track(val real: Boolean, now: Long, val id: String = UUID.randomUUID().toString(), val faults:Boolean=false) {
    init { require(!(real && faults)) }
    var trial:Trial?=null
        set(value){require(!real && !faults);field=value}
    var recoveredReport:String?=null
    var received=0
        private set
    var lastReceived:Long?=null
        private set
    val rejected get()=received-path.size
    val segments get()=path.lastOrNull()?.segment ?: 0
    var generated=0;private set
    private var trials=0
    private var maxGen=0L
    private var genAt:Long?=null
    private var rxAt:Long?=null
    private var maxRx=0L
    private var gapCount=0
    private var gaps=0L
    private var validAt:Long?=null
    private val reasons=linkedMapOf<String,Int>()
    private var hiddenTotal=0L
    private fun receipt(time:Long,at:Long) {
        received++;lastReceived=time
        rxAt?.let {maxRx=maxOf(maxRx,at-it)}
        rxAt=at
    }
    private fun reject(reason:String,split:Boolean=true) {
        reasons[reason]=(reasons[reason]?:0)+1
        if(split) missing(reason)
    }
    private fun openGap(active:Long):Long {
        val delta=active-(validAt?:0L)
        return if(delta>7500 && !ended && !paused) delta-5000 else 0L
    }
    fun gapMs(now:Long)=gaps+openGap(elapsed(now))
    private fun settle(at:Long) {
        val duration=at-(validAt?:0L)
        if(duration>7500) {gapCount++;gaps+=duration-5000}
        validAt=at
    }
    fun summary(now:Long)=buildString {
        val active=elapsed(now)
        appendLine("探索累計 ${active/1000}秒　有効 ${path.size}点 ・ ${segments}区間")
        if(!real) appendLine("予定 ${1+active/5000} ・ 生成 $generated ・ 無信号 ${trials-generated} ・ 生成最大 ${maxGen}ms")
        if(!real && !faults)appendLine("合成 #$generated ・ 完了 ${(lastGenerated.coerceAtLeast(0)/(320000*Math.PI)).toInt()}周 ・ 次の周の ${(lastGenerated.coerceAtLeast(0)%(320000*Math.PI)/1000).toInt()}秒")
        if(real)appendLine("測位→受信 最大${delayMax}ms ・ 5秒超 $delayed ・ 挿入 $inserted ・ 遅着解消 ${recoveredMs}ms")
        appendLine("受信 $received ・ 除外 $rejected ・ 受信最大 ${maxRx}ms")
        if(reasons.isNotEmpty())appendLine(reasons.entries.joinToString(" "){ "${it.key} ${it.value}" })
        appendLine("欠測 ${gapCount+if(openGap(active)>0)1 else 0}回 ・ ${gapMs(now)}ms")
        appendLine("画面非表示計 ${(hiddenTotal+(hidden?.let{now-it.time}?:0))/1000}秒")
        appendLine(lastHidden)
    }
    fun ageMs(now:Long):Long? = if(path.isEmpty()) null else
        max(0L,(if(real) now else elapsed(now))-lastTick)
    private data class Snapshot(val time:Long, val n:Int, val rx:Int, val metres:Double, val segments:Int)
    private var hidden:Snapshot?=null
    var lastHidden="非表示の記録なし"
        private set
    fun visibility(show:Boolean, now:Long) {
        if(!show && hidden==null) hidden=Snapshot(now,path.size,received,metres,segments)
        if(show) hidden?.let {
            val d=path.size-it.n
            lastHidden="直前の非表示 ${(now-it.time)/1000}秒　受信 +${received-it.rx} / 有効 +$d\n累積 +${(metres-it.metres).roundToInt()} m ・ 区間 +${segments-it.segments}" +
                if(d==0) "　採用なし" else if(real) "　受信時点の差分" else "　点番号 ${it.n+1}〜${path.size}"
            hiddenTotal+=now-it.time
            hidden=null
        }
    }
    fun scenario(now:Long):String {
        if(!faults)return ""
        val sec=(elapsed(now)/1000%180).toInt()
        val stages=listOf(30 to "信号消失",55 to "復帰",70 to "精度低下",85 to "復帰",
            100 to "古い測位",110 to "復帰",120 to "位置飛び",125 to "復帰",
            140 to "静止",160 to "移動再開",210 to "信号消失")
        val next=stages.first { it.first>sec }
        return "次は${next.second}（約${next.first-sec}秒後）"
    }
    val path = ArrayList<Sample>()
    val marks = ArrayList<Mark>()
    var paused = false
        private set
    var ended = false
        private set
    var status = "測位待ち"
        private set
    var metres = 0.0
        private set
    private var base = 0L
    private var since = now
    private var lastTick = -1L
    private var segment = 0
    private var gap = true
    private var anchor: Fix? = null
    // Only generated events enter the journal. No API accepts location payloads for disk.
    private val journal = ArrayList<Row>()
    fun elapsed(now: Long) = base + if (paused || ended) 0 else max(0,now-since)
    fun missing(reason: String) { status = reason; gap = true }
    fun age(now: Long) {
        // Real fixes use boot time. Synthetic replay and fixes use active session time.
        val at = if (real) now else elapsed(now)
        if (!paused && !ended && !gap && at-lastTick>20000) missing("信号消失")
    }
    private var delayMax=0L
    private var delayed=0
    // The listener identity fences sessions. A pause seals that subscription.
    // Insertions are permitted anywhere within the open subscription.
    private var firstOpen=0
    private var sealedGaps=0L
    private var sealedCount=0
    private var sealedDistance=0.0
    private var invalidSince=-1L
    var revision=0L; private set
    private var recoveredMs=0L
    private var inserted=0
    fun current(now:Long):Fix? {
        age(now)
        return if(valid()) path.lastOrNull()?.fix else null
    }
    fun live(f: Fix, now: Long, receivedUtc:Long=f.utc) {
        require(real)
        if(paused || ended)return
        receipt(receivedUtc,elapsed(now))
        age(now)
        if(f.tick<since || f.tick<0 || f.tick>now)return reject("対象外時刻",false)
        val delay=now-f.tick
        delayMax=maxOf(delayMax,delay)
        if(delay>5000L)delayed++
        val found=path.binarySearchBy(f.tick, firstOpen){it.fix.tick}
        if(found>=0)return reject(if(path[found].fix==f)"重複" else "同時刻競合",false)
        val i=-found-1
        val append=i==path.size
        val prev=if(i>firstOpen)path[i-1].fix else null
        val next=path.getOrNull(i)?.fix
        fun jump(other:Fix):Boolean {
            val dt=abs(f.tick-other.tick)/1000.0
            return vector(other,f).first>max(15.0,dt*3.5+max(f.accuracy,other.accuracy))
        }
        val error=when {
            f.lat !in -85.05112878..85.05112878 || f.lon !in -180.0..180.0 ||
                !f.accuracy.isFinite() || f.accuracy<=0 || f.alt?.isFinite()==false -> "測位不能"
            f.accuracy>35 -> "精度低下"
            prev!=null && jump(prev) || next!=null && jump(next) -> "位置飛び"
            else -> null
        }
        if(error!=null) {
            val latest=append && f.tick>=invalidSince
            if(latest) invalidSince=f.tick
            return reject(error,latest)
        }
        val before=gapMs(now)
        path.add(i,Sample(f,0,elapsed(f.tick),now,receivedUtc))
        if(!append) {
            revision++;inserted++
            for(j in marks.indices)if(marks[j].index>=i)marks[j]=marks[j].copy(index=marks[j].index+1)
            metres=sealedDistance; gaps=sealedGaps; gapCount=sealedCount
            validAt=base; anchor=null
        }
        // Re-evaluate the open epoch only for backfill. Ordered delivery remains incremental.
        for(j in (if(append)i else firstOpen)..path.lastIndex) {
            val row=path[j]
            val p=row.fix
            val prior=path.getOrNull(j-1)
            val split=j==firstOpen || p.tick-prior!!.fix.tick>7500
            if(split)anchor=p
            val a=checkNotNull(anchor)
            val d=vector(a,p).first
            if(d>=max(4.0,0.85*max(p.accuracy,a.accuracy))) {metres+=d;anchor=p}
            path[j]=row.copy(segment=(prior?.segment?:0)+if(split)1 else 0)
            settle(row.elapsed)
        }
        recoveredMs+=max(0L,before-gapMs(now))
        lastTick=path.last().fix.tick
        if(append && lastTick>invalidSince) {
            gap=false
            status=if(f.accuracy>15)"精度注意" else "測位中"
            age(now)
        }
    }
    private fun accept(f: Fix, t: Long) {
        if (f.lat !in -85.05112878..85.05112878 || f.lon !in -180.0..180.0 ||
            !f.accuracy.isFinite() || f.accuracy<=0) return reject("測位不能")
        if (f.accuracy>35) return reject("精度低下")
        val prev = path.lastOrNull()?.fix
        if (prev!=null && !gap) {
            val dt = (f.tick-prev.tick)/1000.0
            if (dt>7.5) missing("受信間隔超過")
            if (vector(prev,f).first>max(15.0,dt*3.5+max(f.accuracy,prev.accuracy)))
                return reject("位置飛び")
        }
        if (gap) { segment++; anchor=f }
        val a = checkNotNull(anchor)
        val d = vector(a,f).first
        if (d>=max(4.0,0.85*max(f.accuracy,a.accuracy))) { metres+=d; anchor=f }
        lastTick=f.tick
        gap=false
        status=if (f.accuracy>15) "精度注意" else "測位中"
        settle(t)
        path.add(Sample(f,segment,t))
    }
    fun valid() = !gap && !paused && !ended
    private var lastGenerated=-5000L
    // Keep the actual timestamp. Correct only small scheduling drift; no catch-up loop.
    private var nextSlot=0L
    fun nextDelay(now:Long)=(nextSlot-elapsed(now)).coerceIn(1,5000)
    fun sample(now: Long, utc: Long) {
        require(!real)
        if (paused || ended) return
        val t=elapsed(now)
        if (t<nextSlot) return
        applyRow(Row(t,utc,0))
    }
    private fun applyRow(r: Row) {
        if (!real) journal.add(r)
        val t=r.elapsed
        when(r.kind) {
            0 -> {
                require(!real)
                lastGenerated=t
                nextSlot=if(trials==0 || t-nextSlot>1000) t+5000 else nextSlot+5000
                trials++
                val phase=(t/1000%180).toInt()
                if(faults && phase in 30..54) return missing("信号消失")
                val stale=faults && phase in 100..109
                generated++
                genAt?.let { maxGen=maxOf(maxGen,t-it) }
                genAt=t
                receipt(if(stale) r.utc-30000 else r.utc,t)
                if(stale) return reject("古い測位")
                val stationary=faults && phase in 140..159
                val motion=if(faults) t-20000*(t/180000)-(t%180000-140000).coerceIn(0,20000) else t
                val q=motion/160000.0
                // Deterministic loop on the fictitious equatorial grid. No mock device provider.
                val x=190*sin(q)
                val y=145*(1-cos(q))+24*sin(2*q)
                val accuracy=if(faults && phase in 70..84) 75.0 else 6.0
                val jump=faults && phase in 120..124
                if(jump && (gap || path.isEmpty())) return reject("位置飛び")
                accept(Fix(y/111195,(x+if(jump) 800 else 0)/111195,accuracy,780+32*sin(q*1.8),r.utc,t,"simulation"),t)
                if(stationary && !gap) status="静止"
            }
            1 -> { settle(t); missing("一時停止") }
            2 -> { validAt=t; missing("再測位待ち") }
            3 -> if (path.isNotEmpty()) marks.add(Mark("$id-${marks.size+1}",path.lastIndex,t))
            4 -> { settle(t); missing("終了") }
            else -> error("schema")
        }
    }
    fun mark(now: Long, utc: Long) {
        age(now)
        if (valid()) applyRow(Row(elapsed(now),utc,3))
    }
    fun pause(now: Long, utc: Long) {
        if (paused || ended) return
        base=elapsed(now); paused=true; applyRow(Row(base,utc,1))
    }
    fun resume(now: Long, utc: Long) {
        if (!paused || ended) return
        if(real) {
            firstOpen=path.size;sealedGaps=gaps;sealedCount=gapCount;sealedDistance=metres
            invalidSince=-1;anchor=null
        }
        since=now; paused=false; applyRow(Row(base,utc,2))
    }
    fun finish(now: Long, utc: Long) {
        if (ended) return
        base=elapsed(now); ended=true; paused=false; applyRow(Row(base,utc,4))
    }
    fun checkpoint(now: Long): Demo {
        check(!real)
        return Demo(id,elapsed(now),journal.toList(),faults)
    }
    companion object {
        fun restore(d: Demo): Track = Track(false,0,d.id,d.faults).apply {
            d.rows.forEach { applyRow(it) }
            base=d.elapsed
            ended=d.rows.lastOrNull()?.kind==4
            paused=!ended
            missing(if (ended) "終了" else "復元・停止中")
        }
    }
}
data class Demo(val id:String,val elapsed:Long,val rows:List<Row>,val faults:Boolean=false)

// A trial is never reconstructed by Track.restore. Only its encrypted summary survives.
class Trial(val minutes:Int,val strict:Boolean,val wifi:Int=0,val mobile:Int=0) {
    init { require(minutes in setOf(5,10,30,60,180,300) && wifi in 0..2 && mobile in 0..2) }
    private val duration=minutes*60000L
    private var activeAtArm=0L
    private var armed=-1L
    private var start=-1L
    private var origin=0L
    private var changes=0
    private var wakes=0
    val windowStart get()=start
    fun inWindow(t:Track):Int {
        val lower=activeAtArm+(start-armed)
        return if(start<0)0 else t.path.count { it.elapsed>=lower && it.elapsed<lower+duration }
    }
    private var last:Boolean?=null
    private var reason=""
    private var finish=-1L
    private var initial=""
    private var finalInfo=""
    val deadline get()=if(start<0)armed+120000 else start+duration
    val done get()=finish>=0
    fun arm(now:Long,utc:Long,info:String,active:Long) {
        activeAtArm=active
        check(armed<0)
        armed=now;origin=utc;initial=info
        if(!strict)start=now
    }
    fun observe(now:Long,dark:Boolean):Boolean {
        if(done)return true
        if(start<0 && now>=deadline){reason="消灯待ち時間切れ";return true}
        if(start<0 && dark)start=now
        if(last!=null && last!=dark)changes++
        if(last==true && !dark)wakes++
        last=dark
        if(strict && start>=0 && !dark) {
            reason=if(now<deadline)"途中点灯" else "点灯時に期限到達を検出・連続条件不明"
            return true
        }
        return now>=deadline
    }
    fun label(now:Long)=if(start<0)"自動検証・2分以内に消灯" else "自動検証 残り${maxOf(0L,deadline-now)/1000}秒"
    fun close(now:Long,completed:Boolean,info:String,abnormal:Boolean=false) {
        if(done)return
        finish=now;finalInfo=info
        if(abnormal)reason="異常終了" else if(!completed && reason.isEmpty())reason="ユーザーによる中断"
    }
    fun report(t:Track,now:Long,held:Boolean):String {
        check(!t.real && !t.faults)
        val until=if(done)finish else now
        val wanted=duration/5000
        val count=inWindow(t)
        val late=until-deadline
        val failures=listOfNotNull(
            if(held)"保持要求が残存" else null,
            if(t.marks.size!=2)"発見件数" else null,
            if(t.gapMs(until)>0)"欠測あり" else null,
            if(t.segments!=1)"区間数" else null,
            if(count.toLong()!=wanted)"点数不一致" else null)
        val verdict=when {
            !done -> "未確認（記録途中）"
            reason=="異常終了" || reason=="ユーザーによる中断" -> reason
            reason!="" -> "条件不成立・$reason"
            start<0 || late<0 -> "診断不足・開始または終了時刻不明"
            late>1500 -> "不合格・終了遅延"
            failures.isNotEmpty() -> "不合格・"+failures.joinToString("、")
            else -> "合格・観測点・区間・解放条件一致（保存結果は別確認）"
        }
        val state=listOf("未申告","ON","OFF")
        return "【自動検証 ${if(strict)"連続消灯" else "普段使い"} ${minutes}分】$verdict\n"+
            "開始時申告 Wi-Fi ${state[wifi]} / モバイル ${state[mobile]} ・ 消灯条件変化${changes}回 ・ 再点灯${wakes}回 ・ 実測${if(start<0)0 else until-start}ms\n"+
            "開始設定 $initial\n終了設定 ${finalInfo.ifEmpty{"未確定"}}\n"+
            (if(start<0)"測定開始前" else "窓内 $count/$wanted 点（"+String.format(java.util.Locale.ROOT,"%.1f",100.0*count/wanted)+"%）"+
                "・ 予定終了UTC(ms) ${origin+deadline-armed} ・ 終了観測UTC換算 ${if(done)origin+until-armed else "未確定"} ・ 超過${maxOf(late,0)}ms")
    }
}
