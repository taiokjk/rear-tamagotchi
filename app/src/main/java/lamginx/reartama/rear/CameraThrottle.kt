package lamginx.reartama.rear

/** Any page script can call the bridge, so camera launches are spaced out. */
class CameraThrottle(private val minGapMs: Long = MIN_GAP_MS) {
    private var last = NEVER

    /** True when a launch at [now] (elapsed ms) may go ahead; records it. */
    @Synchronized
    fun allow(now: Long): Boolean {
        if (last != NEVER && now - last < minGapMs) return false
        last = now
        return true
    }

    companion object {
        const val MIN_GAP_MS = 2_000L
        private const val NEVER = Long.MIN_VALUE
    }
}
