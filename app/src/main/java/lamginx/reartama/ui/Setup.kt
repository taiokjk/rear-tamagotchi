package lamginx.reartama.ui

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.PowerManager
import android.provider.Settings
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import rikka.shizuku.Shizuku

/** What has to be true before the pet can live on the rear display, and whether it is. */
object Setup {

    enum class Row { SHIZUKU, XIAOMI_REAR, NOTIFICATION_ACCESS, POST_NOTIFICATIONS, BATTERY, AUTOSTART }

    private const val SHIZUKU_PACKAGE = "moe.shizuku.privileged.api"
    const val XIAOMI_REAR_APP = "com.xiaomi.subscreencenter"
    private val MAGIC_REAR_PACKAGES = listOf("dev.kb896.aiusage", "dev.kb896.aiusage.dev")

    /**
     * @param satisfied null when the state cannot be read: shown as advice, not as a box that
     *   can never tick
     * @param needsShizuku tapping it asks Shizuku for something (permission, or the shell service)
     * @param open where a tap sends the user, or null when there is nowhere to send them
     */
    data class Step(
        val row: Row,
        val title: String,
        val why: String,
        val satisfied: Boolean?,
        val needsShizuku: Boolean = false,
        val open: (() -> Intent)? = null,
    )

    /** Magic Rear drives the same display; both running at once fight over it. */
    fun magicRearInstalled(pm: PackageManager): Boolean = MAGIC_REAR_PACKAGES.any { pkg ->
        runCatching { pm.getPackageInfo(pkg, 0) }.isSuccess
    }

    fun xiaomiRearAppInstalled(pm: PackageManager): Boolean? {
        @Suppress("DEPRECATION")
        val onPhone = runCatching {
            pm.getApplicationInfo(XIAOMI_REAR_APP, PackageManager.MATCH_UNINSTALLED_PACKAGES)
        }.isSuccess
        if (!onPhone) return null
        @Suppress("DEPRECATION")
        val info = runCatching { pm.getApplicationInfo(XIAOMI_REAR_APP, 0) }.getOrNull() ?: return false
        return info.flags and android.content.pm.ApplicationInfo.FLAG_SUSPENDED == 0
    }

    private fun shizukuRunning(): Boolean = runCatching { Shizuku.pingBinder() }.getOrDefault(false)

    private fun shizukuIntent(context: Context): Intent =
        context.packageManager.getLaunchIntentForPackage(SHIZUKU_PACKAGE)
            ?: Intent(Intent.ACTION_VIEW, Uri.parse("https://shizuku.rikka.app/"))

    fun notificationAccess(context: Context): Boolean =
        NotificationManagerCompat.getEnabledListenerPackages(context).contains(context.packageName)

    fun steps(context: Context): List<Step> {
        val pm = context.packageManager
        val xiaomiInstalled = xiaomiRearAppInstalled(pm)
        return listOf(
            Step(
                Row.SHIZUKU, "Shizuku running and allowed",
                "The rear display refuses an ordinary app. Shizuku lends this one the privilege " +
                    "to move a window there.",
                satisfied = shizukuRunning() && runCatching {
                    Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED
                }.getOrDefault(false),
                needsShizuku = true,
                open = { shizukuIntent(context) },
            ),
            Step(
                Row.XIAOMI_REAR, "Xiaomi's rear-screen app out of the way",
                "HyperOS's own rear-screen app takes the display back from this one while it runs. " +
                    "Tap to hide it (or to bring it back).",
                satisfied = xiaomiInstalled?.not(),
                needsShizuku = true,
            ),
            Step(
                Row.NOTIFICATION_ACCESS, "Notification access",
                "Lets the pet carry notifications into its world.",
                satisfied = notificationAccess(context),
                open = { Intent("android.settings.ACTION_NOTIFICATION_LISTENER_SETTINGS") },
            ),
            Step(
                Row.POST_NOTIFICATIONS, "Notifications for the pet's service",
                "Android 13 and later hide the keep-alive notice until this is allowed. Tap to allow it.",
                satisfied = ContextCompat.checkSelfPermission(
                    context, Manifest.permission.POST_NOTIFICATIONS,
                ) == PackageManager.PERMISSION_GRANTED,
                open = {
                    Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                        .putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName)
                },
            ),
            Step(
                Row.BATTERY, "No battery restrictions",
                "Restricted, the service is stopped and the pet freezes.",
                satisfied = (context.getSystemService(Context.POWER_SERVICE) as PowerManager)
                    .isIgnoringBatteryOptimizations(context.packageName),
                open = {
                    Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS)
                        .setData(Uri.fromParts("package", context.packageName, null))
                },
            ),
            Step(
                Row.AUTOSTART, "Autostart",
                "HyperOS will not let this app start itself after a reboot otherwise. " +
                    "HyperOS does not say whether it is on, so this row never ticks.",
                satisfied = null,
                open = {
                    Intent().setClassName(
                        "com.miui.securitycenter",
                        "com.miui.permcenter.autostart.AutoStartManagementActivity",
                    )
                },
            ),
        )
    }
}
