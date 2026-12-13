package lamginx.reartama.service

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.util.Log

/**
 * Restarts [PetService] after a reboot or an app update and does nothing else: placement stays in
 * the service, so there is one path that places the window. Shizuku itself does not survive a
 * reboot on a non-rooted phone, so the pet comes back once Shizuku is running again (the service
 * queues until its binder arrives).
 *
 * THE UPDATE TOO. An update kills the app's processes and Android does not bring a START_STICKY
 * service back after it, but it does restore the rear window (its task is still on the display).
 * So the pet was back with no service behind it: no weather ("--" and "?"), no watchdog, until
 * "Show on back" was pressed. Measured 2026-12-11 after `adb install -r`.
 */
class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        if (intent?.action != Intent.ACTION_BOOT_COMPLETED && intent?.action != Intent.ACTION_MY_PACKAGE_REPLACED) return
        if (!lamginx.reartama.data.ConfigStore.load(context).showOnBack) return
        runCatching { PetService.restart(context) }
            .onFailure { Log.w("ReartamaBoot", "could not start the pet service: ${it.message}") }
    }
}
