package jp.kinoko.hybrid

import android.app.ActivityManager
import android.content.Context
import java.util.UUID

object ExitHistory {
    // Random process-scoped value, not a device identifier. Never put location or timestamps in OS metadata.
    private val process=UUID.randomUUID().toString()
    val boot=utc()-(tick()-android.os.Process.getStartElapsedRealtime()).coerceAtLeast(0)
    var current="";private set
    fun begin(c:Context) {
        current=process+"/"+UUID.randomUUID()
        runCatching { c.getSystemService(ActivityManager::class.java)!!.setProcessStateSummary(current.toByteArray()) }
    }
    fun close(c:Context) {
        current=""
        runCatching { c.getSystemService(ActivityManager::class.java)!!.setProcessStateSummary(null) }
    }
    fun explain(c:Context,n:Checkpoint,saved:Long):String {
        val same=n.run.startsWith(process+"/")
        val rows=if(same)emptyList() else runCatching {
            c.getSystemService(ActivityManager::class.java)!!.getHistoricalProcessExitReasons(null,0,16)
                .filter { it.processName==c.packageName && it.processStateSummary?.contentEquals(n.run.toByteArray())==true }
                .map { ExitFact(n.run,it.timestamp,it.reason,it.status,it.importance,it.pss,it.rss) }
        }.getOrNull()
        val verdict=when {
            n.state=="終了" -> ""
            n.state=="サービス停止" -> "異常終了・サービス停止\n"
            n.state=="探索中" && !same && rows?.any{it.run==n.run}==true -> "異常終了・途中の保存分（終了主体は履歴を参照）\n"
            else -> "診断不足・完走未確認\n"
        }
        return verdict+"保存診断 ・ ${n.state}\n合成開始 ${stamp(n.start)} ・ 観測 ${stamp(n.observed)}\n"+
            "探索保存成功 ${stamp(saved)} ・ 現プロセス起動推定 ${stamp(boot)}\n"+
            exitReport(n,saved,boot,same,rows)+"\n"+n.body
    }
}
