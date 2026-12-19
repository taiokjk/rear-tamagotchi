package lamginx.reartama.service

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.ColorFilter
import android.graphics.Paint
import android.graphics.Path
import android.graphics.PixelFormat
import android.graphics.RectF
import android.graphics.drawable.Drawable
import android.hardware.display.DisplayManager
import android.provider.Settings
import android.util.Log
import android.view.Display
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.ViewConfiguration
import android.view.WindowManager
import kotlin.math.abs
import kotlin.math.roundToInt
import lamginx.reartama.R

/**
 * The small button over the camera app that puts its viewfinder on the rear display. A window
 * of the app's own over the main display (the camera cannot be given a button of its own), up
 * only while the camera is in front.
 *
 * It keeps out of the viewfinder ([ButtonPlacement]): the mirror shows that band of the screen
 * and whatever is drawn in it, this button included. It can be dragged anywhere else, and stays
 * where it was left.
 *
 * Main thread only.
 */
class ViewfinderButton(context: Context, private val onTap: () -> Unit) {

    private val appContext = context.applicationContext

    /** A context of the main display's: the overlay goes there whichever display the app last drew on. */
    private val windowContext: Context? = runCatching {
        val display = appContext.getSystemService(DisplayManager::class.java).getDisplay(Display.DEFAULT_DISPLAY)
        appContext.createWindowContext(display, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY, null)
    }.onFailure { Log.w(TAG, "no window context for the main display: $it") }.getOrNull()

    private val windows = windowContext?.getSystemService(WindowManager::class.java)
    private val prefs = appContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
    private val density = appContext.resources.displayMetrics.density
    private val size = (SIZE_DP * density).roundToInt()
    private val faceSize = (FACE_DP * density).roundToInt()

    /** Window to window, so that face to face the gap is [GAP_DP]: the window is wider than its face. */
    private val margin = (GAP_DP * density).roundToInt() - (size - faceSize) / 2

    private var view: View? = null
    private var params: WindowManager.LayoutParams? = null
    private var band = 0f to 1f
    private var active = false

    val showing get() = view != null

    /**
     * Puts the button up, clear of the viewfinder [band] (fractions of the screen's height), or
     * moves it clear of a band that changed. False when the app may not draw over others.
     */
    fun show(band: Pair<Float, Float>): Boolean {
        val wm = windows ?: return false
        val ctx = windowContext ?: return false
        this.band = band
        view?.let { place(storedX(), storedY()); return true }
        if (!Settings.canDrawOverlays(appContext)) {
            Log.w(TAG, "may not draw over other apps: no viewfinder button")
            return false
        }
        val (x, y) = settled(storedX(), storedY())
        val lp = WindowManager.LayoutParams(
            size, size,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            // Never focused, so the camera keeps its keys and its focus; in screen coordinates, cutout and bars included.
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN or
                WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
            PixelFormat.TRANSLUCENT,
        ).apply {
            gravity = Gravity.TOP or Gravity.LEFT
            this.x = x
            this.y = y
            layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS
            // Not "RearActivity": the shell finds the pet's window by that name.
            title = "reartama viewfinder button"
        }
        val v = View(ctx).apply {
            contentDescription = ctx.getString(R.string.viewfinder_button_description)
            background = face(active)
            touch(this)
        }
        return try {
            wm.addView(v, lp)
            view = v
            params = lp
            true
        } catch (e: Exception) {
            Log.w(TAG, "could not add the viewfinder button: $e")
            false
        }
    }

    fun hide() {
        val v = view ?: return
        view = null
        params = null
        runCatching { windows?.removeViewImmediate(v) }
    }

    /** Whether the viewfinder is on the rear now: the button shows it. */
    fun setActive(on: Boolean) {
        if (active == on) return
        active = on
        view?.background = face(on)
    }

    private fun storedX() = prefs.getInt(KEY_X, UNSET)
    private fun storedY() = prefs.getInt(KEY_Y, UNSET)

    private fun screen(): Pair<Int, Int> {
        val bounds = windows?.maximumWindowMetrics?.bounds ?: return 0 to 0
        return bounds.width() to bounds.height()
    }

    /** ([x], [y]), or the starting place when unset, on the screen and clear of the viewfinder. */
    private fun settled(x: Int, y: Int): Pair<Int, Int> {
        val (w, h) = screen()
        val top = (band.first * h).roundToInt()
        val bottom = (band.second * h).roundToInt()
        return if (x == UNSET || y == UNSET) {
            val anchorRight = (CAMERA_REAR_BUTTON_RIGHT_DP * density).roundToInt()
            val anchorMiddle = (CAMERA_REAR_BUTTON_MIDDLE_DP * density).roundToInt()
            ButtonPlacement.initial(size, margin, anchorRight, anchorMiddle, w, h, top, bottom)
        }
        else ButtonPlacement.settle(x, y, size, w, h, top, bottom)
    }

    private fun place(x: Int, y: Int) {
        val v = view ?: return
        val lp = params ?: return
        val (sx, sy) = settled(x, y)
        if (lp.x == sx && lp.y == sy) return
        lp.x = sx
        lp.y = sy
        runCatching { windows?.updateViewLayout(v, lp) }
    }

