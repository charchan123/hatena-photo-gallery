package jp.kinoko.hybrid

import java.io.*
import java.text.SimpleDateFormat
import java.util.*

fun stamp(ms:Long)=if(ms>0)SimpleDateFormat("MM-dd HH:mm:ss",Locale.JAPAN).format(Date(ms)) else "不明"

// Only produced from the synthetic service. No locations, raw OS messages or user input.
data class Checkpoint(val run:String,val start:Long,val observed:Long,val state:String,val body:String) {
    fun bytes(id:String,revision:Long,saved:Long):ByteArray {
        require(body.toByteArray().size<=16384)
        val buf=ByteArrayOutputStream()
        DataOutputStream(buf).use {
            it.writeUTF(id);it.writeLong(revision);it.writeLong(saved)
            it.writeUTF(run);it.writeLong(start);it.writeLong(observed);it.writeUTF(state);it.writeUTF(body)
        }
        return buf.toByteArray().also { require(it.size<=24576) }
    }
    companion object {
        const val LIFE=7*86400000L
        fun decode(bytes:ByteArray,id:String,revision:Long,now:Long):Pair<Checkpoint,Long> {
            require(bytes.size<=24576)
            val input=DataInputStream(bytes.inputStream())
            check(input.readUTF()==id && input.readLong()==revision)
            val saved=input.readLong()
            check(saved>0 && saved<=now && now-saved<LIFE)
            val c=Checkpoint(input.readUTF(),input.readLong(),input.readLong(),input.readUTF(),input.readUTF())
            check(input.read()==-1)
            return c to saved
        }
    }
}
data class ExitFact(val run:String,val at:Long,val reason:Int,val status:Int,val importance:Int,val pss:Long,val rss:Long)

fun exitReport(c:Checkpoint,saved:Long,boot:Long,same:Boolean,rows:List<ExitFact>?):String {
    if(c.state=="終了" || c.state=="サービス停止")return "終了操作またはサービス停止を保存。後続のプロセス終了とは分離"
    if(same)return "同一プロセス内。終了履歴を参照せず"
    val prefix="保存時とは別プロセス。最終観測以降の記録・欠測は不明。"
    if(rows==null)return prefix+"OS履歴を取得不可"
    val match=rows.singleOrNull { it.run==c.run && c.run.isNotBlank() &&
        c.start<=c.observed && c.observed<=saved && it.at in saved..boot }
        ?:return prefix+"終了理由不明（対応履歴なし・複数・時計変更等）"
    val reason=when(match.reason) {
        1->"自己終了";2->"OSシグナル（詳細不明）";3->"低メモリ"
        4->"クラッシュ";5->"ネイティブクラッシュ";6->"ANR";7->"初期化失敗"
        8->"権限変更";9->"資源超過";10->"利用者操作等（強制停止・更新等を区別不可）"
        11->"ユーザー停止";12->"依存先終了";14->"フリーザー";15->"パッケージ変更";16->"アプリ更新"
        else->"その他・不明"
    }
    fun mem(v:Long)=if(v>0)"${v}KB" else "不明"
    return prefix+"\nOS終了情報 ${stamp(match.at)} $reason (${match.reason})\n"+
        "status ${match.status} 重要度 ${match.importance} 最終標本 PSS ${mem(match.pss)} RSS ${mem(match.rss)}"
}
