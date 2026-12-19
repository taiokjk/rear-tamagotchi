package lamginx.reartama.rear

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.Color
import android.os.SystemClock
import android.util.Log
import android.view.ViewGroup
import android.webkit.RenderProcessGoneDetail
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.webkit.WebViewAssetLoader
import java.io.ByteArrayInputStream
import java.io.File

/** The Tamaweb game, in a WebView that can only talk to its own assets and the game's one API host. */
@SuppressLint("SetJavaScriptEnabled", "ViewConstructor")
class PetWebView(
    context: Context,
    private val geometry: RearGeometry,
    private val bridge: PhoneBridge,
) : WebView(context) {

    /** Called on the main thread once the page has loaded. */
    var onPageLoaded: (() -> Unit)? = null

    /** Called with the view that took this one's place after its renderer died. */
    var onReplaced: ((PetWebView) -> Unit)? = null

    private val deaths = ArrayDeque<Long>()
    private var loaded = false
    private val pending = ArrayDeque<String>()

    private val loader = WebViewAssetLoader.Builder()
        .setDomain(RequestPolicy.ASSET_HOST)
        .addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(context))
        .addPathHandler(
            "/notice-icons/",
            WebViewAssetLoader.InternalStoragePathHandler(context, File(context.cacheDir, "notice-icons").apply { mkdirs() }),
        )
        .build()

    private fun configure() {
        setBackgroundColor(Color.BLACK)
        overScrollMode = OVER_SCROLL_NEVER
        isVerticalScrollBarEnabled = false
        isHorizontalScrollBarEnabled = false
        isLongClickable = false
        setOnLongClickListener { true }
        settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            mediaPlaybackRequiresUserGesture = false
            // boot.js sets a viewport of 1 CSS px per rear pixel; WebView ignores <meta viewport> otherwise.
            useWideViewPort = true
            loadWithOverviewMode = false
            setSupportZoom(false)
            builtInZoomControls = false
            displayZoomControls = false
            setSupportMultipleWindows(false)
            javaScriptCanOpenWindowsAutomatically = false
            allowFileAccess = false
            allowContentAccess = false
        }
        addJavascriptInterface(bridge, "AndroidPhone")
        webViewClient = client
        loadUrl(START_URL)
    }

    /** Runs `PhoneWorld.<call>` in the page; held until the page has finished loading. */
    fun push(call: String) {
        post {
            if (loaded) evaluateJavascript("PhoneWorld.$call", null) else pending.addLast(call)
        }
    }

    /** Loads the page afresh (a new language): pushes are held again until it has loaded. */
    fun reloadPage() {
        // The game saves on a timer; save now so the reload loses nothing.
        evaluateJavascript("try { App.save(true); } catch (e) {}") {
            loaded = false
            reload()
        }
    }

    private val client = object : WebViewClient() {
        override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse? {
            val url = request.url.toString()
            return when (RequestPolicy.decide(url)) {
                RequestPolicy.Decision.SERVE -> loader.shouldInterceptRequest(request.url) ?: notFound()
                RequestPolicy.Decision.PASS -> null
                RequestPolicy.Decision.BLOCK -> {
                    Log.w(TAG, "blocked request to ${request.url.host}")
                    forbidden()
                }
            }
        }

        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
            if (RequestPolicy.mayNavigate(request.url.toString())) return false
            Log.w(TAG, "blocked navigation to ${request.url.host}")
            return true
        }

        override fun onPageFinished(view: WebView, url: String) {
            loaded = true
            while (pending.isNotEmpty()) evaluateJavascript("PhoneWorld.${pending.removeFirst()}", null)
            onPageLoaded?.invoke()
        }

        override fun onRenderProcessGone(view: WebView, detail: RenderProcessGoneDetail): Boolean {
            Log.w(TAG, "renderer gone (crashed=${detail.didCrash()}), rebuilding the view")
            val parent = parent as? ViewGroup ?: run { destroy(); return true }
            val index = parent.indexOfChild(this@PetWebView)
            val now = SystemClock.elapsedRealtime()
            deaths.addLast(now)
            val stop = DeathBackoff.shouldStop(deaths, now)
            parent.removeView(this@PetWebView)
            destroy()
            if (stop) {
                Log.e(TAG, "renderer died ${deaths.size} times within ${DeathBackoff.WINDOW_MS / 1000}s, not rebuilding")
                return true
            }
            val replaced = onReplaced
            val loadedCb = onPageLoaded
            val sharedDeaths = deaths
            parent.postDelayed({
                val fresh = PetWebView(context, geometry, bridge)
                fresh.deaths.addAll(sharedDeaths)
                fresh.onPageLoaded = loadedCb
                fresh.onReplaced = replaced
                parent.addView(fresh, minOf(index.coerceAtLeast(0), parent.childCount), ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
                replaced?.invoke(fresh)
            }, REBUILD_DELAY_MS)
            return true
        }
    }

    init { configure() }

    private fun forbidden() = WebResourceResponse("text/plain", "utf-8", 403, "Forbidden", emptyMap(), ByteArrayInputStream(ByteArray(0)))

    private fun notFound() = WebResourceResponse("text/plain", "utf-8", 404, "Not Found", emptyMap(), ByteArrayInputStream(ByteArray(0)))

    companion object {
        private const val TAG = "ReartamaPetWebView"
        private const val REBUILD_DELAY_MS = 1_000L
        const val START_URL = "${RequestPolicy.ASSET_ORIGIN}/assets/tamaweb/index.html"
    }
}
