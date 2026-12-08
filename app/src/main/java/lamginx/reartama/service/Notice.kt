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
        const val ICON_PX = 32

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
    /** Notification.VISIBILITY_PUBLIC */
    const val VISIBILITY_PUBLIC = 1

    fun mayShowContent(locked: Boolean, visibility: Int): Boolean = !locked || visibility == VISIBILITY_PUBLIC
}

/**
 * The notices the relay has sent on and still holds, newest last, bounded. The page names a notice
 * only by its key, and only a key held here is ever acted on.
 */
class NoticeBook(private val max: Int = MAX_HELD, private val dedupeMs: Long = DEDUPE_MS) {
    private val held = LinkedHashMap<String, Notice>()
    private var lastFingerprint: String? = null
    private var lastAt = 0L

    /**
     * Holds [n] unless it is the same words arriving again within [dedupeMs] (the system
     * re-delivers one post more than once). A re-post of a held key replaces it. True if accepted.
     */
    fun accept(n: Notice, nowMs: Long): Boolean {
        val fingerprint = "${n.key}\u0000${n.title}\u0000${n.text}"
        if (fingerprint == lastFingerprint && nowMs - lastAt < dedupeMs) return false
        lastFingerprint = fingerprint
        lastAt = nowMs
        held.remove(n.key)
        held[n.key] = n
        while (held.size > max) held.remove(held.keys.first())
        return true
    }

    fun holds(key: String): Boolean = key in held

    fun remove(key: String): Boolean = held.remove(key) != null

    /** Forgets whatever is no longer posted on the front; true if anything went. */
    fun prune(activeKeys: Set<String>): Boolean = held.keys.retainAll(activeKeys)

    fun all(): List<Notice> = held.values.toList()

    companion object {
        const val MAX_HELD = 64
        const val DEDUPE_MS = 3_000L
    }
}
