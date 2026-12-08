package lamginx.reartama.service

import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.first

/**
 * Whether the rear display is something a person could be looking at. One flag, read by loops
 * that exist only to be looked at (the weather poll), so a dark display costs no work: they park
 * on [awaitAwake] instead of polling a boolean. Defaults to awake: being wrong that way costs one
 * fetch, the other way means a window that never fills in.
 */
object PanelAwake {

    private val awakeFlow = MutableStateFlow(true)

    fun isAwake(): Boolean = awakeFlow.value

    /** Suspends, costing nothing, until the display is lit. */
    suspend fun awaitAwake() {
        awakeFlow.first { it }
    }

    fun setDozing(dozing: Boolean) {
        awakeFlow.value = !dozing
    }
}
