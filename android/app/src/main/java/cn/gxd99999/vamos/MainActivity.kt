package cn.gxd99999.vamos

import android.annotation.SuppressLint
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.view.KeyEvent
import android.view.ViewGroup
import android.view.WindowManager
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat

class MainActivity : AppCompatActivity() {

    companion object {
        private const val SITE_URL = "https://gxd99999.cn"
        private const val SITE_HOST = "gxd99999.cn"
    }

    private lateinit var rootContainer: FrameLayout
    private lateinit var webView: WebView

    @Volatile
    private var readerModeEnabled = false

    @Volatile
    private var audioPlaying = false

    private var filePathCallback: ValueCallback<Array<Uri>>? = null
    private var lastBackPressedAt = 0L

    private val fileChooserLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        val cb = filePathCallback ?: return@registerForActivityResult
        filePathCallback = null

        if (result.resultCode != RESULT_OK || result.data == null) {
            cb.onReceiveValue(null)
            return@registerForActivityResult
        }

        val data = result.data!!
        val uris = mutableListOf<Uri>()
        data.clipData?.let { clip ->
            for (i in 0 until clip.itemCount) {
                clip.getItemAt(i).uri?.let { uris.add(it) }
            }
        }
        if (uris.isEmpty()) {
            data.data?.let { uris.add(it) }
        }
        cb.onReceiveValue(if (uris.isEmpty()) null else uris.toTypedArray())
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // 沉浸式状态栏 + 宣纸默认底色
        WindowCompat.setDecorFitsSystemWindows(window, false)
        applySystemBars("#F6F2E9", isDarkSurface = false)

        rootContainer = FrameLayout(this).apply {
            setBackgroundColor(Color.parseColor("#F6F2E9"))
        }

