package lamginx.reartama.ui

import android.app.Activity
import android.app.KeyguardManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.Bundle
import android.text.InputFilter
import android.text.InputType
import android.view.Gravity
import android.view.ViewGroup
import android.view.WindowManager
import android.view.inputmethod.EditorInfo
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import lamginx.reartama.R
import lamginx.reartama.rear.RearActivity
import lamginx.reartama.service.TextEntry

/**
 * The front-screen box for text a game field asked for. The rear display has no keyboard, so
 * the pet's page sends the request to the app and this dialog answers it. It holds no request of
 * its own: it asks the service for the pending one on creation, and the answer goes back as a
 * package-scoped broadcast with the id it was shown for.
 *
 * Exported because HyperOS denies the shell's START_ANY_ACTIVITY on a non-exported target (the
 * same reason as RearActivity); it only ever shows what the app's own service sends it.
 */
class TextEntryActivity : Activity() {
    private var request: TextEntry.Request? = null
    private var answered = false
    /** A cancel that came before the request it cancels; that request must not be shown. */
    private var cancelledId: String? = null
    /** The request whose keyguard dismissal was already asked for, so it is asked once. */
    private var keyguardAskedFor: String? = null
    private lateinit var title: TextView
    private lateinit var field: EditText
    private lateinit var done: Button

    private val receiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            when (intent.action) {
                RearActivity.ACTION_TEXT_PENDING -> {
                    val json = intent.getStringExtra(RearActivity.EXTRA_JSON)
                    if (json == null) {
                        // Nothing is pending any more: there is nothing to type for.
                        finish()
                        return
                    }
                    val r = TextEntry.Request.parse(json) ?: return
                    if (r.id == cancelledId) {
                        cancelledId = null
                        finish()
                        return
                    }
                    show(r)
                }
                RearActivity.ACTION_TEXT_CANCEL -> {
                    // The game moved on: close without answering.
                    val id = intent.getStringExtra(RearActivity.EXTRA_TEXT_ID) ?: return
                    val shown = request
                    if (shown == null) {
                        cancelledId = id
                    } else if (id == shown.id) {
                        answered = true
                        finish()
                    }
                }
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setShowWhenLocked(true)
        setTurnScreenOn(true)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        window.setSoftInputMode(
            WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE or WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE,
        )
        setFinishOnTouchOutside(false)
        setContentView(buildView(), ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))

        registerReceiver(
            receiver,
            IntentFilter().apply { addAction(RearActivity.ACTION_TEXT_PENDING); addAction(RearActivity.ACTION_TEXT_CANCEL) },
            Context.RECEIVER_NOT_EXPORTED,
        )
        askForRequest()
    }

    private fun askForRequest() {
        sendBroadcast(Intent(RearActivity.ACTION_TEXT_PENDING_ASK).setPackage(packageName))
    }

    // A newer request starts the box again (singleTop): ask for what is pending now.
    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        askForRequest()
    }

    private fun buildView(): LinearLayout {
        val pad = (16 * resources.displayMetrics.density).toInt()
        title = TextView(this).apply { textSize = 16f }
        field = EditText(this).apply {
            setSingleLine(true)
            imeOptions = EditorInfo.IME_ACTION_DONE
            setOnEditorActionListener { _, actionId, _ ->
                if (actionId == EditorInfo.IME_ACTION_DONE) { answer(true); true } else false
            }
        }
        val cancel = Button(this).apply { setText(R.string.text_entry_cancel); setOnClickListener { answer(false) } }
        done = Button(this).apply { setText(R.string.text_entry_done); setOnClickListener { answer(true) } }
        val buttons = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.END
            addView(cancel)
            addView(done)
        }
        return LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(pad, pad, pad, pad)
            addView(title)
            addView(field, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
            addView(buttons, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        }
    }

    private fun show(r: TextEntry.Request) {
        val first = request == null || request?.id != r.id
        request = r
        cancelledId = null
        title.text = r.prompt.ifEmpty { getString(R.string.text_entry_title) }
        field.hint = r.placeholder
        field.inputType = if (r.numeric) InputType.TYPE_CLASS_NUMBER else InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS
        field.filters = arrayOf(InputFilter.LengthFilter(TextEntry.limit(r.maxLength)))
        if (first) {
            field.setText(r.value)
            field.setSelection(field.text.length)
        }
        dismissKeyguardThenKeyboard(r.id)
    }

    // A secure lock screen would hide the keyboard's field: ask to be unlocked first (the user
    // confirms on the front), and raise the keyboard once it is. Asked once per request, and the
    // callbacks act only while that request is still the one shown.
    private fun dismissKeyguardThenKeyboard(id: String) {
        val kg = getSystemService(KeyguardManager::class.java)
        if (kg != null && kg.isKeyguardLocked && kg.isKeyguardSecure) {
            if (keyguardAskedFor == id) return
            keyguardAskedFor = id
            kg.requestDismissKeyguard(this, object : KeyguardManager.KeyguardDismissCallback() {
                override fun onDismissSucceeded() { if (request?.id == id) focusField() }
                override fun onDismissCancelled() { if (request?.id == id) answer(false) }
            })
        } else focusField()
    }

    private fun focusField() {
        field.requestFocus()
        window.setSoftInputMode(
            WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE or WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE,
        )
    }

    private fun answer(ok: Boolean) {
        val r = request
        if (answered || r == null) { finish(); return }
        answered = true
        val text = if (ok) TextEntry.clean(field.text.toString(), r.maxLength) else ""
        sendBroadcast(
            Intent(RearActivity.ACTION_TEXT_RESULT).setPackage(packageName)
                .putExtra(RearActivity.EXTRA_TEXT_ID, r.id)
                .putExtra(RearActivity.EXTRA_TEXT_OK, ok)
                .putExtra(RearActivity.EXTRA_TEXT, text),
        )
        finish()
    }

    @Deprecated("Back counts as Cancel")
    override fun onBackPressed() = answer(false)

    override fun onStop() {
        // Left for something else (home, another app): the field on the rear stays unanswered
        // otherwise, so this is a cancel.
        if (!isFinishing && !isChangingConfigurations) answer(false)
        super.onStop()
    }

    override fun onDestroy() {
        runCatching { unregisterReceiver(receiver) }
        super.onDestroy()
    }
}
