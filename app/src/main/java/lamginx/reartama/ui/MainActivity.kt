package lamginx.reartama.ui

import android.Manifest
import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationManager
import android.graphics.Color
import android.graphics.Outline
import android.os.Bundle
import android.os.CancellationSignal
import android.text.Editable
import android.text.TextWatcher
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.ViewOutlineProvider
import android.view.WindowInsets
import android.widget.EditText
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.SeekBar
import android.widget.Toast
import lamginx.reartama.R
import lamginx.reartama.data.AppLanguage
import lamginx.reartama.data.ConfigStore
import lamginx.reartama.data.PetConfig
import lamginx.reartama.data.TemperatureUnit
import lamginx.reartama.rear.RearActivity
import lamginx.reartama.rear.RearHost
import lamginx.reartama.service.PetService
import lamginx.reartama.service.WeatherPoll
import kotlin.math.roundToInt

/** The front-screen setup app: the pet's state, permission rows, then the few choices the pet needs. Its look is [Pastel]'s. */
class MainActivity : Activity() {

    private lateinit var content: LinearLayout
    private lateinit var ui: Pastel
    private lateinit var config: PetConfig
    private lateinit var host: RearHost
    private var locationAsked = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        config = ConfigStore.load(this)
        host = RearHost(applicationContext)
        ui = Pastel(this)
        content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(ui.dp(16), ui.dp(20), ui.dp(16), ui.dp(28))
        }
        setContentView(
            ScrollView(this).apply {
                setBackgroundColor(ui.ground)
                clipToPadding = false
                // The window runs under the system's bars: keep the list clear of them and of the camera's hole.
                setOnApplyWindowInsetsListener { v, insets ->
                    val bars = insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
                    v.setPadding(bars.left, bars.top, bars.right, bars.bottom)
                    insets
                }
                addView(content)
            },
        )
    }

    override fun onResume() {
        super.onResume()
        render()
    }

    /** With no city typed the weather comes from the phone's coarse location, so ask for it. */
    private fun askForLocationIfNeeded() {
        if (!config.weatherCity.isNullOrBlank() || locationAsked) return
        if (checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED) return
        locationAsked = true
        requestPermissions(arrayOf(Manifest.permission.ACCESS_COARSE_LOCATION), REQUEST_LOCATION)
    }

    /**
     * One coarse fix per visit, taken here because only a foreground app may read location. Stored
     * in the config for the service's weather clock, which cannot ask for one itself.
     */
    private fun refreshFix() {
        if (!config.weatherCity.isNullOrBlank()) return
        if (checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) != PackageManager.PERMISSION_GRANTED) return
        val lm = getSystemService(LocationManager::class.java) ?: return
        val store = { loc: Location ->
            update { it.copy(lastFixLat = loc.latitude, lastFixLon = loc.longitude) }
            WeatherPoll.nudge()
        }
        try {
            // A fix that never comes must not hang: after the timeout the last known one is used.
            val cancel = CancellationSignal()
            var answered = false
            val onAnswer = { loc: Location? ->
                if (!answered) {
                    answered = true
                    (loc ?: lm.getLastKnownLocation(LocationManager.FUSED_PROVIDER))?.let(store)
                }
            }
            val timeout = Runnable { cancel.cancel(); onAnswer(null) }
            window.decorView.postDelayed(timeout, FIX_TIMEOUT_MS)
            lm.getCurrentLocation(LocationManager.FUSED_PROVIDER, cancel, mainExecutor) { loc ->
                window.decorView.removeCallbacks(timeout)
                onAnswer(loc)
            }
        } catch (_: SecurityException) {
        } catch (_: IllegalArgumentException) {
            // no fused provider on this device
        }
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        when (requestCode) {
            REQUEST_LOCATION -> refreshFix()
        }
    }

    private fun render() {
        content.removeAllViews()
        content.addView(header())
        content.addView(languageCard())
        content.addView(statusCard())

        if (Setup.magicRearInstalled(packageManager)) {
            content.addView(
                ui.card(ui.lemon).apply {
                    addView(
                        ui.text(getString(R.string.magic_rear_warning), 14f, colour = ui.warn),
                    )
                },
            )
        }

        askForLocationIfNeeded()
        refreshFix()
        content.addView(setupCard(Setup.steps(this)))
        content.addView(weatherCard())
        content.addView(backDisplayCard())
        content.addView(viewfinderCard())
    }

    private fun header(): View = ui.row(
        LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(ui.text(getString(R.string.header_title), 28f, bold = true))
            addView(ui.text(getString(R.string.header_subtitle), 14.5f, colour = ui.inkSoft))
        },
        ImageView(this).apply {
            setImageResource(R.mipmap.ic_launcher_round)
            layoutParams = LinearLayout.LayoutParams(ui.dp(56), ui.dp(56))
            outlineProvider = object : ViewOutlineProvider() {
                override fun getOutline(view: View, outline: Outline) = outline.setOval(0, 0, view.width, view.height)
            }
            clipToOutline = true
        },
    ).apply { setPadding(ui.dp(4), 0, ui.dp(4), ui.dp(6)) }

    /**
     * English or Vietnamese, for this screen and for the game on the back. The one in effect is
     * shown chosen: with no choice made yet that is the phone's own language. Choosing makes
     * Android recreate this activity in the new language.
     */
    private fun languageCard(): View = ui.card(ui.surface, getString(R.string.language_title)).apply {
        background = ui.rounded(ui.surface, 26, ui.edge)
        addView(
            ui.row(
                ui.note(getString(R.string.language_note)),
                ui.segments(
                    listOf(
                        AppLanguage.EN to getString(R.string.language_english),
                        AppLanguage.VI to getString(R.string.language_vietnamese),
                    ),
                    AppLanguage.effective(context),
                ) { chosen -> if (chosen != AppLanguage.effective(context)) AppLanguage.apply(context, chosen) },
            ).apply { setPadding(0, ui.dp(6), 0, 0) },
        )
    }

    /** Whether the pet is on the back, and the two buttons that put it there and take it off. */
    private fun statusCard(): View {
        val on = config.showOnBack
        val state =
            if (on) ui.pill(getString(R.string.status_on), ui.goodSoft, ui.good)
            else ui.pill(getString(R.string.status_off), ui.surface, ui.inkSoft)
        return ui.card(ui.lavender, getString(R.string.status_title), state).apply {
            addView(
                ui.text(
                    getString(if (on) R.string.status_on_note else R.string.status_off_note),
                    14f, colour = ui.inkSoft,
                ),
            )
            addView(RearPreview(context, ui.frame).apply { off = !on }, previewParams())
            val show = ui.button(getString(R.string.status_show), filled = true) { showOnBack() }.also { ui.enable(it, host.ready) }
            val remove = ui.button(getString(R.string.status_remove), filled = false) { removeFromBack() }
            addView(
                LinearLayout(context).apply {
                    orientation = LinearLayout.HORIZONTAL
                    setPadding(0, ui.dp(16), 0, 0)
                    addView(show, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply { marginEnd = ui.dp(10) })
                    addView(remove, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
                },
            )
        }
    }

    private fun setupCard(steps: List<Setup.Step>): View {
        val counted = steps.filter { it.satisfied != null }
        val done = counted.count { it.satisfied == true }
        val all = done == counted.size
        val count = ui.pill(getString(R.string.setup_ready_count, done, counted.size), if (all) ui.goodSoft else ui.warnSoft, if (all) ui.good else ui.warn)
        return ui.card(ui.surface, getString(R.string.setup_title), count).apply {
            background = ui.rounded(ui.surface, 26, ui.edge)
            steps.forEach { addView(stepRow(it)) }
        }
    }

    private fun weatherCard(): View = ui.card(ui.sky, getString(R.string.weather_title)).apply {
        addView(ui.text(getString(R.string.weather_city), 15f, bold = true).apply { setPadding(0, ui.dp(6), 0, ui.dp(8)) })
        addView(
            EditText(context).apply {
                hint = getString(R.string.weather_city_hint)
                setSingleLine()
                textSize = 15f
                setTextColor(ui.ink)
                setHintTextColor(ui.inkSoft)
                background = ui.rounded(ui.surface, 16)
                setPadding(ui.dp(16), ui.dp(13), ui.dp(16), ui.dp(13))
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
        // What the room's thermometer and weather would read, in the unit chosen: an example, not a reading.
        val sample = ui.pill("", ui.surface)
        val showSample = { unit: TemperatureUnit -> sample.text = if (unit == TemperatureUnit.C) "\u2600  24\u00B0C" else "\u2600  75\u00B0F" }
        showSample(config.temperatureUnit)
        addView(
            ui.row(
                ui.text(getString(R.string.weather_temperature), 15f, bold = true),
                ui.segments(TemperatureUnit.entries.map { it to if (it == TemperatureUnit.C) "\u00B0C" else "\u00B0F" }, config.temperatureUnit) { unit ->
                    update { it.copy(temperatureUnit = unit) }
                    showSample(unit)
                    sendBroadcast(Intent(PetService.ACTION_UNIT_CHANGED).setPackage(packageName))
                },
            ).apply { setPadding(0, ui.dp(16), 0, 0) },
        )
        addView(ui.row(ui.note(getString(R.string.weather_sample_note)), sample).apply { setPadding(0, ui.dp(8), 0, 0) })
    }

    private fun backDisplayCard(): View = ui.card(ui.mint, getString(R.string.back_title)).apply {
        // The back as these two settings leave it: the room at the brightness, the game's menu at its size.
        val preview = RearPreview(context, ui.frame)
        addView(preview, previewParams())
        addView(ui.caption(getString(R.string.back_preview)))
        // Auto is the phone's to decide, so it is shown fully lit.
        val showLevel = { auto: Boolean, progress: Int -> preview.brightness = if (auto) 1f else progress / 254f }
        val brightness = ui.slider(254, (config.rearBrightness ?: 128).coerceIn(1, 255) - 1).apply {
            ui.enable(this, !config.rearBrightnessAuto)
            showLevel(config.rearBrightnessAuto, progress)
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(bar: SeekBar?, value: Int, fromUser: Boolean) = showLevel(false, value)
                override fun onStartTrackingTouch(bar: SeekBar?) = Unit
                override fun onStopTrackingTouch(bar: SeekBar?) {
                    val level = (bar?.progress ?: return) + 1
                    update { it.copy(rearBrightness = level) }
                    brightnessChanged()
                }
            })
        }
        val auto = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            addView(ui.text(getString(R.string.back_auto), 14f, colour = ui.inkSoft).apply { layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply { marginEnd = ui.dp(8) } })
            addView(
                ui.switch(config.rearBrightnessAuto) { on ->
                    // Manual takes the slider's level at once, so turning auto off never leaves the
                    // rear at whatever auto had it on.
                    update { it.copy(rearBrightnessAuto = on, rearBrightness = brightness.progress + 1) }
                    ui.enable(brightness, !on)
                    showLevel(on, brightness.progress)
                    brightnessChanged()
                },
            )
        }
        addView(ui.row(ui.text(getString(R.string.back_brightness), 15f, bold = true), auto).apply { setPadding(0, ui.dp(12), 0, 0) })
        addView(brightness)

        val steps = ((PetConfig.UI_SCALE_MAX - PetConfig.UI_SCALE_MIN) / PetConfig.UI_SCALE_STEP).roundToInt()
        val scaleAt = { p: Int -> ((PetConfig.UI_SCALE_MIN + p * PetConfig.UI_SCALE_STEP) * 10).roundToInt() / 10f }
        val value = ui.pill("", ui.surface)
        val showUi = { v: Float -> value.text = "${"%.1f".format(v)}\u00D7"; preview.menuScale = v }
        showUi(PetConfig.clampUiScale(config.rearUiScale))
        addView(ui.row(ui.text(getString(R.string.back_menu_size), 15f, bold = true), value).apply { setPadding(0, ui.dp(14), 0, 0) })
        addView(ui.note(getString(R.string.back_menu_size_note)))
        addView(
            ui.slider(steps, ((PetConfig.clampUiScale(config.rearUiScale) - PetConfig.UI_SCALE_MIN) / PetConfig.UI_SCALE_STEP).roundToInt()).apply {
                setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                    override fun onProgressChanged(bar: SeekBar?, value: Int, fromUser: Boolean) = showUi(scaleAt(value))
                    override fun onStartTrackingTouch(bar: SeekBar?) = Unit
                    override fun onStopTrackingTouch(bar: SeekBar?) {
                        val scale = scaleAt(bar?.progress ?: return)
                        update { it.copy(rearUiScale = scale) }
                        sendBroadcast(
                            Intent(RearActivity.ACTION_UI_SCALE).setPackage(packageName).putExtra(RearActivity.EXTRA_UI_SCALE, scale),
                        )
                    }
                })
            },
        )
    }

    /** Puts the pet on the rear. This activity is in front, so the start is an ordinary foreground one. */
    private fun showOnBack() {
        update { it.copy(showOnBack = true) }
        PetService.start(applicationContext)
        WeatherPoll.nudge()
        render()
    }

    /**
     * Takes the pet off the rear and keeps it off: the service and its watchdog stopped, boot no
     * longer bringing it back. HyperOS shows its own rear screen again by itself.
     */
    private fun removeFromBack() {
        update { it.copy(showOnBack = false) }
        PetService.stop(applicationContext)
        host.hide()
        // A watchdog placement already in flight when the service stopped can land after the first hide.
        window.decorView.postDelayed({ host.hide() }, HIDE_SETTLE_MS)
        Toast.makeText(this, R.string.toast_removed, Toast.LENGTH_SHORT).show()
        render()
    }

    private fun brightnessChanged() {
        sendBroadcast(Intent(RearActivity.ACTION_BRIGHTNESS).setPackage(packageName))
    }

    /**
     * Where the camera's viewfinder is on the front screen, and how it is shown on the back. The
     * band is told to the service each time an edge is let go, so a viewfinder already on the
     * back follows it: the way to set it is to watch the back while moving these.
     */
    private fun viewfinderCard(): View = ui.card(ui.peach, getString(R.string.viewfinder_title)).apply {
        addView(
            ui.text(getString(R.string.viewfinder_note), 13f, colour = ui.inkSoft),
        )
        val (top, bottom) = config.viewfinderBand()
        val minSpan = (PetConfig.VIEWFINDER_MIN_SPAN * VIEWFINDER_STEPS).roundToInt()
        val topValue = ui.pill("", ui.surface)
        val bottomValue = ui.pill("", ui.surface)
        val topBar = ui.slider(VIEWFINDER_STEPS, (top * VIEWFINDER_STEPS).roundToInt())
        val bottomBar = ui.slider(VIEWFINDER_STEPS, (bottom * VIEWFINDER_STEPS).roundToInt())
        // The camera app on the front with the band marked, and the back as the mirror would lay that band out.
        val front = FrontPreview(context, ui.frame, ui.accent)
        val back = RearPreview(context, ui.frame)
        var fill = config.viewfinderFill
        addView(
            LinearLayout(context).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
                setPadding(0, ui.dp(14), 0, 0)
                addView(
                    LinearLayout(context).apply { orientation = LinearLayout.VERTICAL; addView(front); addView(ui.caption(getString(R.string.viewfinder_front))) },
                    LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 0.3f).apply { marginEnd = ui.dp(14) },
                )
                addView(
                    LinearLayout(context).apply { orientation = LinearLayout.VERTICAL; addView(back); addView(ui.caption(getString(R.string.viewfinder_back))) },
                    LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 0.7f),
                )
            },
        )
        val label = {
            val t = topBar.progress.toFloat() / VIEWFINDER_STEPS
            val b = bottomBar.progress.toFloat() / VIEWFINDER_STEPS
            topValue.text = "${"%.1f".format(t * 100f)}%"
            bottomValue.text = "${"%.1f".format(b * 100f)}%"
            front.band = t to b
            back.mirror = Triple(t, b, fill)
        }
        val store = {
            update {
                it.copy(
                    viewfinderTop = topBar.progress.toFloat() / VIEWFINDER_STEPS,
                    viewfinderBottom = bottomBar.progress.toFloat() / VIEWFINDER_STEPS,
                )
            }
            viewfinderChanged()
        }
        // Each edge pushes the other ahead of it, so the band is never thinner than its least.
        val listener = { moved: SeekBar, other: SeekBar, isTop: Boolean ->
            object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(bar: SeekBar?, value: Int, fromUser: Boolean) {
                    if (!fromUser) return
                    if (isTop) {
                        if (value > VIEWFINDER_STEPS - minSpan) moved.progress = VIEWFINDER_STEPS - minSpan
                        if (other.progress < moved.progress + minSpan) other.progress = moved.progress + minSpan
                    } else {
                        if (value < minSpan) moved.progress = minSpan
                        if (other.progress > moved.progress - minSpan) other.progress = moved.progress - minSpan
                    }
                    label()
                }
                override fun onStartTrackingTouch(bar: SeekBar?) = Unit
                override fun onStopTrackingTouch(bar: SeekBar?) = store()
            }
        }
        topBar.setOnSeekBarChangeListener(listener(topBar, bottomBar, true))
        bottomBar.setOnSeekBarChangeListener(listener(bottomBar, topBar, false))
        label()
        addView(ui.row(ui.text(getString(R.string.viewfinder_top), 15f, bold = true), topValue).apply { setPadding(0, ui.dp(14), 0, 0) })
        addView(topBar)
        addView(ui.row(ui.text(getString(R.string.viewfinder_bottom), 15f, bold = true), bottomValue).apply { setPadding(0, ui.dp(6), 0, 0) })
        addView(bottomBar)
        addView(
            ui.row(
                LinearLayout(context).apply {
                    orientation = LinearLayout.VERTICAL
                    addView(ui.text(getString(R.string.viewfinder_fill), 15f, bold = true))
                    addView(ui.note(getString(R.string.viewfinder_fill_note)))
                },
                ui.switch(config.viewfinderFill) { on ->
                    fill = on
                    update { it.copy(viewfinderFill = on) }
                    label()
                    viewfinderChanged()
                },
            ).apply { setPadding(0, ui.dp(8), 0, ui.dp(16)) },
        )
        addView(
            ui.button(getString(R.string.viewfinder_reset), filled = false) {
                update {
                    it.copy(
                        viewfinderTop = PetConfig.VIEWFINDER_TOP_DEFAULT,
                        viewfinderBottom = PetConfig.VIEWFINDER_BOTTOM_DEFAULT,
                    )
                }
                viewfinderChanged()
                render()
            },
        )
    }

    private fun previewParams() =
        LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply { topMargin = ui.dp(14) }

    private fun viewfinderChanged() {
        sendBroadcast(Intent(PetService.ACTION_VIEWFINDER_CHANGED).setPackage(packageName))
    }

    private fun stepRow(step: Setup.Step): View {
        val badge = when (step.satisfied) {
            true -> ui.badge("\u2713", ui.goodSoft, ui.good)
            false -> ui.badge("!", ui.warnSoft, ui.warn)
            null -> ui.badge("i", ui.lavender, ui.accent)
        }
        return LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(ui.dp(8), ui.dp(12), ui.dp(4), ui.dp(12))
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                marginStart = -ui.dp(8)
                marginEnd = -ui.dp(4)
            }
            addView(badge)
            addView(
                LinearLayout(context).apply {
                    orientation = LinearLayout.VERTICAL
                    setPadding(ui.dp(14), ui.dp(2), ui.dp(8), 0)
                    addView(ui.text(step.title, 15.5f, bold = true))
                    addView(ui.note(step.why))
                },
                LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f),
            )
            if (step.open != null) {
                addView(ui.text("\u203A", 24f, colour = ui.inkSoft).apply {
                    layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply { gravity = Gravity.CENTER_VERTICAL }
                })
                background = ui.pressable(ui.rounded(Color.TRANSPARENT, 16), mask = ui.rounded(Color.WHITE, 16))
                isClickable = true
                setOnClickListener { open(step) }
            }
        }
    }

    private fun open(step: Setup.Step) {
        try {
            startActivity(step.open!!())
        } catch (e: ActivityNotFoundException) {
            Toast.makeText(this, R.string.toast_cannot_open, Toast.LENGTH_SHORT).show()
        }
    }

    private fun update(change: (PetConfig) -> PetConfig) {
        config = change(config)
        ConfigStore.save(this, config)
    }

    private companion object {
        const val FIX_TIMEOUT_MS = 15_000L
        const val HIDE_SETTLE_MS = 1_500L
        const val REQUEST_LOCATION = 4118
        /** The viewfinder's edges move in thousandths of the screen's height: 2.6 px on this phone. */
        const val VIEWFINDER_STEPS = 1000
    }
}
