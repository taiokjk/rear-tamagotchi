package lamginx.reartama.service

import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put

/**
 * One phone notification as the pet's world takes it. Everything here is untrusted text from
 * another app: it reaches the page only as JSON string values, which the page draws with
 * textContent or canvas text, and it is capped by [of] before it gets this far.
 *
 * [icon] is `/notice-icons/<pkg>.png`, served by the WebView's asset loader from the app's cache.
 */
data class Notice(
    val key: String,
    val pkg: String,
    val app: String,
    val title: String,
    val text: String,
    val lines: List<String>,
    val postedAt: Long,
    val icon: String,
) {
    fun toJson(): String = element().toString()

    internal fun element() = buildJsonObject {
        put("key", key)
        put("pkg", pkg)
        put("app", app)
        put("title", title)
        put("text", text)
        put("lines", JsonArray(lines.map { JsonPrimitive(it) }))
        put("postedAt", postedAt)
        put("icon", icon)
    }

    companion object {
        const val MAX_APP = 40
        const val MAX_TITLE = 80
        const val MAX_TEXT = 240
        const val MAX_LINES = 8
        const val MAX_LINE = 240
        const val MAX_KEY = 512
        const val ICON_DIR = "notice-icons"
        const val ICON_PX = 96

        private val PACKAGE = Regex("[A-Za-z][A-Za-z0-9_]*(\\.[A-Za-z0-9_]+)+")

        /** The package as a file name stem, or null when it is not a plain package name. */
        fun safePackage(pkg: String): String? = pkg.takeIf { it.length <= 255 && PACKAGE.matches(it) }

        fun iconPath(pkg: String): String = safePackage(pkg)?.let { "/$ICON_DIR/$it.png" } ?: ""

        /** At most [max] chars, never splitting a surrogate pair. */
        fun cap(s: String?, max: Int): String {
            val v = s.orEmpty()
            if (v.length <= max) return v
            val end = if (Character.isHighSurrogate(v[max - 1])) max - 1 else max
            return v.substring(0, end)
        }

        fun of(
            key: String,
            pkg: String,
            app: String,
            title: String?,
            text: String?,
            lines: List<String>,
            postedAt: Long,
        ) = Notice(
            key = key,
            pkg = pkg,
            app = cap(app, MAX_APP),
            title = cap(title, MAX_TITLE),
            text = cap(text, MAX_TEXT),
            lines = lines.take(MAX_LINES).map { cap(it, MAX_LINE) },
            postedAt = postedAt,
            icon = iconPath(pkg),
        )

        fun listJson(notices: List<Notice>): String = JsonArray(notices.map { it.element() }).toString()
    }
}

object NoticeFilter {
    /**
     * The state-of-something and not-dismissable posts that are never news, however they read:
     * ongoing, not clearable, media/transport (a player), and the service/progress categories.
     */
    fun relayable(clearable: Boolean, ongoing: Boolean, category: String?, media: Boolean): Boolean {
        if (!clearable || ongoing || media) return false
        return category != "service" && category != "progress" && category != "transport"
    }

    /**
     * Whether a notification is news worth carrying into the pet's world. Ongoing posts are the
     * state of something (a player, a download), a group summary only counts its children, the
     * app's own notification would be the pet reporting itself, and one with no words says nothing.
     */
    fun show(
        ongoing: Boolean,
        groupSummary: Boolean,
        pkg: String,
        ownPkg: String,
        title: String,
        text: String,
    ): Boolean {
        if (ongoing || groupSummary) return false
        if (pkg == ownPkg) return false
        return title.isNotBlank() || text.isNotBlank()
    }
}

/**
 * The rear display faces away from its owner. While the phone is locked, a notification that is not
 * marked public must not have its words shown there; its app name and icon still are.
 */
object NoticePrivacy {
    /**
     * Whether the phone is locked in the sense that matters: someone without the credential could
     * be looking. [deviceLocked] (KeyguardManager.isDeviceLocked) covers a secure keyguard that is
     * showing, screen on or off. `keyguardSecure && !interactive` covers the gap between the screen
     * turning off and the keyguard engaging. A swipe-only lock is deliberately not treated as
     * locked: it protects nothing. [kgPresent] false (no KeyguardManager) counts as locked.
     */
    fun isLocked(kgPresent: Boolean, deviceLocked: Boolean, keyguardSecure: Boolean, interactive: Boolean): Boolean =
        !kgPresent || deviceLocked || (keyguardSecure && !interactive)

    /** Notification.VISIBILITY_PUBLIC */
    const val VISIBILITY_PUBLIC = 1
    /** Notification.VISIBILITY_PRIVATE */
    const val VISIBILITY_PRIVATE = 0
    /** NotificationListenerService.Ranking.VISIBILITY_NO_OVERRIDE */
    const val NO_OVERRIDE = -1000