    /** A tap toggles; a drag moves the button, and where it ends is kept. */
    @SuppressLint("ClickableViewAccessibility")
    private fun touch(v: View) {
        val slop = ViewConfiguration.get(v.context).scaledTouchSlop
        var downX = 0f
        var downY = 0f
        var startX = 0
        var startY = 0
        var dragging = false
        v.setOnTouchListener { _, ev ->
            when (ev.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    downX = ev.rawX
                    downY = ev.rawY
                    startX = params?.x ?: 0
                    startY = params?.y ?: 0
                    dragging = false
                    v.alpha = PRESSED_ALPHA
                }
                MotionEvent.ACTION_MOVE -> {
                    val dx = ev.rawX - downX
                    val dy = ev.rawY - downY
                    if (!dragging && (abs(dx) > slop || abs(dy) > slop)) dragging = true
                    if (dragging) place(startX + dx.roundToInt(), startY + dy.roundToInt())
                }
                MotionEvent.ACTION_UP ->
                    if (dragging.also { v.alpha = 1f }) {
                        params?.let { prefs.edit().putInt(KEY_X, it.x).putInt(KEY_Y, it.y).apply() }
                    } else {
                        onTap()
                    }
                MotionEvent.ACTION_CANCEL -> v.alpha = 1f
            }
            true
        }
    }

    private fun face(on: Boolean): Drawable = ViewfinderFace(faceSize, density, on)

    /**
     * Drawn as a sibling of the camera's own rear-display button, which it sits next to: the
     * same rounded black square with a faint edge and a white glyph (viewfinder corners around
     * a picture). On, the glyph and edge take the yellow the camera marks its own active
     * controls with. Smaller than the window, which keeps a finger-sized target around it.
     */
    private class ViewfinderFace(private val face: Int, density: Float, private val on: Boolean) : Drawable() {
        private val corner = face * 0.21f
        private val edgeWidth = 0.75f * density
        private val fill = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.argb(0xD9, 0, 0, 0) }
        private val edge = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            style = Paint.Style.STROKE
            strokeWidth = edgeWidth
            color = if (on) Color.argb(0x99, 0xF4, 0xBA, 0x40) else Color.argb(0xFF, 0x24, 0x24, 0x24)
        }
        private val glyph = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            style = Paint.Style.STROKE
            strokeWidth = face * 0.075f
            strokeCap = Paint.Cap.ROUND
            strokeJoin = Paint.Join.ROUND
            color = if (on) ACCENT else Color.WHITE
        }
        private val picture = Paint(glyph).apply { style = Paint.Style.FILL }
        private val brackets = Path()
        private val box = RectF()

        override fun draw(canvas: Canvas) {
            val b = bounds
            val left = b.exactCenterX() - face / 2f
            val top = b.exactCenterY() - face / 2f
            val half = edgeWidth / 2
            box.set(left + half, top + half, left + face - half, top + face - half)
            canvas.drawRoundRect(box, corner, corner, fill)
            canvas.drawRoundRect(box, corner, corner, edge)

            val lo = face * 0.26f
            val hi = face * 0.74f
            val arm = face * 0.14f
            brackets.rewind()
            for ((x, dx) in listOf(lo to arm, hi to -arm)) {
                for ((y, dy) in listOf(lo to arm, hi to -arm)) {
                    brackets.moveTo(left + x, top + y + dy)
                    brackets.lineTo(left + x, top + y)
                    brackets.lineTo(left + x + dx, top + y)
                }
            }
            canvas.drawPath(brackets, glyph)
            box.set(left + face * 0.40f, top + face * 0.43f, left + face * 0.60f, top + face * 0.57f)
            canvas.drawRoundRect(box, face * 0.03f, face * 0.03f, picture)
        }

        override fun setAlpha(alpha: Int) = Unit
        override fun setColorFilter(colorFilter: ColorFilter?) = Unit
        @Deprecated("Deprecated in Java")
        override fun getOpacity() = PixelFormat.TRANSLUCENT
    }

    private companion object {
        const val TAG = "ReartamaViewfinder"
        /** The window, and so the touch target. */
        const val SIZE_DP = 40

        /** What is drawn: the size of the camera's own button beside it (75 px at density 3). */
        const val FACE_DP = 25

        /** Between the camera's button and this one's face. */
        const val GAP_DP = 12

        /** The camera's yellow for its controls that are on (its "Photo" label, sampled). */
        val ACCENT = Color.rgb(0xF4, 0xBA, 0x40)

        const val PRESSED_ALPHA = 0.55f

        /**
         * The camera app's rear-display button, top left of its Photo screen: right edge and
         * middle, measured from a screenshot (2026-12-14: [118,34][193,109] px at density 3).
         */
        const val CAMERA_REAR_BUTTON_RIGHT_DP = 64
        const val CAMERA_REAR_BUTTON_MIDDLE_DP = 24

        /** Its own file, not PetConfig: the setup screen saves its whole copy of that over a newer one. */
        const val PREFS = "viewfinder_button"
        const val KEY_X = "x"
        const val KEY_Y = "y"
        const val UNSET = Int.MIN_VALUE
    }
}
