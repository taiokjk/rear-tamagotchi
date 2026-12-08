package lamginx.reartama.ui

import android.app.Activity
import android.content.ActivityNotFoundException
import android.graphics.Color
import android.os.Bundle
import android.text.Editable
import android.text.TextWatcher
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.RadioButton
import android.widget.RadioGroup
import android.widget.ScrollView
import android.widget.SeekBar
import android.widget.TextView
import android.widget.Toast
import lamginx.reartama.data.ConfigStore
import lamginx.reartama.data.PetConfig
import lamginx.reartama.data.TemperatureUnit

/** The front-screen setup app: permission rows, then the few choices the pet needs. */
class MainActivity : Activity() {

    private lateinit var content: LinearLayout
    private lateinit var config: PetConfig

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        config = ConfigStore.load(this)
        content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(32), dp(20), dp(32))
        }
        setContentView(ScrollView(this).apply { addView(content) })
    }

    override fun onResume() {
        super.onResume()
        render()
    }

    private fun render() {
        content.removeAllViews()
        content.addView(text("Rear Tamagotchi", 24f, bold = true))

        if (Setup.magicRearInstalled(packageManager)) {
            content.addView(
                text(
                    "Magic Rear is installed. It uses the same rear display, so turn it off " +
                        "or uninstall it before running the pet.",
                    14f, colour = Color.rgb(0xB0, 0x60, 0x00),
                ).apply { setPadding(0, dp(12), 0, 0) },
            )
        }

        Setup.steps(this).forEach { content.addView(stepRow(it)) }

        content.addView(text("Weather city", 16f, bold = true).apply { setPadding(0, dp(24), 0, 0) })
        content.addView(
            EditText(this).apply {
                hint = "Leave empty to use this phone's location"
                setSingleLine()
                setText(config.weatherCity.orEmpty())
                addTextChangedListener(object : TextWatcher {
                    override fun afterTextChanged(s: Editable?) {
                        update { it.copy(weatherCity = s?.toString()?.trim()?.ifEmpty { null }) }
                    }
                    override fun beforeTextChanged(s: CharSequence?, st: Int, c: Int, a: Int) = Unit
                    override fun onTextChanged(s: CharSequence?, st: Int, b: Int, c: Int) = Unit
                })
            },
        )

        content.addView(text("Temperature", 16f, bold = true).apply { setPadding(0, dp(16), 0, 0) })
        content.addView(
            RadioGroup(this).apply {
                orientation = RadioGroup.HORIZONTAL
                TemperatureUnit.entries.forEach { unit ->
                    addView(
                        RadioButton(context).apply {
                            id = View.generateViewId()
                            this.text = if (unit == TemperatureUnit.C) "\u00B0C" else "\u00B0F"
                            isChecked = config.temperatureUnit == unit
                            setOnClickListener { update { it.copy(temperatureUnit = unit) } }
                        },
                    )
                }
            },
        )

        content.addView(text("Rear brightness (set once the rear display is connected)", 16f, bold = true)
            .apply { setPadding(0, dp(16), 0, 0) })
        content.addView(
            SeekBar(this).apply {
                max = 255
                progress = config.rearBrightness ?: 128
                isEnabled = false
            },
        )

        content.addView(
            Button(this).apply {
                this.text = "Show on back"
                isEnabled = false
            },
        )
    }

    private fun stepRow(step: Setup.Step): View {
        val tick = when (step.satisfied) {
            true -> "\u2713 "
            false -> "\u25CB "
            null -> "\u2022 "
        }
        val tappable = step.open != null && !step.needsShizuku
        return LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(0, dp(12), 0, dp(4))
            alpha = if (step.needsShizuku) 0.5f else 1f
            addView(text(tick + step.title, 16f, bold = true))
            addView(text(step.why, 13f, colour = Color.GRAY))
            if (tappable) {
                isClickable = true
                setOnClickListener {
                    try {
                        startActivity(step.open!!())
                    } catch (e: ActivityNotFoundException) {
                        Toast.makeText(context, "Nothing on this phone can open that.", Toast.LENGTH_SHORT).show()
                    }
                }
            }
        }
    }

    private fun update(change: (PetConfig) -> PetConfig) {
        config = change(config)
        ConfigStore.save(this, config)
    }

    private fun text(s: String, size: Float, bold: Boolean = false, colour: Int = Color.BLACK) =
        TextView(this).apply {
            text = s
            textSize = size
            setTextColor(colour)
            if (bold) setTypeface(typeface, android.graphics.Typeface.BOLD)
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT,
            )
            gravity = Gravity.START
        }

    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()
}
