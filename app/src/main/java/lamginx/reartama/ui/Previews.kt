package lamginx.reartama.ui

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.LinearGradient
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import android.graphics.Shader
import android.graphics.Typeface
import android.view.View
import lamginx.reartama.R
import lamginx.reartama.rear.MirrorLayout

/**
 * The setup screen's small pictures of the phone, so a setting is seen while it is moved: the
 * rear display ([RearPreview]) and the front screen with the camera app on it ([FrontPreview]).
 * They are drawings, in the rear display's and a made-up front screen's own pixels, scaled to
 * the view; the room is one frame of the game as the app draws it.
 */
object PreviewSpace {
    /** The Pro Max's rear display, its lens column and its two lenses (centre x, centre y, radius). */
    const val REAR_W = 976
    const val REAR_H = 596
    const val REAR_CUTOUT = 296
    const val REAR_CORNER = 101f
    val LENSES = listOf(floatArrayOf(145f, 143f, 133f), floatArrayOf(141f, 444f, 134f))

    /** The front screen the camera app is drawn on: the phone's shape, not its size. */
    const val FRONT_W = 604
    const val FRONT_H = 1312

    /** Where the drawn camera app has its viewfinder: PetConfig's defaults, a 3:4 picture. */
    const val SHOT_TOP = 0.134f
    const val SHOT_BOTTOM = 0.753f

    private var camera: Bitmap? = null

    /** The camera app, drawn once: a made-up view in its viewfinder, its controls around it. */
    fun cameraScreen(): Bitmap = camera ?: Bitmap.createBitmap(FRONT_W, FRONT_H, Bitmap.Config.ARGB_8888).also { bmp ->
        val c = Canvas(bmp)
        val p = Paint(Paint.ANTI_ALIAS_FLAG)
        val w = FRONT_W.toFloat()
        val top = SHOT_TOP * FRONT_H
        val bottom = SHOT_BOTTOM * FRONT_H
        c.drawColor(Color.BLACK)

        c.save()
        c.clipRect(0f, top, w, bottom)
        p.shader = LinearGradient(0f, top, 0f, bottom, intArrayOf(0xFF8EC5F2.toInt(), 0xFFFBE3C0.toInt(), 0xFFF6BE9A.toInt()), floatArrayOf(0f, 0.62f, 1f), Shader.TileMode.CLAMP)
        c.drawRect(0f, top, w, bottom, p)
        p.shader = null
        p.color = 0xFFFFF4CC.toInt(); c.drawCircle(430f, top + 250f, 54f, p)
        fun hill(colour: Int, base: Float, amp: Float, shift: Float) {
            val path = Path().apply { moveTo(0f, bottom) }
            var x = 0f
            while (x <= w) {
                path.lineTo(x, base - amp * kotlin.math.sin((x + shift) / 95f) - amp * 0.4f * kotlin.math.sin((x + shift) / 37f))
                x += 8f
            }
            path.lineTo(w, bottom); path.close()
            p.color = colour; c.drawPath(path, p)
        }
        hill(0xFF9DB1D6.toInt(), top + 500f, 52f, 40f)
        hill(0xFF6FA58C.toInt(), top + 590f, 40f, 260f)
        hill(0xFF4C8A5E.toInt(), top + 690f, 26f, 120f)
        p.color = 0xFF6B4A33.toInt(); c.drawRect(132f, top + 520f, 150f, top + 650f, p)
        p.color = 0xFF39794A.toInt(); c.drawCircle(141f, top + 490f, 62f, p)
        p.color = 0xFFF7EEDC.toInt(); c.drawRect(330f, top + 560f, 450f, top + 660f, p)
        p.color = 0xFFD2674E.toInt()
        c.drawPath(Path().apply { moveTo(316f, top + 562f); lineTo(390f, top + 498f); lineTo(464f, top + 562f); close() }, p)
        p.color = 0x99282830.toInt(); c.drawRoundRect(150f, bottom - 78f, 454f, bottom - 16f, 31f, 31f, p)
        p.color = Color.WHITE
        for (i in 0 until 5) c.drawCircle(182f + i * 60f, bottom - 47f, if (i == 1) 9f else 5f, p)
        c.restore()

        p.style = Paint.Style.STROKE; p.strokeWidth = 3f; p.color = Color.WHITE
        for (x in listOf(40f, 112f, 184f, 490f, 562f)) c.drawCircle(x, 88f, 13f, p)
        p.strokeWidth = 5f; c.drawCircle(w / 2, 1147f, 50f, p)
        p.style = Paint.Style.FILL
        c.drawCircle(w / 2, 1147f, 41f, p)
        for ((i, x) in listOf(103f, 204f, 301f, 405f, 506f).withIndex()) {
            p.color = if (i == 2) 0xFFF4BA40.toInt() else 0xFFB9B9BE.toInt()
            c.drawRoundRect(x - 30f, 1028f, x + 30f, 1040f, 6f, 6f, p)
        }
        p.color = 0xFF2A2A2E.toInt(); c.drawCircle(510f, 1147f, 40f, p)
        c.drawRoundRect(61f, 1113f, 129f, 1181f, 12f, 12f, p)
        camera = bmp
    }

