package lamginx.reartama.rear

/** When the window tells the service it is dark on purpose. */
object DozingSignal {
    /**
     * What a rear display change says about dozing: dark while the double-tap sleep is dimming
     * is on purpose (true); a lit display always clears it (false); dark otherwise says nothing
     * (null), because it may only be the front's lock taking the rear with it.
     */
    fun onDisplayChange(lit: Boolean, dimming: Boolean): Boolean? = when {
        lit -> false
        dimming -> true
        else -> null
    }
}
