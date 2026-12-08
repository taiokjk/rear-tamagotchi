package lamginx.reartama.service

/**
 * Whether locking the front lights the rear again.
 *
 * HyperOS sleeps both displays on the power button, but the pet is meant to stay up. The relight
 * only follows a rear that went dark WITH the front, and never one already letting go on
 * purpose (double-tap dim). Both are read AT the lock, since the sleep itself changes them. Not
 * knowing is no relight: a dark rear is the safe way to be wrong on a locked phone.
 */
object LockRelight {
    fun relight(wentDarkTogether: Boolean, dozingAtLock: Boolean?): Boolean =
        wentDarkTogether && dozingAtLock == false
}