    /** The two lenses, standing on whatever the rear display shows. */
    fun drawLenses(c: Canvas, p: Paint) {
        for ((cx, cy, r) in LENSES) {
            p.style = Paint.Style.FILL; p.color = 0xFF0A0A0D.toInt(); c.drawCircle(cx, cy, r, p)
            p.style = Paint.Style.STROKE; p.strokeWidth = 4f; p.color = 0xFF33343B.toInt(); c.drawCircle(cx, cy, r - 2f, p)
            p.style = Paint.Style.FILL; p.color = 0xFF121218.toInt(); c.drawCircle(cx, cy, r * 0.56f, p)
            p.style = Paint.Style.STROKE; p.strokeWidth = 3f; p.color = 0xFF2A2B33.toInt(); c.drawCircle(cx, cy, r * 0.56f, p)
            p.style = Paint.Style.FILL; p.color = 0xFF1D2A63.toInt(); c.drawCircle(cx, cy, r * 0.22f, p)
            p.color = 0xFF9FB4FF.toInt(); c.drawCircle(cx - r * 0.09f, cy - r * 0.1f, r * 0.045f, p)
        }
    }
}

/**
 * The rear display, on the black glass of the camera plateau: the pet's room at a brightness,
 * with the game's menu at a size over it, or what a viewfinder mirror would put there, or off.
 */
class RearPreview(context: Context, private val frame: Int) : View(context) {

    /** How lit the room is, 0 (as dim as the slider goes) to 1. */
    var brightness: Float = 1f
        set(v) { field = v.coerceIn(0f, 1f); invalidate() }

    /** The game's menu at this size (PetConfig's rearUiScale), or none for null. */
    var menuScale: Float? = null
        set(v) { field = v; invalidate() }

    /** The viewfinder band of the front screen mirrored here (top, bottom, fill), in place of the room. */
    var mirror: Triple<Float, Float, Boolean>? = null
        set(v) { field = v; invalidate() }

    /** The pet is not on the back: a dark display. */
    var off: Boolean = false
        set(v) { field = v; invalidate() }

    private val room: Bitmap = BitmapFactory.decodeResource(resources, R.drawable.preview_room)
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
    private val rect = RectF()
    private val clip = Path()

    override fun onMeasure(widthMeasureSpec: Int, heightMeasureSpec: Int) {
        val w = MeasureSpec.getSize(widthMeasureSpec)
        setMeasuredDimension(w, (w * TOTAL_H / TOTAL_W).toInt())
    }

