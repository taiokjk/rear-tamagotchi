package lamginx.reartama.rear

/** When the window tells the service it is dark on purpose. */
object DozingSignal {
    /**
     * What a rear display change says about dozing: a lit display clears it (false); an unlit
     * one says nothing (null), because it may only be the front's lock taking the rear with it.
     * Only a deliberate release (the double-tap sleep) announces true.
     */
    fun onDisplayChange(lit: Boolean): Boolean? = if (lit) false else null
}
