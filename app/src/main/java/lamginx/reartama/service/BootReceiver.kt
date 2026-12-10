package lamginx.reartama.service

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.util.Log

/**
 * Restarts [PetService] after a reboot and does nothing else: placement stays in the service, so
 * there is one path that places the window. Shizuku itself does not survive a reboot on a
 * non-rooted phone, so the pet comes back once Shizuku is running again (the service queues
 * until its binder arrives).
 */
class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        if (intent?.action != Intent.ACTION_BOOT_COMPLETED) return
        if (!lamginx.reartama.data.ConfigStore.load(context).showOnBack) return
        runCatching { PetService.restart(context) }
            .onFailure { Log.w("ReartamaBoot", "could not start the pet service: ${it.message}") }
    }
}