    override fun onDraw(c: Canvas) {
        val s = width / TOTAL_W
        c.save()
        c.scale(s, s)
        paint.style = Paint.Style.FILL
        paint.color = frame
        rect.set(0f, 0f, TOTAL_W, TOTAL_H); c.drawRoundRect(rect, 150f, 150f, paint)
        paint.color = 0xFF07070A.toInt()
        rect.set(RIM, RIM, TOTAL_W - RIM, TOTAL_H - RIM); c.drawRoundRect(rect, 132f, 132f, paint)
        c.translate(EDGE, EDGE)
        val w = PreviewSpace.REAR_W.toFloat()
        val h = PreviewSpace.REAR_H.toFloat()
        rect.set(0f, 0f, w, h)
        clip.rewind(); clip.addRoundRect(rect, PreviewSpace.REAR_CORNER, PreviewSpace.REAR_CORNER, Path.Direction.CW)
        c.clipPath(clip)

        val band = mirror
        when {
            off -> {
                c.drawColor(0xFF050507.toInt())
                paint.color = 0xFF5D5E68.toInt(); paint.textSize = 64f; paint.textAlign = Paint.Align.CENTER
                paint.typeface = Typeface.create("sans-serif-medium", Typeface.NORMAL)
                c.drawText(context.getString(R.string.preview_off), (PreviewSpace.REAR_CUTOUT + w) / 2, h / 2 + 22f, paint)
            }
            band != null -> drawMirror(c, band)
            else -> {
                c.drawBitmap(room, null, rect, paint)
                menuScale?.let { drawMenu(c, it) }
                // The slider's bottom is still a lit display, so the dimmest stops short of black.
                paint.color = Color.argb(((1f - brightness) * 205).toInt(), 0, 0, 0)
                c.drawRect(rect, paint)
            }
        }
        PreviewSpace.drawLenses(c, paint)
        c.restore()
    }

    /** The band laid out by the code the rear window itself uses ([MirrorLayout]). */
    private fun drawMirror(c: Canvas, band: Triple<Float, Float, Boolean>) {
        val (top, bottom, fill) = band
        c.drawColor(Color.BLACK)
        val lens = if (fill) 0 else PreviewSpace.REAR_CUTOUT
        val l = MirrorLayout.of(
            PreviewSpace.FRONT_W, PreviewSpace.FRONT_H, top, bottom,
            lens, 0, PreviewSpace.REAR_W - lens, PreviewSpace.REAR_H, fill,
        )
        c.save()
        c.clipRect(l.viewportX, l.viewportY, l.viewportX + l.viewportW, l.viewportY + l.viewportH)
        // Flipped as the rear window flips the viewfinder (RearMirror).
        c.scale(-1f, 1f, l.viewportX + l.viewportW / 2f, 0f)
        rect.set(
            (l.viewportX + l.textureX).toFloat(), (l.viewportY + l.textureY).toFloat(),
            (l.viewportX + l.textureX + l.textureW).toFloat(), (l.viewportY + l.textureY + l.textureH).toFloat(),
        )
        c.drawBitmap(PreviewSpace.cameraScreen(), null, rect, paint)
        c.restore()
    }

    /** The game's nine-button menu, the size it is at one rear pixel per CSS pixel times [scale]. */
    private fun drawMenu(c: Canvas, scale: Float) {
        val w = 317f * scale
        val h = 282f * scale
        val left = (PreviewSpace.REAR_CUTOUT + PreviewSpace.REAR_W) / 2f - w / 2
        val top = 16f * scale
        paint.style = Paint.Style.FILL; paint.color = 0xFFFFF4E0.toInt()
        rect.set(left, top, left + w, top + h); c.drawRoundRect(rect, 14f * scale, 14f * scale, paint)
        paint.style = Paint.Style.STROKE; paint.strokeWidth = 3f * scale; paint.color = 0xFFF5B15C.toInt()
        c.drawRoundRect(rect, 14f * scale, 14f * scale, paint)
        for (i in 0 until 9) {
            val x = left + (12f + (i % 3) * 100f) * scale
            val y = top + (12f + (i / 3) * 88f) * scale
            paint.style = Paint.Style.FILL; paint.color = 0xFFFFFBF2.toInt()
            rect.set(x, y, x + 92f * scale, y + 80f * scale); c.drawRoundRect(rect, 10f * scale, 10f * scale, paint)
            paint.style = Paint.Style.STROKE; paint.strokeWidth = 2f * scale; paint.color = 0xFFF7C88A.toInt()
            c.drawRoundRect(rect, 10f * scale, 10f * scale, paint)
            paint.style = Paint.Style.FILL; paint.color = MENU_COLOURS[i]
            c.drawCircle(x + 46f * scale, y + 30f * scale, 19f * scale, paint)
            paint.color = 0xFFF0A04B.toInt()
            rect.set(x + 20f * scale, y + 58f * scale, x + 72f * scale, y + 67f * scale); c.drawRoundRect(rect, 4f * scale, 4f * scale, paint)
        }
        paint.style = Paint.Style.FILL
    }

