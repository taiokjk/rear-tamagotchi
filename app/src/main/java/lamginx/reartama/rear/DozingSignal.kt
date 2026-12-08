package lamginx.reartama.rear

/** When the window tells the service it is dark on purpose. */
object DozingSignal {
    /**
     * What a rear display change says about dozing: dark while the double-tap sleep is dimming
     * is on purpose (true), and that darkening consumes the dim ([DoubleTapSleep.wentOff]) so it
     * cannot colour a later, unrelated darkening; a lit display always clears it (false); dark
     * otherwise says nothing (null), because it may only be the front's lock taking the rear.
     */
    fun onDisplayChange(lit: Boolean, stage: DoubleTapSleep): Boolean? = when {
        lit -> false
        stage.dimming -> { stage.wentOff(); true }
        else -> null
    }
}
