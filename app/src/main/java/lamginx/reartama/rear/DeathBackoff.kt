package lamginx.reartama.rear

/** Gives up rebuilding the WebView when its renderer keeps dying. */
object DeathBackoff {
    const val WINDOW_MS = 60_000L
    const val MAX_DEATHS = 3

    /** Prunes [deaths] (elapsed-ms timestamps, newest last, including this one) to the window; true on the third within it. */
    fun shouldStop(deaths: MutableList<Long>, now: Long): Boolean {
        deaths.removeAll { now - it > WINDOW_MS }
        return deaths.size >= MAX_DEATHS
    }
}