    /**
     * Locked, a public notice shows its words. A private one shows them only when the owner chose
     * "show all notification content" on the lock screen ([allowPrivate], the system setting): the
     * rear is no more secretive than the lock screen itself. A secret one never does.
     */
    fun mayShowContent(locked: Boolean, visibility: Int, allowPrivate: Boolean = false): Boolean =
        !locked || visibility == VISIBILITY_PUBLIC || (allowPrivate && visibility == VISIBILITY_PRIVATE)

    /** The notification's own visibility, lowered (never raised) by the user's channel setting. */
    fun effectiveVisibility(visibility: Int, channelOverride: Int): Int =
        if (channelOverride == NO_OVERRIDE) visibility else minOf(visibility, channelOverride)

    /**
     * What may be sent to the rear for [held] right now. Decided at send time, from the lock state
     * then, because a notice outlives the lock state it arrived in. Locked and not shown: the
     * app's own public text if it wrote one, else the app name and icon alone.
     */
    fun redact(held: Held, locked: Boolean, allowPrivate: Boolean = false): Notice =
        if (mayShowContent(locked, held.visibility, allowPrivate)) {
            // Its own words blank but a public version written: say that rather than nothing.
            val n = held.notice
            if (n.title.isBlank() && n.text.isBlank()) {
                n.copy(title = Notice.cap(held.publicTitle, Notice.MAX_TITLE), text = Notice.cap(held.publicText, Notice.MAX_TEXT))
            } else n
        } else held.notice.copy(
            title = Notice.cap(held.publicTitle, Notice.MAX_TITLE),
            text = Notice.cap(held.publicText, Notice.MAX_TEXT),
            lines = emptyList(),
        )
}

/** A notice in full, with what is needed to redact it later: its visibility and public version's words. */
data class Held(
    val notice: Notice,
    val visibility: Int,
    val publicTitle: String = "",
    val publicText: String = "",
)

/** Which held notices go to the page: the newest [perApp] of each of the [apps] most recent apps. */
object NoticeSelection {
    const val APPS = 8
    const val PER_APP = 3

    /** [all] oldest first; the result keeps that order. */
    fun forCarousel(all: List<Notice>, apps: Int = APPS, perApp: Int = PER_APP): List<Notice> {
        val count = HashMap<String, Int>()
        val keep = HashSet<String>()
        for (n in all.asReversed()) {
            val c = count[n.pkg] ?: 0
            if (c == 0 && count.size >= apps) continue
            if (c >= perApp) continue
            count[n.pkg] = c + 1
            keep.add(n.key)
        }
        return all.filter { it.key in keep }
    }
}

/** Opening a notification sends its intent with background starts allowed, so it is paced. */
class OpenThrottle(private val sameKeyMs: Long = SAME_KEY_MS, private val globalMs: Long = GLOBAL_MS) {
    private val lastByKey = HashMap<String, Long>()
    private var lastAny = Long.MIN_VALUE

    fun allow(key: String, nowMs: Long): Boolean {
        if (lastAny != Long.MIN_VALUE && nowMs - lastAny < globalMs) return false
        val last = lastByKey[key]
        if (last != null && nowMs - last < sameKeyMs) return false
        lastAny = nowMs
        lastByKey[key] = nowMs
        if (lastByKey.size > 64) lastByKey.entries.removeIf { nowMs - it.value >= sameKeyMs }
        return true
    }

    companion object {
        const val SAME_KEY_MS = 2_000L
        const val GLOBAL_MS = 1_000L
    }
}

/**
 * The notices the relay has sent on and still holds, newest last, bounded. The page names a notice
 * only by its key, and only a key held here is ever acted on.
 */
class NoticeBook(private val max: Int = MAX_HELD, private val dedupeMs: Long = DEDUPE_MS) {
    private val held = LinkedHashMap<String, Held>()
    private var lastFingerprint: String? = null
    private var lastAt = 0L

    /**
     * Holds [n] unless it is the same words arriving again within [dedupeMs] (the system
     * re-delivers one post more than once). A re-post of a held key replaces it. True if accepted.
     */
    fun accept(h: Held, nowMs: Long): Boolean {
        val n = h.notice
        val fingerprint = "${n.key}\u0000${n.title}\u0000${n.text}"
        if (fingerprint == lastFingerprint && nowMs - lastAt < dedupeMs) return false
        lastFingerprint = fingerprint
        lastAt = nowMs
        held.remove(n.key)
        held[n.key] = h
        while (held.size > max) held.remove(held.keys.first())
        return true
    }

    fun holds(key: String): Boolean = key in held

    fun remove(key: String): Boolean = held.remove(key) != null

    /** Forgets whatever is no longer posted on the front; true if anything went. */
    fun prune(activeKeys: Set<String>): Boolean = held.keys.retainAll(activeKeys)

    fun all(): List<Held> = held.values.toList()

    companion object {
        const val MAX_HELD = 64
        const val DEDUPE_MS = 3_000L
    }
}
