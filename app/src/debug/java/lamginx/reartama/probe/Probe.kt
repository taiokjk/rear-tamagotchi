package lamginx.reartama.probe

import android.app.Activity
import android.app.ActivityOptions
import android.app.Presentation
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.hardware.display.DisplayManager
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.PowerManager
import android.util.Log
import android.view.Gravity
import android.view.View
import android.view.WindowManager
import android.widget.TextView
import lamginx.reartama.Panel
import lamginx.reartama.rear.RearActivity

/**
 * THROWAWAY: what an ordinary app (no Shizuku, no shell) may do to the rear display. Every op
 * runs in the app's own process under its own uid; adb only delivers the intent that asks.
 *
 *   am start -n lamginx.reartama.dev/lamginx.reartama.probe.ProbeActivity --es op start
 *   am broadcast -n lamginx.reartama.dev/lamginx.reartama.probe.ProbeReceiver --es op overlay
 */
object Probe {
    const val TAG = "ReartamaProbe"

    private var overlay: View? = null
    private var overlayWm: WindowManager? = null
    private var presentation: Presentation? = null
    private val main = Handler(Looper.getMainLooper())
    var rearActivity: Activity? = null
    private var value = -1f

    private fun rearWindow(body: (android.view.Window) -> Unit) {
        val a = rearActivity ?: run { Log.w(TAG, "no rear activity"); return }
        body(a.window)
        Log.i(TAG, "applied to the rear window (value=$value)")
    }

    fun run(context: Context, op: String, from: String, v: Float = -1f) {
        value = v
        Log.i(TAG, "op=$op from=$from")
        main.post {
            try {
                when (op) {
                    "start" -> start(context, RearActivity::class.java)
                    "start_probe" -> start(context, ProbeRearActivity::class.java)
                    "overlay" -> overlay(context, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY)
                    "overlay_off" -> overlayOff()
                    "presentation" -> presentation(context)
                    "presentation_off" -> { presentation?.dismiss(); presentation = null; Log.i(TAG, "presentation dismissed") }
                    "wake" -> wake(context, rearContext = true)
                    "poke" -> poke(context, times = 7)
                    "hold" -> wake(context, rearContext = true, holdMs = 25_000)
                    "hold_nowake" -> wake(context, rearContext = true, holdMs = 25_000, causeWake = false)
                    "wake_plain" -> wake(context, rearContext = false)
                    "keep_on" -> rearWindow { it.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON) }
                    "keep_off" -> rearWindow { it.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON) }
                    "bright" -> rearWindow { w -> w.attributes = w.attributes.apply { screenBrightness = value } }
                    "finish" -> { rearActivity?.finish(); Log.i(TAG, "finish asked") }
                    "state" -> Log.i(TAG, "rear state=${rear(context).state} activity=${rearActivity != null}")
                    else -> Log.w(TAG, "unknown op $op")
                }
            } catch (e: Throwable) {
                Log.e(TAG, "op=$op THREW ${e.javaClass.simpleName}: ${e.message}", e)
            }
        }
    }

    private fun rear(context: Context) =
        context.getSystemService(DisplayManager::class.java).getDisplay(Panel.DISPLAY_ID)
            ?: error("no display ${Panel.DISPLAY_ID}")

    private fun start(context: Context, target: Class<*>) {
        val intent = Intent(context, target).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK).putExtra("state", "{}")
        context.startActivity(intent, ActivityOptions.makeBasic().setLaunchDisplayId(Panel.DISPLAY_ID).toBundle())
        Log.i(TAG, "startActivity(${target.simpleName}) on display ${Panel.DISPLAY_ID} returned without throwing")
    }

    private fun label(context: Context, text: String, colour: Int) = TextView(context).apply {
        this.text = text
        textSize = 28f
        gravity = Gravity.CENTER
        setTextColor(Color.WHITE)
        setBackgroundColor(colour)
    }

    private fun overlay(context: Context, type: Int) {
        overlayOff()
        val ctx = context.applicationContext.createDisplayContext(rear(context)).createWindowContext(type, null)
        val wm = ctx.getSystemService(WindowManager::class.java)
        val view = label(ctx, "PROBE overlay", Color.rgb(0x10, 0x60, 0xC0))
        view.addOnAttachStateChangeListener(object : View.OnAttachStateChangeListener {
            override fun onViewAttachedToWindow(v: View) { Log.i(TAG, "overlay attached, display=${v.display?.displayId}") }
            override fun onViewDetachedFromWindow(v: View) { Log.i(TAG, "overlay detached") }
        })
        view.setOnClickListener { Log.i(TAG, "overlay TAPPED") }
        val lp = WindowManager.LayoutParams(
            WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.MATCH_PARENT, type,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN or
                WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
            PixelFormat.OPAQUE,
        ).apply { layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS }
        wm.addView(view, lp)
        overlay = view
        overlayWm = wm
        Log.i(TAG, "overlay addView returned without throwing")
    }

    private fun overlayOff() {
        val v = overlay ?: return
        runCatching { overlayWm?.removeViewImmediate(v) }
        overlay = null
        overlayWm = null
        Log.i(TAG, "overlay removed")
    }

    private fun presentation(context: Context) {
        presentation?.dismiss()
        val p = Presentation(context, rear(context))
        p.setContentView(label(p.context, "PROBE presentation", Color.rgb(0x10, 0x80, 0x30)))
        p.show()
        presentation = p
        Log.i(TAG, "presentation shown, display=${p.display?.displayId}")
    }

    /** A screen lock taken and let go with ON_AFTER_RELEASE: does that restart the rear's timeout? */
    @Suppress("DEPRECATION")
    private fun poke(context: Context, times: Int) {
        if (times <= 0) { Log.i(TAG, "poking over, rear state=${rear(context).state}"); return }
        val pm = context.applicationContext.createDisplayContext(rear(context)).getSystemService(PowerManager::class.java)
        val lock = pm.newWakeLock(
            PowerManager.SCREEN_BRIGHT_WAKE_LOCK or PowerManager.ON_AFTER_RELEASE, "reartama:poke",
        )
        lock.acquire()
        lock.release()
        Log.i(TAG, "poked ($times left), rear state=${rear(context).state}")
        main.postDelayed({ poke(context, times - 1) }, 6_000)
    }

    @Suppress("DEPRECATION")
    private fun wake(context: Context, rearContext: Boolean, holdMs: Long = 3_000, causeWake: Boolean = true) {
        val ctx = if (rearContext) context.applicationContext.createDisplayContext(rear(context)) else context.applicationContext
        val pm = ctx.getSystemService(PowerManager::class.java)
        val lock = pm.newWakeLock(
            PowerManager.SCREEN_BRIGHT_WAKE_LOCK or (if (causeWake) PowerManager.ACQUIRE_CAUSES_WAKEUP else 0), "reartama:probe",
        )
        lock.acquire(holdMs)
        Log.i(TAG, "wake lock acquired (rearContext=$rearContext), rear state=${rear(context).state}")
        main.postDelayed({ Log.i(TAG, "1.5 s after the wake lock: rear state=${rear(context).state}") }, 1_500)
    }
}

class ProbeActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(TextView(this).apply { text = "probe"; textSize = 24f })
        handle(intent)
    }

    override fun onNewIntent(intent: Intent) { super.onNewIntent(intent); handle(intent) }

    private fun handle(intent: Intent) {
        val op = intent.getStringExtra("op") ?: return
        // After the first frame: a start asked for before the activity is resumed is not a foreground one.
        window.decorView.postDelayed({ Probe.run(this, op, "activity") }, 800)
    }
}

class ProbeRearActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.attributes = window.attributes.apply {
            layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS
        }
        setContentView(
            TextView(this).apply {
                text = "PROBE activity"
                textSize = 28f
                gravity = Gravity.CENTER
                setTextColor(Color.WHITE)
                setBackgroundColor(Color.rgb(0xA0, 0x30, 0x30))
            },
        )
        Probe.rearActivity = this
        Log.i(Probe.TAG, "ProbeRearActivity created on display ${display?.displayId}")
    }

    override fun onStop() { Log.i(Probe.TAG, "ProbeRearActivity stopped"); super.onStop() }

    override fun onConfigurationChanged(newConfig: android.content.res.Configuration) {
        super.onConfigurationChanged(newConfig)
        Log.i(Probe.TAG, "ProbeRearActivity config changed, now on display ${display?.displayId}")
    }

    override fun onResume() {
        super.onResume()
        Log.i(Probe.TAG, "ProbeRearActivity resumed on display ${display?.displayId}")
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        if (intent.getBooleanExtra("finish", false)) finish()
    }

    override fun onDestroy() {
        if (Probe.rearActivity === this) Probe.rearActivity = null
        Log.i(Probe.TAG, "ProbeRearActivity destroyed")
        super.onDestroy()
    }
}

class ProbeReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        Probe.run(context, intent.getStringExtra("op") ?: return, "receiver", intent.getFloatExtra("v", -1f))
    }
}
