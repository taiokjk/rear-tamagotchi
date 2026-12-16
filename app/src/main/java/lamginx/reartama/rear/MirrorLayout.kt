package lamginx.reartama.rear

import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/** What the rear window is showing instead of the pet, if anything. */
enum class MirrorMode {
    OFF,

    /** The camera's viewfinder: a band of the main display. */
    VIEWFINDER,

    /** The whole main display. */
    FULL;

    companion object {
        fun parse(name: String?): MirrorMode = entries.firstOrNull { it.name == name } ?: OFF
    }
}

/**
 * Where a band of the main display goes on the rear window, in the rear's pixels.
 *
 * The capture is always the WHOLE main display (a mirroring virtual display cannot crop), so
 * the crop is done here: the picture is laid out at [textureW] x [textureH], the whole main
 * display scaled, and shifted by ([textureX], [textureY]) inside a clip — the viewport — that
 * shows only the band.
 *
 * @param bufferW the virtual display's size: the main display's shape, no larger than it is
 *   drawn (and never larger than the main display itself)
 */
data class MirrorLayout(
    val bufferW: Int,
    val bufferH: Int,
    val viewportX: Int,
    val viewportY: Int,
    val viewportW: Int,
    val viewportH: Int,
    val textureX: Int,
    val textureY: Int,
    val textureW: Int,
    val textureH: Int,
) {
    companion object {
        /**
         * The band from [top] to [bottom] (fractions of the main display's height, full width)
         * of a [srcW] x [srcH] main display, in the area ([areaX], [areaY], [areaW], [areaH])
         * of the rear window. Fitted whole with black bars, or with [fill] scaled until the
         * area is covered and cropped about the band's centre.
         */
        fun of(
            srcW: Int, srcH: Int, top: Float, bottom: Float,
            areaX: Int, areaY: Int, areaW: Int, areaH: Int, fill: Boolean,
        ): MirrorLayout {
            val cropY = top * srcH
            val cropH = max(1f, (bottom - top) * srcH)
            val cropW = srcW.toFloat()
            val sx = areaW / cropW
            val sy = areaH / cropH
            val s = if (fill) max(sx, sy) else min(sx, sy)
            val viewW = min(areaW, (cropW * s).roundToInt()).coerceAtLeast(1)
            val viewH = min(areaH, (cropH * s).roundToInt()).coerceAtLeast(1)
            val k = min(1f, s)
            return MirrorLayout(
                bufferW = even(srcW * k),
                bufferH = even(srcH * k),
                viewportX = areaX + (areaW - viewW) / 2,
                viewportY = areaY + (areaH - viewH) / 2,
                viewportW = viewW,
                viewportH = viewH,
                textureX = (viewW / 2f - (cropW / 2f) * s).roundToInt(),
                textureY = (viewH / 2f - (cropY + cropH / 2f) * s).roundToInt(),
                textureW = (srcW * s).roundToInt().coerceAtLeast(1),
                textureH = (srcH * s).roundToInt().coerceAtLeast(1),
            )
        }

        /** Encoders and some compositors want even sizes; a virtual display takes any, but it costs nothing. */
        private fun even(v: Float): Int = max(2, (v / 2f).roundToInt() * 2)
    }
}
