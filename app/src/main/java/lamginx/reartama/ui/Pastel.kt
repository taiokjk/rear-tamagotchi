package lamginx.reartama.ui

import android.content.Context
import android.content.res.ColorStateList
import android.content.res.Configuration
import android.graphics.Typeface
import android.graphics.drawable.Drawable
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.RippleDrawable
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.LinearLayout
import android.widget.SeekBar
import android.widget.Switch
import android.widget.TextView

/**
 * The setup screen's look: one pastel palette and the few pieces the screen is put together
 * from. Every colour on that screen comes from here, in two sets: pale grounds with dark text by
 * day, and the same hues deep with pale text when the phone is in its dark mode. Text is always
 * [ink] (or [inkSoft]) on one of the grounds, or [onAccent] on [accent].
 */
class Pastel(private val context: Context) {

    private val density = context.resources.displayMetrics.density

    /** The phone is in its dark mode. */
    val night = context.resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK == Configuration.UI_MODE_NIGHT_YES

    private fun pick(day: Long, dark: Long): Int = (if (night) dark else day).toInt()

    val ground = pick(0xFFFBF7F1, 0xFF15131D)
    val surface = pick(0xFFFFFFFF, 0xFF242131)
    val ink = pick(0xFF3A3452, 0xFFEEEAFA)
    val inkSoft = pick(0xFF686280, 0xFFAEA8C6)
    val edge = pick(0xFFDDD8EC, 0xFF383349)
    val track = pick(0x333A3452, 0x40EEEAFA)
    val press = pick(0x263A3452, 0x30EEEAFA)

    val accent = pick(0xFF746FD6, 0xFFB3AEFA)
    val accentSoft = pick(0xFFBEBBF0, 0xFF5C58A6)
    val onAccent = pick(0xFFFFFFFF, 0xFF1C1936)
    private val thumbOff = pick(0xFFFFFFFF, 0xFF9792B0)

    val lavender = pick(0xFFE8E3FB, 0xFF2A2646)
    val mint = pick(0xFFDBF2E6, 0xFF1D332C)
    val sky = pick(0xFFDCECFA, 0xFF1C2E41)
    val peach = pick(0xFFFDE6D8, 0xFF3B2A25)
    val lemon = pick(0xFFFCF1C9, 0xFF39331D)

    val good = pick(0xFF3F9E76, 0xFF86DAB3)
    val goodSoft = pick(0xFFCFEEDF, 0xFF1F4033)
    val warn = pick(0xFF9A5B0E, 0xFFF2C57E)
    val warnSoft = pick(0xFFFBE3B4, 0xFF47371B)

    /** The phone's body in the small pictures of it. */
    val frame = pick(0xFF5A5FC4, 0xFF4A4FB4)

    fun dp(v: Int) = (v * density).toInt()

    fun text(s: CharSequence, size: Float, bold: Boolean = false, colour: Int = ink): TextView =
        TextView(context).apply {
            text = s
            textSize = size
            setTextColor(colour)
            if (bold) typeface = Typeface.create("sans-serif-medium", Typeface.BOLD)
            setLineSpacing(0f, 1.12f)
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
            gravity = Gravity.START
        }

    /** A view's note under it: small and soft. */
    fun note(s: CharSequence): TextView = text(s, 13f, colour = inkSoft).apply { setPadding(0, dp(4), 0, 0) }

    fun rounded(colour: Int, radiusDp: Int, strokeColour: Int? = null): GradientDrawable = GradientDrawable().apply {
        setColor(colour)
        cornerRadius = radiusDp * density
        if (strokeColour != null) setStroke(dp(1).coerceAtLeast(1), strokeColour)
    }

    /** [content] that answers a touch with a ripple of its own shape. */
    fun pressable(content: Drawable, mask: Drawable = content): Drawable = RippleDrawable(ColorStateList.valueOf(press), content, mask)

