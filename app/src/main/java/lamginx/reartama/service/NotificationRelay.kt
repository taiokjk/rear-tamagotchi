package lamginx.reartama.service

import android.app.ActivityOptions
import android.app.KeyguardManager
import android.app.Notification
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.graphics.Bitmap
import android.graphics.Canvas
import android.os.Parcelable
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import android.util.Log
import android.view.Display
import androidx.core.content.ContextCompat
import java.io.File
import lamginx.reartama.rear.RearActivity

/**
 * Carries the phone's notifications to the pet's world (the `:rear` window) by package-scoped
 * broadcast. Needs notification access, granted by the user in Settings.
 *
 * What crosses is small: the app's label, a title, a text, a few expanded lines, a 32 px app
 * icon (as a file under `cacheDir/notice-icons/`, served to the page by the asset loader). Not
 * actions, not the extras bundle. The rear display faces away from the owner, so while the phone
 * is locked a notification that is not public shows only its app, via [NoticePrivacy].
 *
 * The page names a notification only by key, and only a key in [book] is acted on.
 */
class NotificationRelay : NotificationListenerService() {

    private val book = NoticeBook()
    private val seen = NotificationAlert.SeenKeys()
    private var receiverRegistered = false

    private val fromRear = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            when (intent.action) {
                RearActivity.ACTION_NOTIFICATIONS_SYNC -> sendActive()
                RearActivity.ACTION_OPEN_NOTIFICATION -> intent.getStringExtra(RearActivity.EXTRA_NOTIFICATION_KEY)?.let(::open)
                RearActivity.ACTION_DISMISS_NOTIFICATION -> intent.getStringExtra(RearActivity.EXTRA_NOTIFICATION_KEY)?.let(::dismiss)
            }
        }
    }

    override fun onListenerConnected() {
        if (!receiverRegistered) {
            ContextCompat.registerReceiver(
                this, fromRear,
                IntentFilter().apply {
                    addAction(RearActivity.ACTION_NOTIFICATIONS_SYNC)
                    addAction(RearActivity.ACTION_OPEN_NOTIFICATION)
                    addAction(RearActivity.ACTION_DISMISS_NOTIFICATION)
                },
                ContextCompat.RECEIVER_NOT_EXPORTED,
            )
            receiverRegistered = true
        }
        // What is on the front already is not news (no wake, no first-arrival), but it is what the
        // carousel should hold, and an alert-once update of it is not news either.
        runCatching { activeNotifications }.getOrNull()?.let { all ->
            seen.seed(all.map { it.key })
            for (sbn in all) toNotice(sbn)?.let { book.accept(it, 0L) }
        }
        sendActive()
    }

    override fun onListenerDisconnected() {
        stopReceiving()
        // HyperOS can drop the binding with access still granted; ask for it back.
        runCatching { requestRebind(ComponentName(this, NotificationRelay::class.java)) }
    }

    override fun onDestroy() {
        stopReceiving()
        super.onDestroy()
    }

    private fun stopReceiving() {
        if (receiverRegistered) runCatching { unregisterReceiver(fromRear) }
        receiverRegistered = false
    }

    override fun onNotificationPosted(sbn: StatusBarNotification) {
        // Before any filter: the filters drop ongoing posts, and a player's first post after it
        // pauses must still be known as an update of something seen.
        val seenBefore = seen.see(sbn.key)
        val verdict = verdict(sbn, seenBefore)
        if (verdict == NotificationAlert.Verdict.DROP) return
        val notice = toNotice(sbn) ?: return
        if (!book.accept(notice, android.os.SystemClock.elapsedRealtime())) return

        // The rear is lit for what would make the front alert; a quieter one waits in the world.
        if (verdict == NotificationAlert.Verdict.WAKE) {
            sendBroadcast(Intent(ACTION_WAKE_REAR).setPackage(packageName))
        }
        sendBroadcast(
            Intent(RearActivity.ACTION_NOTIFICATION).setPackage(packageName)
                .putExtra(RearActivity.EXTRA_JSON, notice.toJson()),
        )
    }

    override fun onNotificationRemoved(sbn: StatusBarNotification) {
        seen.forget(sbn.key)
        if (!book.remove(sbn.key)) return
        sendBroadcast(
            Intent(RearActivity.ACTION_NOTIFICATION_REMOVED).setPackage(packageName)
                .putExtra(RearActivity.EXTRA_NOTIFICATION_KEY, sbn.key),
        )
    }

    /** Everything held that is still on the front; the page replaces what it knows with this. */
    private fun sendActive() {
        runCatching { activeNotifications }.getOrNull()?.let { all -> book.prune(all.map { it.key }.toSet()) }
        sendBroadcast(
            Intent(RearActivity.ACTION_NOTIFICATIONS_ACTIVE).setPackage(packageName)
                .putExtra(RearActivity.EXTRA_JSON, Notice.listJson(book.all())),
        )
    }

    private fun verdict(sbn: StatusBarNotification, seenBefore: Boolean): NotificationAlert.Verdict {
        val n = sbn.notification
        val ranking = Ranking()
        val ranked = runCatching { currentRanking?.getRanking(sbn.key, ranking) }.getOrNull() == true
        return NotificationAlert.verdict(
            media = isMedia(n),
            importance = if (ranked) ranking.importance else null,
            matchesFilter = if (ranked) ranking.matchesInterruptionFilter() else null,
            onlyAlertOnce = n.flags and Notification.FLAG_ONLY_ALERT_ONCE != 0,
            seenBefore = seenBefore,
        )
    }

    private fun isMedia(n: Notification) =
        n.extras.containsKey(Notification.EXTRA_MEDIA_SESSION) || n.category == Notification.CATEGORY_TRANSPORT

    /** The notice for [sbn], or null when it is not news for the pet's world. */
    private fun toNotice(sbn: StatusBarNotification): Notice? {
        val n = sbn.notification
        if (sbn.key.length > Notice.MAX_KEY || !sbn.isClearable || isMedia(n)) return null
        when (n.category) {
            Notification.CATEGORY_SERVICE, Notification.CATEGORY_PROGRESS -> return null
        }
        val extras = n.extras
        val title = extras.getCharSequence(Notification.EXTRA_TITLE)?.toString().orEmpty()
        val text = extras.getCharSequence(Notification.EXTRA_TEXT)?.toString().orEmpty()
        val show = NoticeFilter.show(
            ongoing = sbn.isOngoing,
            groupSummary = n.flags and Notification.FLAG_GROUP_SUMMARY != 0,
            pkg = sbn.packageName,
            ownPkg = packageName,
            title = title,
            text = text,
        )
        if (!show) return null

        val locked = getSystemService(KeyguardManager::class.java)?.isKeyguardLocked != false
        val content = NoticePrivacy.mayShowContent(locked, n.visibility)
        val publicExtras = n.publicVersion?.extras
        val (shownTitle, shownText, shownLines) = when {
            content -> Triple(title, text, lines(n))
            // Locked and not public: the app's own public text if it wrote one, else just the app.
            publicExtras != null -> Triple(
                publicExtras.getCharSequence(Notification.EXTRA_TITLE)?.toString().orEmpty(),
                publicExtras.getCharSequence(Notification.EXTRA_TEXT)?.toString().orEmpty(),
                emptyList(),
            )
            else -> Triple("", "", emptyList())
        }
        writeIconOnce(sbn.packageName)
        return Notice.of(
            key = sbn.key,
            pkg = sbn.packageName,
            app = appLabel(sbn.packageName),
            title = shownTitle,
            text = shownText,
            lines = shownLines,
            postedAt = sbn.postTime,
        )
    }

    /** InboxStyle lines, else a messaging conversation's latest messages, else the big text. */
    private fun lines(n: Notification): List<String> {
        val extras = n.extras
        extras.getCharSequenceArray(Notification.EXTRA_TEXT_LINES)?.let { arr ->
            return arr.map { it.toString() }.filter { it.isNotBlank() }
        }
        runCatching {
            val raw = extras.getParcelableArray(Notification.EXTRA_MESSAGES, Parcelable::class.java)
            val msgs = Notification.MessagingStyle.Message.getMessagesFromBundleArray(raw)
            val out = msgs.mapNotNull { it.text?.toString()?.takeIf { s -> s.isNotBlank() } }
            if (out.isNotEmpty()) return out.takeLast(Notice.MAX_LINES)
        }
        return listOfNotNull(extras.getCharSequence(Notification.EXTRA_BIG_TEXT)?.toString()?.takeIf { it.isNotBlank() })
    }

    private fun appLabel(pkg: String): String = runCatching {
        packageManager.getApplicationLabel(packageManager.getApplicationInfo(pkg, 0)).toString()
    }.getOrDefault(pkg)

    /** The app's icon at [Notice.ICON_PX] square, written once per package; the page loads it by URL. */
    private fun writeIconOnce(pkg: String) {
        val stem = Notice.safePackage(pkg) ?: return
        val dir = File(cacheDir, Notice.ICON_DIR).apply { mkdirs() }
        val file = File(dir, "$stem.png")
        if (file.exists()) return
        runCatching {
            val d = packageManager.getApplicationIcon(pkg)
            val px = Notice.ICON_PX
            val bmp = Bitmap.createBitmap(px, px, Bitmap.Config.ARGB_8888)
            d.setBounds(0, 0, px, px)
            d.draw(Canvas(bmp))
            val tmp = File(dir, "$stem.png.tmp")
            tmp.outputStream().use { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }
            if (!tmp.renameTo(file)) tmp.delete()
        }.onFailure { Log.w(TAG, "icon for $pkg not written: ${it.message}") }
    }

    /** Taps open the notification's own content intent on the front display, if the key is one we hold. */
    private fun open(key: String) {
        if (!book.holds(key)) { Log.w(TAG, "open: unknown key ignored"); return }
        val sbn = runCatching { activeNotifications }.getOrNull()?.firstOrNull { it.key == key }
        val intent: PendingIntent = sbn?.notification?.contentIntent ?: run { Log.w(TAG, "open: no content intent"); return }
        runCatching {
            // The sender is this service, not an app the user is in, so Android 14+ would otherwise
            // block the activity start; the front display is where the phone's own tap goes.
            val options = ActivityOptions.makeBasic()
                .setLaunchDisplayId(Display.DEFAULT_DISPLAY)
                .setPendingIntentBackgroundActivityStartMode(ActivityOptions.MODE_BACKGROUND_ACTIVITY_START_ALLOWED)
            intent.send(this, 0, null, null, null, null, options.toBundle())
        }.onFailure { Log.w(TAG, "open failed (${it.javaClass.simpleName}); the notification stays on the front") }
    }

    private fun dismiss(key: String) {
        if (!book.holds(key)) { Log.w(TAG, "dismiss: unknown key ignored"); return }
        runCatching { cancelNotification(key) }.onFailure { Log.w(TAG, "dismiss failed: ${it.message}") }
    }

    companion object {
        private const val TAG = "ReartamaRelay"

        /** Relay to PetService (which owns the Shizuku bridge): light the rear. Package-scoped. */
        const val ACTION_WAKE_REAR = "lamginx.reartama.WAKE_REAR"
    }
}