        webView = WebView(this).apply {
            layoutParams = FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
            )
            setBackgroundColor(Color.parseColor("#F6F2E9"))
            overScrollMode = WebView.OVER_SCROLL_NEVER
        }

        // 让网页自动避开系统状态栏、刘海与底部手势条，保证与浏览器体验一致且不遮挡
        ViewCompat.setOnApplyWindowInsetsListener(rootContainer) { view, insets ->
            val bars = insets.getInsets(
                WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.ime()
            )
            view.setPadding(bars.left, bars.top, bars.right, bars.bottom)
            insets
        }

        rootContainer.addView(webView)
        setContentView(rootContainer)

        setupWebView()
        setupBackNavigation()

        if (savedInstanceState != null) {
            webView.restoreState(savedInstanceState)
        } else {
            webView.loadUrl(SITE_URL)
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun setupWebView() {
        val cookieManager = CookieManager.getInstance()
        cookieManager.setAcceptCookie(true)
        cookieManager.setAcceptThirdPartyCookies(webView, true)

        webView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            databaseEnabled = true
            cacheMode = WebSettings.LOAD_DEFAULT
            mediaPlaybackRequiresUserGesture = false
            allowFileAccess = true
            allowContentAccess = true
            mixedContentMode = WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE
            loadWithOverviewMode = true
            useWideViewPort = true
            setSupportZoom(false)
            builtInZoomControls = false
            displayZoomControls = false
            userAgentString = "$userAgentString VamosAndroid/2.1"
        }

        webView.addJavascriptInterface(VamosNativeBridge(), "VamosNative")

        webView.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(
                view: WebView?,
                request: WebResourceRequest?
            ): Boolean {
                val uri = request?.url ?: return false
                val host = uri.host ?: return false
                if (host == SITE_HOST || host == "www.$SITE_HOST") {
                    return false
                }
                // 外站与自建子域名（如器物架服务）交给系统浏览器打开
                runCatching {
                    startActivity(Intent(Intent.ACTION_VIEW, uri))
                }
                return true
            }

            override fun onReceivedError(
                view: WebView?,
                request: WebResourceRequest?,
                error: WebResourceError?
            ) {
                if (request?.isForMainFrame == true) {
                    val offlineHtml = """
                        <!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8">
                        <meta name="viewport" content="width=device-width,initial-scale=1.0">
                        <style>
                          body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;
                          background:#f6f2e9;color:#1c1a17;font-family:serif;padding:24px;text-align:center;}
                          .card{max-width:320px;padding:32px 24px;border:1px solid rgba(38,33,26,0.18);background:#fcfaf4;}
                          .seal{display:inline-block;padding:4px 10px;background:#b53526;color:#f7f4ee;font-weight:bold;border-radius:3px;margin-bottom:16px;}
                          button{margin-top:20px;padding:10px 24px;border:none;background:#b53526;color:#f7f4ee;font-size:14px;border-radius:3px;}
                        </style></head><body><div class="card">
                          <div class="seal">一方隅</div>
                          <div style="font-size:17px;font-weight:bold;">暂未连上山门</div>
                          <p style="font-size:13px;color:#7f786c;line-height:1.7;">请检查网络连接后重试。</p>
                          <button onclick="location.href='$SITE_URL'">重新连接</button>
                        </div></body></html>
                    """.trimIndent()
                    view?.loadDataWithBaseURL(SITE_URL, offlineHtml, "text/html", "UTF-8", null)
                }
            }
        }

        webView.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(
                webView: WebView?,
                filePathCallback: ValueCallback<Array<Uri>>?,
                fileChooserParams: FileChooserParams?
            ): Boolean {
                this@MainActivity.filePathCallback?.onReceiveValue(null)
                this@MainActivity.filePathCallback = filePathCallback

                val intent = Intent(Intent.ACTION_GET_CONTENT).apply {
                    addCategory(Intent.CATEGORY_OPENABLE)
                    type = "*/*"
                    if (fileChooserParams?.mode == FileChooserParams.MODE_OPEN_MULTIPLE) {
                        putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
                    }
                    val accepts = fileChooserParams?.acceptTypes?.filter { it.isNotBlank() }
                    if (!accepts.isNullOrEmpty() && accepts.size == 1 && accepts[0].contains("/")) {
                        type = accepts[0]
                    }
                }
                return try {
                    fileChooserLauncher.launch(Intent.createChooser(intent, "选择文件"))
                    true
                } catch (_: Exception) {
                    this@MainActivity.filePathCallback = null
                    false
                }
            }
        }
    }

    private fun setupBackNavigation() {
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (webView.canGoBack()) {
                    webView.goBack()
                    return
                }
                val now = System.currentTimeMillis()
                if (now - lastBackPressedAt < 2000L) {
                    finish()
                } else {
                    lastBackPressedAt = now
                    Toast.makeText(this@MainActivity, "再按一次退出一方隅", Toast.LENGTH_SHORT).show()
                }
            }
        })
    }

    // 音量键翻页：仅在小说翻页阅读模式激活时拦截
    override fun onKeyDown(keyCode: Int, event: KeyEvent?): Boolean {
        if (readerModeEnabled) {
            when (keyCode) {
                KeyEvent.KEYCODE_VOLUME_DOWN -> {
                    webView.evaluateJavascript(
                        "window.__vamosNativeKey && window.__vamosNativeKey('next')",
                        null
                    )
                    return true
                }
                KeyEvent.KEYCODE_VOLUME_UP -> {
                    webView.evaluateJavascript(
                        "window.__vamosNativeKey && window.__vamosNativeKey('prev')",
                        null
                    )
                    return true
                }
            }
        }
        return super.onKeyDown(keyCode, event)
    }

    override fun onKeyUp(keyCode: Int, event: KeyEvent?): Boolean {
        if (readerModeEnabled && (keyCode == KeyEvent.KEYCODE_VOLUME_DOWN || keyCode == KeyEvent.KEYCODE_VOLUME_UP)) {
            return true
        }
        return super.onKeyUp(keyCode, event)
    }

    private fun applySystemBars(hexColor: String, isDarkSurface: Boolean) {
        val parsed = runCatching { Color.parseColor(hexColor) }.getOrDefault(Color.parseColor("#F6F2E9"))
        @Suppress("DEPRECATION")
        window.statusBarColor = parsed
        @Suppress("DEPRECATION")
        window.navigationBarColor = parsed
        if (::rootContainer.isInitialized) {
            rootContainer.setBackgroundColor(parsed)
        }
        if (::webView.isInitialized) {
            webView.setBackgroundColor(parsed)
        }
        val controller = WindowInsetsControllerCompat(window, window.decorView)
        controller.isAppearanceLightStatusBars = !isDarkSurface
        controller.isAppearanceLightNavigationBars = !isDarkSurface
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        webView.saveState(outState)
    }

    override fun onPause() {
        super.onPause()
        CookieManager.getInstance().flush()
        // 正在听歌时不暂停 WebView 定时器，确保后台连续播歌与自动切下一首
        if (!audioPlaying) {
            webView.onPause()
        }
    }

    override fun onResume() {
        super.onResume()
        webView.onResume()
    }

    override fun onDestroy() {
        stopService(Intent(this, AudioKeepAliveService::class.java))
        webView.destroy()
        super.onDestroy()
    }

    inner class VamosNativeBridge {
        @JavascriptInterface
        fun setStatusBar(hexColor: String, isDarkSurface: Boolean) {
            runOnUiThread {
                applySystemBars(hexColor, isDarkSurface)
            }
        }

        @JavascriptInterface
        fun setReaderMode(enabled: Boolean) {
            readerModeEnabled = enabled
            runOnUiThread {
                if (enabled) {
                    window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                } else {
                    window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                }
            }
        }

        @JavascriptInterface
        fun setAudioPlaying(playing: Boolean, title: String, artist: String) {
            audioPlaying = playing
            runOnUiThread {
                val intent = Intent(this@MainActivity, AudioKeepAliveService::class.java).apply {
                    putExtra(AudioKeepAliveService.EXTRA_TITLE, title)
                    putExtra(AudioKeepAliveService.EXTRA_ARTIST, artist)
                }
                if (playing) {
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                        ContextCompat.startForegroundService(this@MainActivity, intent)
                    } else {
                        startService(intent)
                    }
                } else {
                    stopService(intent)
                }
            }
        }

        @JavascriptInterface
        fun getAppVersion(): String = "2.1.0"
    }
}
