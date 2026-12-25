package jp.kinoko.hybrid

import android.Manifest.permission.*
import android.app.ActivityManager
import android.content.Context
import android.os.Build
import android.os.PowerManager

private fun flag(check:()->Boolean)=runCatching { if(check()) "はい" else "いいえ" }
    .getOrDefault("不明（OS応答なし）")

fun Context.powerFlags():String {
    val p=getSystemService(PowerManager::class.java)
    return "電池最適化の除外 "+flag{ p!!.isIgnoringBatteryOptimizations(packageName) }+
        "（いいえ＝適用）\nDoze "+flag{ p!!.isDeviceIdleMode }+
        " ・ 省電力 "+flag{ p!!.isPowerSaveMode }+
        "\n背景制限 "+flag{ getSystemService(ActivityManager::class.java)!!.isBackgroundRestricted }
}

fun Context.environmentReport()=buildString {
    appendLine("Android ${Build.VERSION.RELEASE} / API ${Build.VERSION.SDK_INT}")
    appendLine("${Build.MANUFACTURER} ${Build.MODEL}")
    appendLine(powerFlags())
    appendLine("通知・記録チャンネル有効 "+flag{noticeOK()})
    appendLine("通知権限 "+if(Build.VERSION.SDK_INT>=33)flag{allowed(POST_NOTIFICATIONS)} else "個別要求なし")
    appendLine("実GPS用　概算 "+flag{allowed(ACCESS_COARSE_LOCATION)}+" ・ 正確 "+flag{allowed(ACCESS_FINE_LOCATION)})
    appendLine("FGS稼働 "+flag{Session.service!=null}+" ・ ロック取得中 "+flag{Session.service?.lease?.held==true})
    append("ColorOS独自設定は標準APIで判別不可。除外や取得中でも連続動作の保証はありません。")
}
