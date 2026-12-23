package jp.kinoko.hybrid

import android.Manifest.permission.*
import android.app.*
import android.content.*
import android.graphics.Color
import android.os.*
import android.view.*
import android.webkit.*
import android.widget.*
import java.io.ByteArrayInputStream
import java.security.MessageDigest
import org.json.*

private const val ROOT="https://hybrid.invalid/"
private const val PAGE=ROOT+"index.html"
private const val PICK=8
private const val UNLOCK=9

class Main: Activity() {
    private lateinit var web:WebView
    private lateinit var root:LinearLayout
    private lateinit var bar:LinearLayout
    private lateinit var status:TextView
    private var loaded=false
    private var broken=false
    private var active=false
    private var menu=""
    private var seen:Track?=null
    private var sent=0
    private var pins=0
    private var generation=0
    private var wasStopped=false
    private var review:Track?=null
    private var help=""
    @Volatile private var pack:ByteArray?=null
    private val h=Handler(Looper.getMainLooper())
    private val lock by lazy { getSystemService(KeyguardManager::class.java)!! }
    private val green=Color.rgb(16,79,63)
    private fun dp(d:Int)=(resources.displayMetrics.density*d).toInt()
    override fun onCreate(state:Bundle?) {
        super.onCreate(state)
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        window.setDecorFitsSystemWindows(false)
        root=LinearLayout(this).apply {
            orientation=LinearLayout.VERTICAL
            setBackgroundColor(green)
            importantForAutofill=View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS
            importantForContentCapture=View.IMPORTANT_FOR_CONTENT_CAPTURE_NO_EXCLUDE_DESCENDANTS
            setOnApplyWindowInsetsListener { v,i ->
                val p=i.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
                v.setPadding(p.left,p.top,p.right,p.bottom)
                WindowInsets.CONSUMED
            }
        }
        status=TextView(this).apply {
            textSize=12f; setTextColor(Color.WHITE); gravity=Gravity.CENTER
            setPadding(dp(5),dp(4),dp(5),dp(3))
        }
        bar=LinearLayout(this).apply { setPadding(dp(4),0,dp(4),dp(3)) }
        root.addView(status); root.addView(bar)
        setContentView(root)
        getSystemService(NotificationManager::class.java)!!.createNotificationChannel(
            NotificationChannel(CHANNEL,"探索の記録",NotificationManager.IMPORTANCE_LOW))
        browser()
    }
    private fun browser() {
        loaded=false; sent=0; pins=0; seen=null; generation++
        if(::web.isInitialized && !broken) { root.removeView(web); web.destroy() }
        broken=false
        WebView.setWebContentsDebuggingEnabled(false)
        web=WebView(this).apply {
            isSaveEnabled=false
            isLongClickable=false
            setOnLongClickListener { true }
            settings.apply {
                javaScriptEnabled=true; domStorageEnabled=false; databaseEnabled=false
                allowFileAccess=false; allowContentAccess=false
                allowFileAccessFromFileURLs=false; allowUniversalAccessFromFileURLs=false
                blockNetworkLoads=true; cacheMode=WebSettings.LOAD_NO_CACHE
                mixedContentMode=WebSettings.MIXED_CONTENT_NEVER_ALLOW
                setGeolocationEnabled(false)
                javaScriptCanOpenWindowsAutomatically=false
            }
            CookieManager.getInstance().setAcceptCookie(false)
            webViewClient=object: WebViewClient() {
                override fun shouldOverrideUrlLoading(v:WebView,r:WebResourceRequest)=true
                override fun shouldInterceptRequest(v:WebView,r:WebResourceRequest):WebResourceResponse {
                    val url=r.url.toString()
                    val local=pack
                    val response=when {
                        r.method!="GET" -> null
                        url==PAGE && r.isForMainFrame -> WebResourceResponse("text/html","UTF-8",assets.open("index.html"))
                        url in listOf(ROOT+"map.js",ROOT+"panel.js") && !r.isForMainFrame ->
                            WebResourceResponse("application/javascript","UTF-8",assets.open(url.substringAfterLast('/')))
                        url==ROOT+"area.kmap" && local!=null && !r.isForMainFrame ->
                            WebResourceResponse("application/octet-stream",null,ByteArrayInputStream(local))
                        else -> null
                    } ?: return WebResourceResponse("text/plain","UTF-8",403,"Blocked",emptyMap(),ByteArrayInputStream(byteArrayOf()))
                    response.responseHeaders=mapOf("Cache-Control" to "no-store","X-Content-Type-Options" to "nosniff")
                    return response
                }
                override fun onPageFinished(v:WebView,url:String) {
                    if(v===web && url==PAGE && v.url==PAGE) {
                        loaded=true; sent=0; pins=0; seen=null
                        if(pack!=null) v.evaluateJavascript("loadArea()",null)
                        render()
                    }
                }
                override fun onRenderProcessGone(v:WebView,detail:RenderProcessGoneDetail):Boolean {
                    if(v===web && !isDestroyed) {
                        loaded=false; broken=true
                        root.removeView(v)
                        v.destroy()
                        help="表示が停止。メニューから再読込"
                    }
                    return true
                }
            }
        }
        root.addView(web,0,LinearLayout.LayoutParams(-1,0,1f))
        web.loadUrl(PAGE)
    }
    private val refresh=object:Runnable {
        override fun run() { render(); h.postDelayed(this,1000) }
    }
    override fun onResume() {
        super.onResume()
        wasStopped=false; Session.visible=true; active=true
        Session.current?.visibility(true,tick())
        if(!broken) web.onResume()
        h.post(refresh)
    }
    override fun onPause() {
        active=false; Session.visible=false
        Session.current?.visibility(false,tick())
        h.removeCallbacksAndMessages(null)
        // Drop the view copy, including real tracks, before leaving the visible activity.
        blank()
        if(!broken) web.onPause()
        super.onPause()
    }
    override fun onStop() {
        super.onStop()
        wasStopped=true
        if(review!=null) { review=null; help=""; blank() }
    }
    private fun blank() {
        if(loaded) web.evaluateJavascript("resetView()",null)
        seen=null; sent=0; pins=0
    }
    override fun onDestroy() {
        h.removeCallbacksAndMessages(null)
        if(!broken) { root.removeView(web); web.destroy() }; super.onDestroy()
    }
    private fun action(label:String,op:()->Unit) {
        val b=Button(this).apply {
            text=label; textSize=13f; isAllCaps=false; setPadding(0,0,0,0)
            setTextColor(green)
            setOnClickListener { help=""; op(); render() }
        }
        bar.addView(b,LinearLayout.LayoutParams(0,dp(51),1f))
    }
    private fun confirm(label:String,text:String,op:()->Unit) {
        AlertDialog.Builder(this).setTitle(label).setMessage(text)
            .setNegativeButton("戻る",null).setPositiveButton(label){_,_->op();render()}.show()
    }
    private fun time(ms:Long?)=ms?.let { java.text.SimpleDateFormat("HH:mm:ss",java.util.Locale.JAPAN).format(java.util.Date(it)) } ?: "—"
    private fun diagnostics() {
        val t=Session.current?:review
        val msg=buildString {
            appendLine("記録サービス　"+if(Session.service!=null) "稼働中" else "停止")
            if(t!=null) {
                val f=t.path.lastOrNull()?.fix
                appendLine("受信 ${t.received}　有効 ${t.path.size}　除外 ${t.rejected}")
                appendLine("最終受信点の測位 ${time(t.lastReceived)}")
                appendLine("最終有効 ${time(f?.utc)}　経過 ${t.ageMs(tick())?.div(1000) ?: "—"}秒")
                appendLine("有効点の精度 ±${f?.accuracy?.toInt() ?: "—"} m ・ ${t.status}")
                appendLine("累積 ${t.metres.toInt()} m　${t.segments}区間　発見 ${t.marks.size}件")
                appendLine(t.lastHidden)
                if(t.faults) appendLine(t.scenario(tick()))
            }
        }
        AlertDialog.Builder(this).setTitle("診断 ・ 開いた時点").setMessage(msg).setPositiveButton("閉じる",null).show()
    }
    private fun options() {
        val titles=arrayOf("地図を開く（試験用 .kmap）","地図を外す","画面を再読込","合成記録を消去","記録の診断","閉じる")
        AlertDialog.Builder(this).setItems(titles){_,n-> when(n) {
            4 -> diagnostics()
            0 -> runCatching { startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*")
                .addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_LOCAL_ONLY,true),PICK) }
                .onFailure { help="ファイル選択不可" }
            1 -> { pack=null; browser() }
            2 -> browser()
            3 -> if (Session.current==null && !Session.busy && Session.writes==0 && Session.pending==null)
                confirm("消去","合成記録2世代と鍵を削除します。復元できません。") {
                    if(Session.current==null && Session.pending==null && Session.writes==0 && !Session.busy) {
                        review=null; blank()
                        Session.message=if(runCatching { Vault.clear(this) }.isSuccess) "消去しました" else "消去失敗"
                    }
                } else help="探索・保存の完了を待ってください"
        } }.show()
    }
    private fun start(real:Boolean,t:Track?=null,faults:Boolean=false) {
        if(!active || Session.busy || Session.pending!=null || Session.current!=null || Session.writes>0) return
        if(!real && !lock.isDeviceSecure) { help="合成保存には端末の画面ロック設定が必要"; return }
        if(!real && t==null && Vault.exists(this)) { help="合成記録あり。復元またはメニューで消去";return }
        val missing=mutableListOf<String>()
        if(!allowed(ACCESS_COARSE_LOCATION) || real && !allowed(ACCESS_FINE_LOCATION)) {
            missing+=ACCESS_COARSE_LOCATION
            if(real) missing+=ACCESS_FINE_LOCATION
        }
        if(Build.VERSION.SDK_INT>=33 && !allowed(POST_NOTIFICATIONS)) missing+=POST_NOTIFICATIONS
        if(missing.isNotEmpty()) { requestPermissions(missing.toTypedArray(),3);return }
        if(!ready(real)) { help="位置情報と通知をONにしてください";return }
        review=null
        help=""
        Session.pending=t?:Track(real,tick(),faults=faults)
        runCatching { startForegroundService(Intent(this,Recorder::class.java).setAction("begin")) }
            .onFailure { Session.pending=null; help="サービス開始不可" }
    }
    override fun onRequestPermissionsResult(code:Int,ps:Array<out String>,grants:IntArray) {
        super.onRequestPermissionsResult(code,ps,grants)
        help=if(grants.isNotEmpty() && grants.all { it==0 }) "許可を確認。もう一度開始してください" else "許可不足・開始していません"
    }
    private fun recover() {
        if(!Vault.exists(this)) { help="保存済みの合成記録なし"; return }
        val intent=lock.createConfirmDeviceCredentialIntent("合成記録を開く","端末のロックを解除してください")
        if(intent==null) help="端末認証不可" else startActivityForResult(intent,UNLOCK)
    }
    override fun onActivityResult(code:Int,result:Int,data:Intent?) {
        super.onActivityResult(code,result,data)
        if(result!=RESULT_OK || Session.busy) return
        val c=applicationContext
        if(code==UNLOCK && Session.current==null && Session.writes==0) {
            wasStopped=false
            Session.busy=true
            Session.worker.execute {
                val value=runCatching { Vault.restore(c) }.getOrNull()
                Session.ui.post {
                    Session.busy=false
                    if(!isDestroyed && !isFinishing && !lock.isDeviceLocked && Session.current==null && !wasStopped) {
                        review=value?.first
                        help=when {
                            value==null -> "認証または復元失敗・元データを保持"
                            value.second -> "一方が破損・正常な世代を表示"
                            else -> "合成記録・自動再開なし"
                        }
                        render()
                    }
                }
            }
        } else if(code==PICK) {
            val uri=data?.data?:return
            if(uri.scheme!="content") return
            help="地図を確認中"
            Session.worker.execute {
                val bytes=runCatching {
                    val buffer=java.io.ByteArrayOutputStream()
                    c.contentResolver.openInputStream(uri)!!.use { input ->
                        val buf=ByteArray(32768)
                        while(true) {
                            val n=input.read(buf)
                            if(n<=0) break
                            require(buffer.size()+n<=5000000)
                            buffer.write(buf,0,n)
                        }
                    }
                    buffer.toByteArray().also {
                        val hash=MessageDigest.getInstance("SHA-256").digest(it).joinToString("") { b->"%02x".format(b) }
                        require(hash in listOf("60c6a2a639bbe99af0d2fe4ddad4e8b74bb2740b80f01ced2a93bc67c744b01d",
                            "c622b3afa28524bcd8de558cb3333a13bf7afe4b078d9de88695f69d261a31d9"))
                    }
                }.getOrNull()
                Session.ui.post {
                    if(!isDestroyed) {
                        if(bytes==null) help="未対応・破損した地図" else {
                            pack=bytes; help=""
                            if(loaded) web.evaluateJavascript("loadArea()",null)
                        }
                    }
                }
            }
        }
    }
    private fun render() {
        if(!active) return
        val t=Session.current?:review
        status.text=help.ifEmpty { if(Session.busy || Session.writes>0) "処理中…" else Session.message.ifEmpty { "オフライン試験用　実GPSは保存されません" } }
        val mode=when {
            Session.busy || Session.pending!=null || t==null && Session.writes>0 -> "wait"
            t==null -> "idle"
            review!=null -> if(t.ended) "history" else "review"
            t.paused -> "paused"
            else -> "run"
        }
        if(menu!=mode) {
            menu=mode; bar.removeAllViews()
            when(mode) {
                "idle" -> {
                    action("合成開始") { confirm("開始","位置情報サービスの試験です。位置情報をONにし、概算位置と通知を許可してください。端末のGPSは読みません。") { start(false) } }
                    action("異常試験") { confirm("異常試験","3分周期で信号消失・精度低下・古い測位・位置飛び・静止を試します。") { start(false,faults=true) } }
                    action("実GPS") { confirm("実測開始","正確な位置と通知の許可が必要です。画面を消しても測位を試みます。記録は終了・プロセス停止で消えます。") { start(true) } }
                    action("復元") { recover() }
                }
                "run","paused" -> {
                    if(mode=="run") action("＋発見") { if(Session.current?.valid()==true) Session.service?.command("mark") else help="測位を待ってください" }
                    action(if(mode=="run") "一時停止" else "再開") { Session.service?.command(if(mode=="run") "pause" else "resume") }
                    action("終了") { confirm("終了","探索を終了します。実GPSの経路は消えます。") { Session.service?.command("end") } }
                }
                "review","history" -> {
                    if(mode=="review") {
                        action("再開") { review?.let { start(false,it) } }
                        action("終了") {
                            confirm("終了","測位せずに復元分を確定します。") {
                                review?.let { it.finish(tick(),utc()); Session.save(this,it) }
                                review=null; blank()
                            }
                        }
                    }
                    action("閉じる") { review=null; blank() }
                }
            }
            action("メニュー") { options() }
        }
        if(!loaded || web.url!=PAGE) return
        if(t==null) { if(seen!=null) blank(); return }
        if(seen!==t) { blank(); seen=t }
        val p=t.path
        val data=JSONObject().put("v",1).put("real",t.real).put("mode",mode)
            .put("ms",t.elapsed(tick())).put("status",t.status).put("valid",t.valid())
            .put("faults",t.faults).put("next",t.scenario(tick())).put("accepted",p.size)
            .put("segments",t.segments).put("distance",t.metres).put("from",sent)
        if(p.isNotEmpty()) {
            val (d,deg)=vector(p.last().fix,p.first().fix)
            data.put("home",d).put("angle",deg)
        }
        val points=JSONArray()
        val stop=minOf(sent+300,p.size)
        for(i in sent until stop) {
            val s=p[i]; val f=s.fix
            points.put(JSONArray().put(f.lat).put(f.lon).put(f.accuracy).put(f.alt?:JSONObject.NULL)
                .put(f.utc).put(s.segment).put(s.elapsed))
        }
        sent=stop
        val marks=JSONArray()
        while(pins<t.marks.size && t.marks[pins].index<sent) marks.put(t.marks[pins++].index)
        data.put("points",points).put("marks",marks).put("more",sent<p.size)
        val epoch=generation
        web.evaluateJavascript("receive($data)") {
            if(epoch==generation && seen===t && it!="true") { sent=0; pins=0 }
            if(epoch==generation && seen===t && sent<p.size && active) h.post { render() }
        }
    }
}
