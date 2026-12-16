package lamginx.reartama.ui

import android.Manifest
import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationManager
import android.graphics.Color
import android.os.Bundle
import android.os.CancellationSignal
import android.text.Editable
import android.text.TextWatcher
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.CheckBox
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.RadioButton
import android.widget.RadioGroup
import android.widget.ScrollView
import android.widget.SeekBar
import android.widget.TextView
import android.widget.Toast
import lamginx.reartama.BuildConfig
import lamginx.reartama.data.ConfigStore
import lamginx.reartama.data.PetConfig
import lamginx.reartama.data.TemperatureUnit
import lamginx.reartama.rear.RearActivity
import lamginx.reartama.rear.ShizukuBridge
import lamginx.reartama.service.PetService
import lamginx.reartama.service.WeatherPoll
import kotlin.concurrent.thread
import kotlin.math.roundToInt

/** The front-screen setup app: permission rows, then the few choices the pet needs. */
class MainActivity : Activity() {

    private lateinit var content: LinearLayout
    private lateinit var config: PetConfig
    private lateinit var bridge: ShizukuBridge
    private var locationAsked = false
    private var shizuku = ShizukuBridge.Status(running = false, granted = false, rearDisplayId = -1)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        config = ConfigStore.load(this)
        bridge = ShizukuBridge(applicationContext)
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

