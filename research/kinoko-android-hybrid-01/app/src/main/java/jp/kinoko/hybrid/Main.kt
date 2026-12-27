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
    private var acknowledged:Int?=null
    private var sent=0
    private var pins=0
    private var generation=0
    private var wasStopped=false
    private var review:Track?=null
    private var help=""
    private data class Request(val real:Boolean,val faults:Boolean,val at:Long,val trial:Trial?=null)
    private var requesting:Request?=null
    private var permitted:Request?=null
    private var archive=false
    private var foregroundEpoch=0
    @Volatile private var pack:ByteArray?=null
    private val h=Handler(Looper.getMainLooper())
    private val lock by lazy { getSystemService(KeyguardManager::class.java)!! }
    private val green=Color.rgb(16,79,63)
    private fun dp(d:Int)=(resources.displayMetrics.density*d).toInt()
    override fun onCreate(state:Bundle?) {
        super.onCreate(state)
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        val app=applicationContext
        Session.worker.execute { runCatching { Store.expire(app.noBackupFilesDir,utc()) } }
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
            NotificationChannel(CHANNEL,"探索の記録",NotificationManager.IMPORTANCE_LOW).apply { setSound(null,null) })
        getSystemService(NotificationManager::class.java)!!.createNotificationChannel(
            NotificationChannel(EVENTS,"開始・終了・警告",NotificationManager.IMPORTANCE_DEFAULT))
        browser()
    }
    private fun browser() {
        loaded=false; sent=0; acknowledged=null; pins=0; seen=null; generation++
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
                        loaded=true; sent=0; acknowledged=null; pins=0; seen=null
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
        Session.service?.event("表示")
        if(!broken) web.onResume()
        archive=Vault.exists(this)
        if(archive && Session.runs==0 && review==null && help.isEmpty() && Session.message.isEmpty())
            help="合成保存あり。前回中断の可能性があります。「復元」で確認。最終保存後は失われた可能性があります"
        h.post(refresh)
        continueStart()
    }
    override fun onPause() {
        foregroundEpoch++; active=false; Session.visible=false
        Session.current?.visibility(false,tick())
        Session.service?.event("非表示")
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
    private var revision=-1L
    private fun blank() {
        if(loaded) web.evaluateJavascript("resetView()",null)
        generation++; seen=null; sent=0; acknowledged=null; pins=0
    }
    override fun onDestroy() {
        h.removeCallbacksAndMessages(null)
        if(!broken) { root.removeView(web); web.destroy() }; super.onDestroy()
    }
    private fun action(label:String,op:()->Unit) {
        val b=Button(this).apply {
            text=label; textSize=13f; setAutoSizeTextTypeUniformWithConfiguration(10,15,1,android.util.TypedValue.COMPLEX_UNIT_SP); isAllCaps=false; setPadding(0,0,0,0)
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
    private fun saving():String=when {
        Session.current?.real==true -> "実GPS ・ 保存なし"
        Session.busy -> "処理中…"
        Session.writes>0 -> "合成を暗号化保存中…"
        Session.saveFailed -> "保存失敗 ・ 空き容量と端末ロックを確認"
        Session.current!=null -> "自動保存 約15秒ごと ・ 最終成功 ${time(Session.savedAt)}（${Session.savedPoints}点）"
        review!=null -> "認証済み ・ 復元 ${review?.path?.size}点"
        archive -> "合成記録あり ・ 復元で認証して確認"
        else -> "通常合成を選択 ・ 位置の許可は不要"
    }
    private fun diagnostics() {
        val t=Session.current?:review
        val now=tick()
        val svc=Session.service
        val msg=buildString {
            appendLine("Hybrid Lab 3 ・ "+when {
                t==null -> "待機"
                t.real -> "実GPS"
                t.faults -> "異常試験"
                else -> "通常合成"
            })
            appendLine(environmentReport().lines().filterIndexed { i,_-> i!=1 }.joinToString("\n"))
            appendLine("FGS "+(if(svc!=null)"稼働中" else "停止")+" ・ プロセス内開始 ${Session.runs}回")
            appendLine(Session.lifecycle+" ・ 自動再開なし")
            appendLine("現プロセス起動推定 "+stamp(ExitHistory.boot))
            appendLine(svc?.report(now) ?: if(review!=null)"復元表示・現在は測位なし" else Session.lastPower)
            if(t!=null) {
                append(t.summary(now))
                appendLine("累積 ${t.metres.toInt()}m ・ 発見 ${t.marks.size}件 ・ ${t.status}")
                val f=t.path.lastOrNull()?.fix
                appendLine("最終受信点 ${time(t.lastReceived)} ・ 有効 ${time(f?.utc)}")
                appendLine("有効点の経過 ${t.ageMs(now)?.div(1000) ?: "—"}秒 ・ ±${f?.accuracy?.toInt() ?: "—"}m")
                val ack=acknowledged.takeIf { seen===t && loaded }
                appendLine("Web受領 ${ack?:"未確認"} ・ ネイティブとの差 ${ack?.let {t.path.size-it} ?: "—"}")
            }
            if(t?.real==false && svc!=null) {
                appendLine("診断保存 "+when { Session.noteFailed->"未確定・失敗";Session.successes==0->"準備中";else->"成功" })
                appendLine("保存 成功${Session.successes} 失敗${Session.failures} 処理中${Session.writes}")
                appendLine("最終成功 ${time(Session.savedAt)} ・ ${Session.savedPoints}点 ・ 最大待ち込み ${Session.maxSave}ms")
            }
            if(t!=null && !t.real && review===t && t.recoveredReport==null)appendLine("診断不足・復元記録に診断なし")
            if(t!=null && !t.real)t.recoveredReport?.let { appendLine("\n【認証復元分・現在とは別集計】");append(it) }
        }
        val box=AlertDialog.Builder(this).setTitle("記録の診断 ・ 開いた時点")
            .setMessage(msg).setPositiveButton("閉じる",null)
        if(t!=null && !t.real)box.setNeutralButton("合成診断をコピー"){_,_->
            if(active && !lock.isDeviceLocked && (Session.current===t || review===t))
                runCatching {
                    getSystemService(ClipboardManager::class.java)!!.setPrimaryClip(
                        ClipData.newPlainText("合成試験",msg))
                }.onFailure { help="コピーできませんでした" }
        }
        box.create().apply { window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE); show() }
    }
    private fun backgroundInfo() {
        AlertDialog.Builder(this).setTitle("バックグラウンド動作診断")
            .setMessage(environmentReport()).setPositiveButton("閉じる",null)
            .setNeutralButton("電池最適化の一覧"){_,_->
                val settings=Intent(android.provider.Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS)
                runCatching { this@Main.startActivity(settings) }.onFailure {
                    help="一覧を開けません。アプリ情報のバッテリー欄を確認してください"
                    render()
                }
            }.create().apply { window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE); show() }
    }
    private fun automatic() {
        val box=LinearLayout(this).apply { orientation=LinearLayout.VERTICAL; setPadding(dp(20),dp(8),dp(20),0) }
        fun choice(title:String,items:List<String>):Spinner {
            box.addView(TextView(this).apply { text=title })
            return Spinner(this).apply {
                adapter=ArrayAdapter(this@Main,android.R.layout.simple_spinner_dropdown_item,items)
                box.addView(this)
            }
        }
        val times=listOf(5,10,30,60,180,300)
        val duration=choice("時間",times.map{"$it 分"})
        val condition=choice("条件",listOf("普段使い・今から","連続消灯・消灯から"))
        val options=listOf("未申告","ON","OFF")
        val wifi=choice("Wi-Fi（任意）",options)
        val data=choice("モバイル通信（任意）",options)
        box.addView(TextView(this).apply { text="合成のみ。通信は普段のままでOK。通知を許可し、開始表示後、連続消灯は2分以内に消灯。途中点灯で中断。発見2件を自動登録。電池消費に注意。終了後は復元 → メニュー → 記録の診断。" })
        AlertDialog.Builder(this).setTitle("自動検証").setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("開始"){_,_->
                start(false,trial=Trial(times[duration.selectedItemPosition],condition.selectedItemPosition==1,
                    wifi.selectedItemPosition,data.selectedItemPosition))
            }.setNegativeButton("戻る",null).create().apply { window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE);show() }
    }
    private var lastTap=-1000L
    private fun discoveries() {
        val t=Session.current?:review?:return
        if(t.marks.isEmpty()){help="発見はまだありません";return}
        val items=t.marks.mapIndexed { n,m ->
            val p=t.path[m.index]
            "#${n+1}　${m.elapsed/60000}分${m.elapsed/1000%60}秒　区間${p.segment}　${p.fix.alt?.toInt()?:"—"} m"
        }.toTypedArray()
        AlertDialog.Builder(this).setTitle("発見一覧").setItems(items){_,i->
            val m=t.marks[i]
            if(active && (Session.current===t || review===t)){
                val p=t.path[m.index]
                AlertDialog.Builder(this).setTitle("発見 #${i+1}").setMessage(items[i]+"\n測位点 ${m.index+1} ・ ±${p.fix.accuracy.toInt()} m").setPositiveButton("閉じる",null).show()
            }
        }.show()
    }
    private fun options() {
        val titles=arrayOf("地図を開く（試験用 .kmap）","地図を外す","画面を再読込","合成記録を消去","記録の診断","バックグラウンド動作診断","発見一覧","閉じる")
        AlertDialog.Builder(this).setItems(titles){_,n-> when(n) {
            4 -> diagnostics()
            5 -> backgroundInfo()
            6 -> discoveries()
            0 -> runCatching { startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*")
                .addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_LOCAL_ONLY,true),PICK) }
                .onFailure { help="ファイル選択不可" }
            1 -> { pack=null; browser() }
            2 -> browser()
            3 -> erase()
        }; render() }.show()
    }
    private fun erase() {
        if(Session.current!=null || Session.busy || Session.pending!=null || Session.writes>0) {
            help="探索・保存の完了を待ってください";return
        }
        if(!Vault.exists(this)) { help="保存済みの合成記録なし";return }
        confirm("消去","Lab 3の合成記録1件（経路・発見・前世代）と復号鍵を削除します。元に戻せません。新規探索は消去後に選んでください。") {
            if(Session.current==null && Session.pending==null && Session.writes==0 && !Session.busy) {
                review=null; blank(); Session.busy=true
                val c=applicationContext
                Session.worker.execute {
                    val ok=runCatching { Vault.clear(c) }.isSuccess
                    Session.ui.post {
                        Session.busy=false; Session.resetSave()
                        Session.message=if(ok) "消去しました。通常合成または異常試験を選択" else "消去失敗。残存データを確認"
                        if(!isDestroyed) render()
                    }
                }
            }
        }
    }
    private fun start(real:Boolean,t:Track?=null,faults:Boolean=false,ask:Boolean=true,trial:Trial?=null) {
        if(!active || Session.busy || Session.pending!=null || Session.current!=null || Session.writes>0) {
            help="探索中または処理中。先に終了または完了を確認"; return
        }
        if(!real && t==null && Vault.exists(this)) { help="復元で確認後、新規には「消去」が必要です";return }
        if(!real && !lock.isDeviceSecure) { help="端末設定でPINなどの画面ロックを設定してください"; return }
        val missing=mutableListOf<String>()
        if(real && (!allowed(ACCESS_COARSE_LOCATION) || !allowed(ACCESS_FINE_LOCATION))) {
            missing+=ACCESS_COARSE_LOCATION; missing+=ACCESS_FINE_LOCATION
        }
        if(Build.VERSION.SDK_INT>=33 && !allowed(POST_NOTIFICATIONS)) missing+=POST_NOTIFICATIONS
        if(missing.isNotEmpty() && ask && t==null) {
            requesting=Request(real,faults,tick(),trial)
            runCatching { requestPermissions(missing.toTypedArray(),3) }
                .onFailure { requesting=null; help="権限画面を開けません。アプリ設定を確認" }
            return
        }
        problem(real)?.let { help=it;return }
        val epoch=foregroundEpoch
        fun begin() {
            if(!active || isDestroyed || epoch!=foregroundEpoch || Session.current!=null || Session.pending!=null || lock.isDeviceLocked) {
                Session.message="開始を取り消しました。画面を開いて再操作してください";return
            }
            problem(real)?.let { help=it;return }
            review=null; help=""; Session.message=""
            if(!real) Session.resetSave()
            Session.pending=t?:Track(real,tick(),faults=faults).apply { if(trial!=null)this.trial=trial }
            runCatching { startForegroundService(Intent(this,Recorder::class.java).setAction("begin")) }
                .onFailure { Session.pending=null; help="記録サービス開始失敗。アプリを開き直してください" }
        }
        if(real || t!=null) return begin()
        Session.busy=true
        val c=applicationContext
        Session.worker.execute {
            val ok=runCatching { Vault.prepare(c) }.isSuccess
            Session.ui.post {
                Session.busy=false
                if(ok) begin() else Session.message="暗号化の初期化失敗。画面ロックと空き容量を確認"
                if(!isDestroyed) render()
            }
        }
    }
    private fun continueStart() {
        if(!active)return
        val r=permitted ?: return
        permitted=null
        if(tick()-r.at !in 0..60000 || lock.isDeviceLocked) { help="許可後の時間切れ。もう一度開始してください"; return }
        start(r.real,faults=r.faults,ask=false,trial=r.trial)
    }
    override fun onRequestPermissionsResult(code:Int,ps:Array<out String>,grants:IntArray) {
        super.onRequestPermissionsResult(code,ps,grants)
        if(code!=3)return
        val r=requesting ?: return
        requesting=null
        if(grants.isEmpty() || grants.any { it!=0 }) {
            help=problem(r.real) ?: "許可が取り消されました。開始していません";return
        }
        permitted=r
        continueStart()
    }
    private fun recover() {
        if(!Vault.exists(this)) { help="保存済みの合成記録なし"; return }
        val intent=lock.createConfirmDeviceCredentialIntent("合成記録を開く","端末のロックを解除してください")
        if(intent==null) help="端末認証不可" else runCatching { startActivityForResult(intent,UNLOCK) }.onFailure { help="端末認証画面を開けません" }
    }
    override fun onActivityResult(code:Int,result:Int,data:Intent?) {
        super.onActivityResult(code,result,data)
        if(code==UNLOCK && result!=RESULT_OK) help="認証中止・未完了。記録は保持しています"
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
                            value==null -> "復元不可。認証期限・鍵の失効・破損の可能性。消去せず再認証"
                            value.second -> "一方が破損・正常な世代を表示"
                            value.first.ended -> "終了済みの合成記録 ・ メニューで診断確認"
                            else -> "中断記録を復元 ・ 停止中。メニューで診断確認。最終保存後は不明"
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
    private fun realStart() {
        confirm("実測開始","屋外試験専用。正確な位置と通知が必要です。画面消灯中も測位を試みます。終了・プロセス停止で実測は消えます。") { start(true) }
    }
    private fun render() {
        if(!active) return
        val t=Session.current?:review
        if(t==null && !Session.busy && Session.writes==0) archive=Vault.exists(this)
        val note=help.ifEmpty { if(t==null) Session.message else "" }
        val label=listOf(note,t?.trial?.label(tick())?:"",saving()).filter { it.isNotEmpty() }.joinToString("／")
        if(status.text!=label) status.text=label
        val mode=when {
            Session.busy || Session.pending!=null || t==null && Session.writes>0 -> "wait"
            t==null -> if(archive) "saved" else "idle"
            review!=null -> if(t.ended) "history" else "review"
            t.paused -> "paused"
            else -> "run"
        }
        if(menu!=mode) {
            menu=mode; bar.removeAllViews()
            when(mode) {
                "saved" -> {
                    action("復元") { recover() }
                    action("新規") { confirm("消去へ","保存枠は1件です。先に復元で内容を確認できます。新規の合成探索には次の画面で消去が必要です。") { erase() } }
                    action("消去") { erase() }
                    action("実GPS") { realStart() }
                }
                "idle" -> {
                    action("自動検証") { automatic() }
                    action("通常合成") { confirm("開始","架空の森で約5秒ごとに合成。試験地図は隠れます。通知を許可してください。端末のGPSは使いません。消灯中はCPUを保持し電池を消費します。約15秒ごとに自動保存します。") { start(false) } }
                    action("異常試験") { confirm("異常試験","3分周期で信号消失・精度低下・古い測位・位置飛び・静止を試します。消灯中はCPUを保持します。") { start(false,faults=true) } }
                    action("実GPS") { realStart() }
                }
                "run","paused" -> {
                    if(mode=="run" && t?.trial==null) action("＋発見") {
                        val run=Session.current?:return@action
                        val now=tick()
                        if(now-lastTap<750)return@action
                        lastTap=now
                        val point=run.current(now)
                        if(point==null)help="登録不可 ・ ${run.status}。次の有効点を待ってください"
                        else if(run.marks.lastOrNull()?.index==run.path.lastIndex)
                            confirm("同じ場所に追加","別の発見として登録しますか？") {
                                if(Session.current===run && run.current(tick())===point)Session.service?.command("mark")
                                else help="測位点が変わりました。位置を確認して再度登録してください"
                            }
                        else Session.service?.command("mark")
                    }
                    if(t?.trial==null) action(if(mode=="run") "一時停止" else "再開") { Session.service?.command(if(mode=="run") "pause" else "resume") }
                    action("終了") { confirm("終了","探索を終了します。実GPSの経路は消えます。") { Session.service?.command("end") } }
                }
                "review","history" -> {
                    if(mode=="review") {
                        action("再開") { review?.let { start(false,it) } }
                        action("終了") {
                            confirm("終了","測位せずに復元分を確定します。") {
                                review?.let { it.finish(tick(),utc()); Session.save(this,it,Checkpoint("",0,utc(),"終了","復元分を測位せず確定")) }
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
        if(help.startsWith("登録不可") && t?.valid()==true) help=""
        if(t==null) { if(seen!=null) blank(); return }
        if(seen!==t) { blank(); seen=t; revision=t.revision }
        if(revision!=t.revision) {
            generation++; sent=0; acknowledged=null; pins=0; revision=t.revision
        }
        t.age(tick())
        val p=t.path
        val data=JSONObject().put("v",1).put("ackCount",true).put("real",t.real).put("mode",mode)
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
            if(epoch!=generation || seen!==t)return@evaluateJavascript
            if(it?.toIntOrNull()!=stop) {
                sent=0; acknowledged=null; pins=0
                help="画面の再同期中。続く場合はメニュー → 画面を再読込"
                return@evaluateJavascript
            }
            if(!data.getBoolean("more")) {
                acknowledged=stop
                if(help.startsWith("画面の再同期"))help=""
            }
            if(sent<p.size && active) h.post { render() }
        }
    }
}
