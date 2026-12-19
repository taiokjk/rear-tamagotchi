package lamginx.reartama.rear

import android.content.Context
import android.graphics.Color
import android.graphics.Point
import android.graphics.SurfaceTexture
import android.hardware.display.DisplayManager
import android.os.Binder
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.util.Log
import android.view.Display
import android.view.Gravity
import android.view.Surface
import android.view.TextureView
import android.view.ViewGroup
import android.widget.FrameLayout
import lamginx.reartama.IRearMirror
import java.util.concurrent.Executors

/**
 * A live mirror of the main display, drawn inside the rear window over the pet. HyperOS lets no
 * other activity of this app onto the rear, and no overlay window of a non-system app either
 * (WindowManagerServiceImpl.hasPermission refuses window types 2000 to 2999 on display 1).
 *
 * The capture is the app's (Android's screen capture, which the user allows in a prompt on the
 * front screen): this hands it a Surface and it mirrors the main display into it through a
 * virtual display (IRearMirror), which draws here only between [show] and [hide].
 * The band of the picture that is shown is this view's to lay out ([MirrorLayout]). Nothing here
 * takes touches: the view under it swallows them, and the window reads its gestures off the top.
 *
 * Main thread only, but for the two binder calls, which run in order on a thread of their own.
 */
class RearMirror(
    private val context: Context,
    private val root: FrameLayout,
    private val geometry: RearGeometry,
    /** Ask the app for the mirror's binder; it answers through [onBinder]. */
    private val askBinder: () -> Unit,
    /** The mode changed, or was asked for again. */
    private val onMode: (MirrorMode) -> Unit,
    /** Keep the rear awake (true) while a mirror shows, or let it sleep again (false). */
    private val keepAwake: (Boolean) -> Unit,
) {
    var mode = MirrorMode.OFF
        private set

    private data class Spec(val mode: MirrorMode, val top: Float, val bottom: Float, val fill: Boolean)

    /** One showing of the mirror: its views, its Surface, and whether its capture was started. */
    private class Session(val spec: Spec, val source: Point, val layout: MirrorLayout, val container: FrameLayout) {
        var texture: SurfaceTexture? = null
        var surface: Surface? = null
        var started = false
        var retried = false
    }

    private val main = Handler(Looper.getMainLooper())
    private val calls = Executors.newSingleThreadExecutor { Thread(it, "rear-mirror").apply { isDaemon = true } }
    private val client = Binder()
    private var service: IRearMirror? = null
    private var session: Session? = null

    private val serviceDeath = IBinder.DeathRecipient {
        main.post {
            service = null
            if (session != null) fail("the app's process died")
        }
    }

    private val noBinder = Runnable { fail("no answer from the app about the screen capture") }

    /** Shows [mode]'s band of the main display; a mirror already showing is replaced. */
    fun show(mode: MirrorMode, top: Float = 0f, bottom: Float = 1f, fill: Boolean = false) {
        if (mode == MirrorMode.OFF) { hide(); return }
        val spec = Spec(mode, top, bottom, fill)
        if (session?.spec != spec || session?.source != mainSize()) {
            teardown()
            if (!build(spec)) { hide(); return }
        }
        this.mode = mode
        keepAwake(true)
        onMode(mode)
    }

    /** Back to the pet, and the capture stopped. */
    fun hide() {
        teardown()
        keepAwake(false)
        val was = mode
        mode = MirrorMode.OFF
        if (was == MirrorMode.OFF) return
        Log.i(TAG, "mirror off")
        onMode(MirrorMode.OFF)
    }

    /** The app's answer to [askBinder]. */
    fun onBinder(binder: IBinder?) {
        main.removeCallbacks(noBinder)
        if (binder == null || !binder.pingBinder()) {
            val s = session
            if (s != null && !s.started && service == null) fail("no screen capture (not allowed, or the phone is locked)")
            return
        }
        if (service?.asBinder() !== binder) {
            service = IRearMirror.Stub.asInterface(binder)
            runCatching { binder.linkToDeath(serviceDeath, 0) }
        }
        begin()
    }

    /** The main display changed: a mirror laid out for another size (a rotation) is laid out again. */
    fun onMainDisplayChanged() {
        val s = session ?: return
        if (s.source == mainSize()) return
        show(s.spec.mode, s.spec.top, s.spec.bottom, s.spec.fill)
    }

    fun destroy() {
        hide()
        calls.shutdown()
    }

    private fun mainSize(): Point {
        val size = Point()
        @Suppress("DEPRECATION")
        context.getSystemService(DisplayManager::class.java)?.getDisplay(Display.DEFAULT_DISPLAY)?.getRealSize(size)
        return size
    }

    private fun build(spec: Spec): Boolean {
        val source = mainSize()
        if (source.x <= 0 || source.y <= 0) { Log.w(TAG, "the main display has no size"); return false }
        val w = root.width.takeIf { it > 0 } ?: geometry.widthPx
        val h = root.height.takeIf { it > 0 } ?: geometry.heightPx
        // Fitted, the picture keeps clear of the lens column; filling means the whole display.
        val lens = if (spec.fill) 0 else geometry.cutoutPx.takeIf { it in 1 until w / 2 } ?: 0
        val layout = MirrorLayout.of(source.x, source.y, spec.top, spec.bottom, lens, 0, w - lens, h, spec.fill)

        val container = FrameLayout(context).apply {
            setBackgroundColor(Color.BLACK)
            // View-only: nothing under the mirror is touched through it.
            isClickable = true
        }
        val viewport = FrameLayout(context).apply {
            // The viewfinder is seen from the subject's side on the rear: flipped, it reads like a mirror.
            if (spec.mode == MirrorMode.VIEWFINDER) scaleX = -1f
        }
        val picture = TextureView(context)
        val s = Session(spec, source, layout, container)
        picture.surfaceTextureListener = object : TextureView.SurfaceTextureListener {
            override fun onSurfaceTextureAvailable(texture: SurfaceTexture, width: Int, height: Int) {
                if (session !== s) return
                texture.setDefaultBufferSize(layout.bufferW, layout.bufferH)
                s.texture = texture
                s.surface = Surface(texture)
                begin()
            }
            override fun onSurfaceTextureSizeChanged(texture: SurfaceTexture, width: Int, height: Int) = Unit
            // Kept: the capture is still writing to it. [release] lets it go once that has stopped.
            override fun onSurfaceTextureDestroyed(texture: SurfaceTexture): Boolean = false
            override fun onSurfaceTextureUpdated(texture: SurfaceTexture) = Unit
        }
        viewport.addView(
            picture,
            FrameLayout.LayoutParams(layout.textureW, layout.textureH, Gravity.TOP or Gravity.LEFT),
        )
        picture.translationX = layout.textureX.toFloat()
        picture.translationY = layout.textureY.toFloat()
        container.addView(
            viewport,
            FrameLayout.LayoutParams(layout.viewportW, layout.viewportH, Gravity.TOP or Gravity.LEFT).apply {
                leftMargin = layout.viewportX
                topMargin = layout.viewportY
            },
        )
        root.addView(container, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        session = s
        Log.i(TAG, "mirror ${spec.mode}: main ${source.x}x${source.y} -> $layout")
        return true
    }

    /** Starts the capture once there is both a Surface and the shell's binder. */
    private fun begin() {
        val s = session ?: return
        val surface = s.surface ?: return
        if (s.started) return
        val svc = service ?: run {
            askBinder()
            main.removeCallbacks(noBinder)
            main.postDelayed(noBinder, BINDER_WAIT_MS)
            return
        }
        s.started = true
        calls.execute {
            val ok = try { svc.start(surface, s.layout.bufferW, s.layout.bufferH, client) } catch (e: Exception) { null }
            main.post {
                if (session !== s) return@post
                when (ok) {
                    true -> Unit
                    // The capture this binder had is over (ended since, or never allowed): ask again, once.
                    false, null -> {
                        service = null
                        if (s.retried) fail("the app could not mirror the main display") else {
                            s.retried = true
                            s.started = false
                            begin()
                        }
                    }
                }
            }
        }
    }

    private fun fail(why: String) {
        Log.w(TAG, "mirror stopped: $why")
        hide()
    }

    /** Takes the mirror's views down and stops its capture; the Surface goes after the capture has. */
    private fun teardown() {
        main.removeCallbacks(noBinder)
        val s = session ?: return
        session = null
        (s.container.parent as? ViewGroup)?.removeView(s.container)
        val svc = service
        calls.execute {
            if (s.started && svc != null) runCatching { svc.stop(client) }
            s.surface?.release()
            s.texture?.release()
        }
    }

    private companion object {
        const val TAG = "ReartamaMirror"
        /** The answer may wait on the user reading the capture prompt. */
        const val BINDER_WAIT_MS = 60_000L
    }
}