        shizuku = bridge.status()
        askForLocationIfNeeded()
        refreshFix()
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
                            setOnClickListener {
                                update { it.copy(temperatureUnit = unit) }
                                sendBroadcast(Intent(PetService.ACTION_UNIT_CHANGED).setPackage(packageName))
                            }
                        },
                    )
                }
            },
        )

        content.addView(text("Rear brightness", 16f, bold = true).apply { setPadding(0, dp(16), 0, 0) })
        val brightness = SeekBar(this).apply {
            max = 254
            progress = (config.rearBrightness ?: 128).coerceIn(1, 255) - 1
            isEnabled = shizuku.ready && !config.rearBrightnessAuto
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(bar: SeekBar?, value: Int, fromUser: Boolean) = Unit
                override fun onStartTrackingTouch(bar: SeekBar?) = Unit
                override fun onStopTrackingTouch(bar: SeekBar?) {
                    val level = (bar?.progress ?: return) + 1
                    update { it.copy(rearBrightness = level) }
                    thread { bridge.setRearBrightness(level) }
                }
            })
        }
        content.addView(
            CheckBox(this).apply {
                this.text = "Auto"
                isChecked = config.rearBrightnessAuto
                isEnabled = shizuku.ready
                setOnCheckedChangeListener { _, auto ->
                    update { it.copy(rearBrightnessAuto = auto) }
                    brightness.isEnabled = !auto
                    val level = brightness.progress + 1
                    // Manual takes the slider's level at once, so unticking never leaves the
                    // rear at whatever auto had it on.
                    thread { if (auto) bridge.setRearBrightnessAuto(true) else bridge.setRearBrightness(level) }
                }
            },
        )
        content.addView(brightness)

        val steps = ((PetConfig.UI_SCALE_MAX - PetConfig.UI_SCALE_MIN) / PetConfig.UI_SCALE_STEP).roundToInt()
        val scaleAt = { p: Int -> ((PetConfig.UI_SCALE_MIN + p * PetConfig.UI_SCALE_STEP) * 10).roundToInt() / 10f }
        val uiLabel = text("", 16f, bold = true).apply { setPadding(0, dp(16), 0, 0) }
        val showUi = { v: Float -> uiLabel.text = "Rear menu size: ${"%.1f".format(v)}\u00D7" }
        showUi(PetConfig.clampUiScale(config.rearUiScale))
        content.addView(uiLabel)
        content.addView(text("How big menus and popups are on the back. The room and pet keep their size.", 13f, colour = Color.GRAY))
        content.addView(
            SeekBar(this).apply {
                max = steps
                progress = ((PetConfig.clampUiScale(config.rearUiScale) - PetConfig.UI_SCALE_MIN) / PetConfig.UI_SCALE_STEP).roundToInt()
                setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                    override fun onProgressChanged(bar: SeekBar?, value: Int, fromUser: Boolean) = showUi(scaleAt(value))
                    override fun onStartTrackingTouch(bar: SeekBar?) = Unit
                    override fun onStopTrackingTouch(bar: SeekBar?) {
                        val ui = scaleAt(bar?.progress ?: return)
                        update { it.copy(rearUiScale = ui) }
                        sendBroadcast(
                            Intent(RearActivity.ACTION_UI_SCALE).setPackage(packageName).putExtra(RearActivity.EXTRA_UI_SCALE, ui),
                        )
                    }
                })
            },
        )

        addViewfinderSettings()

        content.addView(
            Button(this).apply {
                this.text = "Show on back"
                isEnabled = shizuku.ready
                setOnClickListener { showOnBack() }
            },
        )

        content.addView(
            Button(this).apply {
                this.text = "Restore original rear display"
                setOnClickListener { restoreOriginal() }
            },
        )
        content.addView(
            text(
                "Takes the pet off the back and keeps it off, and brings back Xiaomi's own " +
                    "rear-screen app. \"Show on back\" puts the pet back.",
                13f, colour = Color.GRAY,
            ),
        )

        if (BuildConfig.DEBUG) {
            content.addView(
                Button(this).apply {
                    this.text = "Place now"
                    isEnabled = shizuku.ready
                    setOnClickListener { thread { bridge.place("{}", bridge.rearDisplayId(), true) } }
                },
            )
        }
    }

    /**
     * Puts the pet on the rear. Xiaomi's rear-screen app takes the display back while it runs, so
     * if "Restore original rear display" brought it back, it is moved out of the way again first.
     */
    private fun showOnBack() {
        update { it.copy(showOnBack = true) }
        thread {
            if (Setup.xiaomiRearAppInstalled(packageManager) == true && bridge.setXiaomiRearApp(installed = false) != true) {
                runOnUiThread { Toast.makeText(this, "Could not move Xiaomi's rear-screen app out of the way.", Toast.LENGTH_SHORT).show() }
            }
            PetService.start(applicationContext)
            WeatherPoll.nudge()
            runOnUiThread { render() }
        }
    }

    /**
     * Takes the pet off the rear and keeps it off (the service and its watchdog stopped, the
     * shell's keep-alive stood down, boot no longer bringing it back), then brings HyperOS's own
     * rear-screen app back. Without Shizuku only the first part can happen; the toast says so.
     */
    private fun restoreOriginal() {
        update { it.copy(showOnBack = false) }
        PetService.stop(applicationContext)
        val reachable = shizuku.ready
        thread {
            var hidden = bridge.hideAndWait()
            // A watchdog placement already in flight when the service stopped can land after the
            // first hide (place() clears the shell's hidden flag); a second one settles it.
            Thread.sleep(HIDE_SETTLE_MS)
            hidden = bridge.hideAndWait() || hidden
            val restored = reachable && bridge.restoreXiaomiRearApp()
            runOnUiThread {
                val msg = when {
                    restored -> "Original rear display restored."
                    hidden -> "The pet is off the back, but Xiaomi's rear-screen app could not be restored."
                    else -> "The pet window was closed, but Shizuku was not reachable: start Shizuku and tap this again."
                }
                Toast.makeText(this, msg, Toast.LENGTH_LONG).show()
                render()
            }
        }
    }

    private fun onXiaomiRearTapped() {
        val hidden = Setup.xiaomiRearAppInstalled(packageManager) == false
        thread {
            val done = bridge.setXiaomiRearApp(installed = hidden)
            runOnUiThread {
                if (done != true) Toast.makeText(this, "Could not change Xiaomi's rear-screen app.", Toast.LENGTH_SHORT).show()
                render()
            }
        }
    }

    /** Allowed from shell when Shizuku is there, which spares the trip to Settings; otherwise Settings. */
    private fun onOverlayTapped(step: Setup.Step) {
        if (step.satisfied == true || !shizuku.ready) { open(step); return }
        thread {
            val allowed = bridge.allowOverlay()
            runOnUiThread { if (allowed) render() else open(step) }
        }
    }

    /**
     * Where the camera's viewfinder is on the front screen, and how it is shown on the back. The
     * band is told to the service each time an edge is let go, so a viewfinder already on the
     * back follows it: the way to set it is to watch the back while moving these.
     */
    private fun addViewfinderSettings() {
        content.addView(text("Camera viewfinder on the back", 16f, bold = true).apply { setPadding(0, dp(16), 0, 0) })
        content.addView(
            text(
                "A button over the camera app shows this part of the front screen on the back: " +
                    "from the top edge to the bottom edge below, as shares of the screen's height. " +
                    "Swiping down from the top edge of the back shows the whole front screen instead.",
                13f, colour = Color.GRAY,
            ),
        )
        val (top, bottom) = config.viewfinderBand()
        val minSpan = (PetConfig.VIEWFINDER_MIN_SPAN * VIEWFINDER_STEPS).roundToInt()
        val topLabel = text("", 14f)
        val bottomLabel = text("", 14f)
        val topBar = SeekBar(this).apply { max = VIEWFINDER_STEPS; progress = (top * VIEWFINDER_STEPS).roundToInt() }
        val bottomBar = SeekBar(this).apply { max = VIEWFINDER_STEPS; progress = (bottom * VIEWFINDER_STEPS).roundToInt() }
        val label = {
            topLabel.text = "Top edge: ${"%.1f".format(topBar.progress * 100f / VIEWFINDER_STEPS)}%"
            bottomLabel.text = "Bottom edge: ${"%.1f".format(bottomBar.progress * 100f / VIEWFINDER_STEPS)}%"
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
        content.addView(topLabel)
        content.addView(topBar)
        content.addView(bottomLabel)
        content.addView(bottomBar)
        content.addView(
            CheckBox(this).apply {
                this.text = "Fill the back (crops the picture)"
                isChecked = config.viewfinderFill
                setOnCheckedChangeListener { _, fill ->
                    update { it.copy(viewfinderFill = fill) }
                    viewfinderChanged()
                }
            },
        )
        content.addView(
            Button(this).apply {
                this.text = "Reset viewfinder area"
                setOnClickListener {
                    update {
                        it.copy(
                            viewfinderTop = PetConfig.VIEWFINDER_TOP_DEFAULT,
                            viewfinderBottom = PetConfig.VIEWFINDER_BOTTOM_DEFAULT,
                        )
                    }
                    viewfinderChanged()
                    render()
                }
            },
        )
    }

    private fun viewfinderChanged() {
        sendBroadcast(Intent(PetService.ACTION_VIEWFINDER_CHANGED).setPackage(packageName))
    }

    private fun stepRow(step: Setup.Step): View {
        val tick = when (step.satisfied) {
            true -> "\u2713 "
            false -> "\u25CB "
            null -> "\u2022 "
        }
        // The Shizuku row is always the way in; the rows that run through it wait for it.
        val enabled = step.row == Setup.Row.SHIZUKU || !step.needsShizuku || (shizuku.running && shizuku.granted)
        val tappable = enabled && (step.open != null || step.row == Setup.Row.XIAOMI_REAR)
        return LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(0, dp(12), 0, dp(4))
            alpha = if (enabled) 1f else 0.5f
            addView(text(tick + step.title, 16f, bold = true))
            addView(text(step.why, 13f, colour = Color.GRAY))
            if (tappable) {
                isClickable = true
                setOnClickListener {
                    when (step.row) {
                        Setup.Row.SHIZUKU ->
                            if (shizuku.running && !shizuku.granted) {
                                bridge.requestPermission(this@MainActivity)
                                postDelayed({ render() }, 1_000)
                            } else open(step)
                        Setup.Row.XIAOMI_REAR -> onXiaomiRearTapped()
                        Setup.Row.OVERLAY -> onOverlayTapped(step)
                        else -> open(step)
                    }
                }
            }
        }
    }

    private fun open(step: Setup.Step) {
        try {
            startActivity(step.open!!())
        } catch (e: ActivityNotFoundException) {
            Toast.makeText(this, "Nothing on this phone can open that.", Toast.LENGTH_SHORT).show()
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

    private companion object {
        const val FIX_TIMEOUT_MS = 15_000L
        const val HIDE_SETTLE_MS = 1_500L
        const val REQUEST_LOCATION = 4118
        /** The viewfinder's edges move in thousandths of the screen's height: 2.6 px on this phone. */
        const val VIEWFINDER_STEPS = 1000
    }
}