    private companion object {
        /** The black glass around the display, and the plateau's rim around that. */
        const val RIM = 12f
        const val EDGE = 40f
        const val TOTAL_W = PreviewSpace.REAR_W + 2 * EDGE
        const val TOTAL_H = PreviewSpace.REAR_H + 2 * EDGE
        val MENU_COLOURS = intArrayOf(
            0xFFD9737F.toInt(), 0xFFD98E5F.toInt(), 0xFF7FA9D9.toInt(), 0xFFD9A57F.toInt(), 0xFF8FC29A.toInt(),
            0xFFD273C9.toInt(), 0xFFD98AB0.toInt(), 0xFFA78FD9.toInt(), 0xFF4A35D6.toInt(),
        )
    }
}

/** The front of the phone with the camera app open, and the band of it the viewfinder mirror takes. */
class FrontPreview(context: Context, private val frame: Int, private val accent: Int) : View(context) {

    /** The band's top and bottom, as shares of the screen's height. */
    var band: Pair<Float, Float> = PreviewSpace.SHOT_TOP to PreviewSpace.SHOT_BOTTOM
        set(v) { field = v; invalidate() }

    private val paint = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
    private val rect = RectF()
    private val clip = Path()

    override fun onMeasure(widthMeasureSpec: Int, heightMeasureSpec: Int) {
        val w = MeasureSpec.getSize(widthMeasureSpec)
        setMeasuredDimension(w, (w * TOTAL_H / TOTAL_W).toInt())
    }

    override fun onDraw(c: Canvas) {
        val s = width / TOTAL_W
        c.save()
        c.scale(s, s)
        paint.style = Paint.Style.FILL; paint.color = frame
        rect.set(0f, 0f, TOTAL_W, TOTAL_H); c.drawRoundRect(rect, 96f, 96f, paint)
        c.translate(EDGE, EDGE)
        val w = PreviewSpace.FRONT_W.toFloat()
        val h = PreviewSpace.FRONT_H.toFloat()
        rect.set(0f, 0f, w, h)
        clip.rewind(); clip.addRoundRect(rect, 74f, 74f, Path.Direction.CW)
        c.clipPath(clip)
        c.drawBitmap(PreviewSpace.cameraScreen(), null, rect, paint)

        val top = band.first * h
        val bottom = band.second * h
        paint.color = 0xA6000000.toInt()
        c.drawRect(0f, 0f, w, top, paint)
        c.drawRect(0f, bottom, w, h, paint)
        paint.color = accent
        c.drawRect(0f, top - 7f, w, top + 7f, paint)
        c.drawRect(0f, bottom - 7f, w, bottom + 7f, paint)
        c.drawCircle(w / 2, top, 26f, paint)
        c.drawCircle(w / 2, bottom, 26f, paint)
        c.restore()
    }

    private companion object {
        const val EDGE = 22f
        const val TOTAL_W = PreviewSpace.FRONT_W + 2 * EDGE
        const val TOTAL_H = PreviewSpace.FRONT_H + 2 * EDGE
    }
}
