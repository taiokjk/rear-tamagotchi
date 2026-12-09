package lamginx.reartama.service

/** Ordered fallbacks for finding something about another app, which Android may refuse in any one way. */
object IconSource {
    /** The first candidate that returns a value; one that throws or returns null is skipped. */
    fun <T : Any> firstUsable(candidates: List<() -> T?>): T? {
        for (c in candidates) {
            val v = runCatching { c() }.getOrNull()
            if (v != null) return v
        }
        return null
    }
}