    /** A rounded card of one pale colour, under a heading; what goes in it is added to it. */
    fun card(tint: Int, title: String? = null, trailing: View? = null): LinearLayout = LinearLayout(context).apply {
        orientation = LinearLayout.VERTICAL
        background = rounded(tint, 26)
        setPadding(dp(20), dp(18), dp(20), dp(20))
        layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
            topMargin = dp(14)
        }
        if (title != null) addView(row(text(title, 19f, bold = true), trailing).apply { setPadding(0, 0, 0, dp(6)) })
    }

    /** [main] taking the width, [trailing] at its right, middles level. */
    fun row(main: View, trailing: View? = null): LinearLayout = LinearLayout(context).apply {
        orientation = LinearLayout.HORIZONTAL
        gravity = Gravity.CENTER_VERTICAL
        addView(main, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        // A trailing view that came with a size keeps it.
        if (trailing != null) addView(trailing, trailing.layoutParams ?: LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT))
    }

    /** A small caption over or under a picture. */
    fun caption(s: String): TextView = text(s, 11.5f, bold = true, colour = inkSoft).apply {
        gravity = Gravity.CENTER
        letterSpacing = 0.08f
        isAllCaps = true
        setPadding(0, dp(6), 0, 0)
    }

    /** A small rounded label: a count, a state. */
    fun pill(s: String, ground: Int, colour: Int = ink): TextView = TextView(context).apply {
        text = s
        textSize = 12.5f
        setTextColor(colour)
        typeface = Typeface.create("sans-serif-medium", Typeface.BOLD)
        background = rounded(ground, 99)
        setPadding(dp(12), dp(5), dp(12), dp(5))
    }

    /** A button: filled with [accent], or (not [filled]) white with an edge. */
    fun button(label: String, filled: Boolean, onClick: () -> Unit): TextView = TextView(context).apply {
        text = label
        textSize = 15f
        gravity = Gravity.CENTER
        typeface = Typeface.create("sans-serif-medium", Typeface.BOLD)
        setTextColor(if (filled) onAccent else ink)
        background = pressable(if (filled) rounded(accent, 99) else rounded(surface, 99, edge))
        maxLines = 1
        setPadding(dp(10), dp(14), dp(10), dp(14))
        isClickable = true
        isFocusable = true
        setOnClickListener { onClick() }
    }

    /** Greyed and deaf when not [on]. */
    fun enable(v: View, on: Boolean) {
        v.isEnabled = on
        v.alpha = if (on) 1f else 0.4f
    }

    fun slider(max: Int, progress: Int): SeekBar = SeekBar(context).apply {
        this.max = max
        this.progress = progress
        progressTintList = ColorStateList.valueOf(accent)
        thumbTintList = ColorStateList.valueOf(accent)
        progressBackgroundTintList = ColorStateList.valueOf(track)
        setPadding(dp(10), dp(12), dp(10), dp(12))
        layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
            // The bar's own padding is for its thumb: pull it back so the track lines up with the text.
            marginStart = -dp(10)
            marginEnd = -dp(10)
        }
    }

    fun switch(checked: Boolean, onChange: (Boolean) -> Unit): Switch = Switch(context).apply {
        isChecked = checked
        val states = arrayOf(intArrayOf(android.R.attr.state_checked), intArrayOf())
        thumbTintList = ColorStateList(states, intArrayOf(accent, thumbOff))
        trackTintList = ColorStateList(states, intArrayOf(accentSoft, track))
        setOnCheckedChangeListener { _, on -> onChange(on) }
    }

    /** One choice of several, side by side: the chosen one filled. */
    fun <T> segments(options: List<Pair<T, String>>, chosen: T, onChoose: (T) -> Unit): LinearLayout {
        val box = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            background = rounded(surface, 99)
            setPadding(dp(4), dp(4), dp(4), dp(4))
        }
        val cells = options.map { (value, label) ->
            value to TextView(context).apply {
                text = label
                textSize = 15f
                gravity = Gravity.CENTER
                typeface = Typeface.create("sans-serif-medium", Typeface.BOLD)
                setPadding(dp(22), dp(9), dp(22), dp(9))
                isClickable = true
            }
        }
        fun show(current: T) = cells.forEach { (value, cell) ->
            val on = value == current
            cell.background = if (on) rounded(accent, 99) else null
            cell.setTextColor(if (on) onAccent else inkSoft)
        }
        cells.forEach { (value, cell) ->
            cell.setOnClickListener { show(value); onChoose(value) }
            box.addView(cell)
        }
        show(chosen)
        return box
    }

    /** A round badge with one glyph in it: a setup step's state. */
    fun badge(glyph: String, ground: Int, colour: Int): TextView = TextView(context).apply {
        text = glyph
        textSize = 14f
        gravity = Gravity.CENTER
        setTextColor(colour)
        typeface = Typeface.DEFAULT_BOLD
        background = GradientDrawable().apply { shape = GradientDrawable.OVAL; setColor(ground) }
        layoutParams = LinearLayout.LayoutParams(dp(28), dp(28))
    }
}
