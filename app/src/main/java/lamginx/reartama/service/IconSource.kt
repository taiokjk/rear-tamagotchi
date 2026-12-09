package lamginx.reartama.service

/** Ordered fallbacks for finding something about another app, which Android may refuse in any one way. */
object IconSource {
    /**
     * The first candidate that returns a value [accept] allows, in order; one that throws, returns
     * null or is rejected is skipped.
     */
    fun <T : Any> firstUsable(candidates: List<() -> T?>, accept: (T) -> Boolean = { true }): T? {
        for (c in candidates) {
            val v = runCatching { c() }.getOrNull() ?: continue
            if (runCatching { accept(v) }.getOrDefault(false)) return v
        }
        return null
    }
}
