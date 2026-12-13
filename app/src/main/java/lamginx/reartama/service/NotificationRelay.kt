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
import android.content.pm.ApplicationInfo
import android.graphics.Bitmap
import android.graphics.drawable.AdaptiveIconDrawable
import kotlin.math.roundToInt
import android.graphics.Canvas
import android.graphics.drawable.Drawable
import android.os.Parcelable
import android.os.PowerManager
import android.provider.Settings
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
 * What crosses is small: the app's label, a title, a text, a few expanded lines, a 96 px app
 * icon (as a file under `cacheDir/notice-icons/`, served to the page by the asset loader). Not
 * actions, not the extras bundle. The rear display faces away from the owner, so while the phone
 * is locked a notification that is not public shows only its app, via [NoticePrivacy].
 *
 * The page names a notification only by key, and only a key in [book] is acted on.
 */
class NotificationRelay : NotificationListenerService() {

    private val book = NoticeBook()
    private val seen = NotificationAlert.SeenKeys()
    private val openThrottle = OpenThrottle()

    private val fromRear = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            when (intent.action) {
                RearActivity.ACTION_NOTIFICATIONS_SYNC,
                Intent.ACTION_USER_PRESENT, Intent.ACTION_SCREEN_OFF, Intent.ACTION_SCREEN_ON -> sendActive()
                RearActivity.ACTION_OPEN_NOTIFICATION -> intent.getStringExtra(RearActivity.EXTRA_NOTIFICATION_KEY)?.let(::open)
                RearActivity.ACTION_DISMISS_NOTIFICATION -> intent.getStringExtra(RearActivity.EXTRA_NOTIFICATION_KEY)?.let(::dismiss)
            }
        }
    }

    // Registered for the service's whole life, not the binding's: a sync that arrives while the
    // listener is unbound is answered from the book instead of being lost.
    override fun onCreate() {
        super.onCreate()
        runCatching { clearStaleIcons() }
        ContextCompat.registerReceiver(
            this, fromRear,
            IntentFilter().apply {
                addAction(RearActivity.ACTION_NOTIFICATIONS_SYNC)
                addAction(RearActivity.ACTION_OPEN_NOTIFICATION)
                addAction(RearActivity.ACTION_DISMISS_NOTIFICATION)
                // The lock state redacts what the rear shows, so a change of it re-sends the list.
                addAction(Intent.ACTION_USER_PRESENT)
                addAction(Intent.ACTION_SCREEN_OFF)
                addAction(Intent.ACTION_SCREEN_ON)
            },
            ContextCompat.RECEIVER_NOT_EXPORTED,
        )
    }

    override fun onListenerConnected() {
        // What is on the front already is not news (no wake), but it is what the carousel should
        // hold, and an alert-once update of it is not news either.
        runCatching { activeNotifications }.getOrNull()?.let { all ->
            seen.seed(all.map { it.key })
            val now = android.os.SystemClock.elapsedRealtime()
            for (sbn in all) toHeld(sbn)?.let { book.accept(it, now) }
        }
        sendActive()
    }

    override fun onListenerDisconnected() {
        // HyperOS can drop the binding with access still granted; ask for it back.
        runCatching { requestRebind(ComponentName(this, NotificationRelay::class.java)) }
    }

    override fun onDestroy() {
        runCatching { unregisterReceiver(fromRear) }
        super.onDestroy()
    }

    override fun onNotificationPosted(sbn: StatusBarNotification) {
        // Before any filter: the filters drop ongoing posts, and a player's first post after it
        // pauses must still be known as an update of something seen.
        val seenBefore = seen.see(sbn.key)
        val verdict = verdict(sbn, seenBefore)
        if (verdict == NotificationAlert.Verdict.DROP) return
        val held = toHeld(sbn) ?: return
        if (!book.accept(held, android.os.SystemClock.elapsedRealtime())) return

        // The rear is lit for what would make the front alert; a quieter one waits in the world.
        if (verdict == NotificationAlert.Verdict.WAKE) {
            sendBroadcast(Intent(ACTION_WAKE_REAR).setPackage(packageName))
        }
        val notice = NoticePrivacy.redact(held, lockedNow(), allowPrivateOnLock())
        runCatching {
            sendBroadcast(
                Intent(RearActivity.ACTION_NOTIFICATION).setPackage(packageName)
                    .putExtra(RearActivity.EXTRA_JSON, notice.toJson()),
            )
        }.onFailure { Log.w(TAG, "notice not sent: ${it.message}") }
    }

    override fun onNotificationRemoved(sbn: StatusBarNotification) {
        seen.forget(sbn.key)
        if (!book.remove(sbn.key)) return
        runCatching {
            sendBroadcast(
                Intent(RearActivity.ACTION_NOTIFICATION_REMOVED).setPackage(packageName)
                    .putExtra(RearActivity.EXTRA_NOTIFICATION_KEY, sbn.key),
            )
        }
    }

    /**
     * What the carousel can show of what is held, redacted for the lock state now. The page needs 8
     * apps, so at most the newest [NoticeSelection.PER_APP] of the [NoticeSelection.APPS] newest
     * apps go: 24 notices. A notice is at most ~3.1K chars (key 512, package 255, app 40, title 80,
     * text 240, 8 lines of 240, icon path), so about 75K chars, ~150 KB in a parcel: well under
     * the ~1 MB binder limit that `sendBroadcast` would otherwise throw on.
     */
    private fun sendActive() {
        runCatching { activeNotifications }.getOrNull()?.let { all -> book.prune(all.map { it.key }.toSet()) }
        val locked = lockedNow()
        val allowPrivate = allowPrivateOnLock()
        val notices = NoticeSelection.forCarousel(book.all().map { NoticePrivacy.redact(it, locked, allowPrivate) })
        runCatching {
            sendBroadcast(
                Intent(RearActivity.ACTION_NOTIFICATIONS_ACTIVE).setPackage(packageName)
                    .putExtra(RearActivity.EXTRA_JSON, Notice.listJson(notices)),
            )
        }.onFailure { Log.w(TAG, "notice list not sent: ${it.message}") }
    }

    private fun lockedNow(): Boolean {
        val kg = getSystemService(KeyguardManager::class.java)
        val interactive = getSystemService(PowerManager::class.java)?.isInteractive == true
        return NoticePrivacy.isLocked(
            kgPresent = kg != null,
            deviceLocked = kg?.isDeviceLocked == true,
            keyguardSecure = kg?.isKeyguardSecure == true,
            interactive = interactive,
        )
    }

    /**
     * The lock screen's "show all notification content" (Settings.Secure, readable by apps). Not
     * readable, or "hide sensitive content": false, so private notices stay hidden while locked.
     */
    private fun allowPrivateOnLock(): Boolean = runCatching {
        Settings.Secure.getInt(contentResolver, LOCK_SCREEN_ALLOW_PRIVATE, 0) != 0
    }.getOrDefault(false)

    private fun channelVisibilityOverride(key: String): Int {
        val ranking = Ranking()
        val ranked = runCatching { currentRanking?.getRanking(key, ranking) }.getOrNull() == true
        return if (ranked) ranking.lockscreenVisibilityOverride else NoticePrivacy.NO_OVERRIDE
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

    /**
     * The notice for [sbn] in full, with what redaction needs later, or null when it is not news.
     * "Nothing to say" counts the public version's words too: a notification with no text of its
     * own but a public version is kept (and shows that text while locked), not dropped.
     */
    private fun toHeld(sbn: StatusBarNotification): Held? {
        val n = sbn.notification
        if (sbn.key.length > Notice.MAX_KEY) return null
        val relayable = NoticeFilter.relayable(
            clearable = sbn.isClearable, ongoing = sbn.isOngoing, category = n.category, media = isMedia(n),
        )
        if (!relayable) return null
        val extras = n.extras
        val title = extras.getCharSequence(Notification.EXTRA_TITLE)?.toString().orEmpty()
        val text = extras.getCharSequence(Notification.EXTRA_TEXT)?.toString().orEmpty()
        val publicExtras = n.publicVersion?.extras
        val publicTitle = publicExtras?.getCharSequence(Notification.EXTRA_TITLE)?.toString().orEmpty()
        val publicText = publicExtras?.getCharSequence(Notification.EXTRA_TEXT)?.toString().orEmpty()
        val show = NoticeFilter.show(
            ongoing = false,
            groupSummary = n.flags and Notification.FLAG_GROUP_SUMMARY != 0,
            pkg = sbn.packageName,
            ownPkg = packageName,
            title = title.ifBlank { publicTitle },
            text = text.ifBlank { publicText },
        )
        if (!show) return null
        val info = builderInfo(n)?.takeIf { it.packageName == sbn.packageName }
        val hasIcon = writeIconOnce(sbn.packageName, n, info)
        val notice = Notice.of(
            key = sbn.key,
            pkg = sbn.packageName,
            app = appLabel(sbn.packageName, info),
            title = title,
            text = text,
            lines = lines(n),
            postedAt = sbn.postTime,
        ).let { if (hasIcon) it else it.copy(icon = "") }
        val visibility = NoticePrivacy.effectiveVisibility(n.visibility, channelVisibilityOverride(sbn.key))
        return Held(notice, visibility, publicTitle, publicText)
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

    /** The ApplicationInfo the sending app attached to its notification; readable without package visibility. */
    private fun builderInfo(n: Notification): ApplicationInfo? = runCatching {
        n.extras.getParcelable(EXTRA_BUILDER_APPLICATION_INFO, ApplicationInfo::class.java)
    }.getOrNull()

    private fun appLabel(pkg: String, info: ApplicationInfo?): String {
        val label = IconSource.firstUsable<String>(
            listOf(
                { packageManager.getApplicationLabel(packageManager.getApplicationInfo(pkg, 0)).toString() },
                { info?.loadLabel(packageManager)?.toString() },
            ),
            accept = { it.isNotBlank() },
        )
        return label ?: pkg
    }

    /** Dropped once (in onCreate) when the stored size changes, so old small logos are redrawn. */
    private fun clearStaleIcons() {
        val dir = File(cacheDir, Notice.ICON_DIR).apply { mkdirs() }
        val marker = File(dir, ".px${Notice.ICON_PX}")
        if (!marker.exists()) {
            dir.listFiles()?.forEach { it.delete() }
            runCatching { marker.createNewFile() }
        }
    }

    private fun iconDir(): File = File(cacheDir, Notice.ICON_DIR).apply { mkdirs() }

    private fun isDefaultIcon(d: Drawable): Boolean {
        val def = packageManager.defaultActivityIcon
        val a = d.constantState
        val b = def.constantState
        return d === def || (a != null && a == b)
    }

    /** Draws [d] as a launcher icon would show it: an adaptive icon's 72dp visible area fills the bitmap. */
    private fun render(d: Drawable, px: Int): Bitmap {
        val bmp = Bitmap.createBitmap(px, px, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(bmp)
        if (d is AdaptiveIconDrawable) {
            val pad = (px * 0.25f).roundToInt()
            val outer = px + 2 * pad
            canvas.clipRect(0, 0, px, px)
            d.background?.apply { setBounds(-pad, -pad, -pad + outer, -pad + outer); draw(canvas) }
            d.foreground?.apply { setBounds(-pad, -pad, -pad + outer, -pad + outer); draw(canvas) }
        } else {
            d.setBounds(0, 0, px, px)
            d.draw(canvas)
        }
        return bmp
    }

    /**
     * The app's logo at [Notice.ICON_PX] square, written once per package; the page loads it by URL.
     * Returns whether the file is there.
     */
    @Synchronized
    private fun writeIconOnce(pkg: String, n: Notification, info: ApplicationInfo?): Boolean {
        val stem = Notice.safePackage(pkg) ?: return false
        val dir = iconDir()
        val file = File(dir, "$stem.png")
        if (file.exists()) return true
        val tmp = File(dir, "$stem.png.tmp")
        runCatching {
            val d = IconSource.firstUsable<Drawable>(
                listOf(
                    { packageManager.getApplicationIcon(pkg) },
                    { info?.loadIcon(packageManager) },
                    { n.getLargeIcon()?.loadDrawable(this) },
                    { n.smallIcon?.loadDrawable(createPackageContext(pkg, 0)) },
                ),
                accept = { !isDefaultIcon(it) },
            ) ?: error("no source gave a logo")
            val bmp = render(d, Notice.ICON_PX)
            tmp.outputStream().use { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }
            if (!tmp.renameTo(file)) error("rename failed")
        }.onFailure {
            tmp.delete()
            Log.w(TAG, "icon for $pkg not written: ${it.message}")
        }
        return file.exists()
    }

    /** Taps open the notification's own content intent on the front display, if the key is one we hold. */
    private fun open(key: String) {
        if (!book.holds(key)) { Log.w(TAG, "open: unknown key ignored"); return }
        val sbn = runCatching { activeNotifications }.getOrNull()?.firstOrNull { it.key == key }
        val intent: PendingIntent = sbn?.notification?.contentIntent ?: run { Log.w(TAG, "open: no content intent"); return }
        // Only an attempt that has something to send spends the budget.
        if (!openThrottle.allow(key, android.os.SystemClock.elapsedRealtime())) { Log.w(TAG, "open: throttled"); return }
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
        /** Settings.Secure.LOCK_SCREEN_ALLOW_PRIVATE_NOTIFICATIONS (hidden constant). */
        private const val LOCK_SCREEN_ALLOW_PRIVATE = "lock_screen_allow_private_notifications"

        // Notification.EXTRA_BUILDER_APPLICATION_INFO is @hide; its value is part of the stable extras.
        private const val EXTRA_BUILDER_APPLICATION_INFO = "android.appInfo"

        /** Relay to PetService (which owns the Shizuku bridge): light the rear. Package-scoped. */
        const val ACTION_WAKE_REAR = "lamginx.reartama.WAKE_REAR"
    }
}
