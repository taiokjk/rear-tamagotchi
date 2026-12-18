package lamginx.reartama.ui

import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.PowerManager
import android.provider.Settings
import androidx.core.app.NotificationManagerCompat
import lamginx.reartama.service.FrontWatch

/** What has to be true before the pet can live on the rear display, and whether it is. */
object Setup {

    enum class Row { OVERLAY, NOTIFICATION_ACCESS, USAGE_ACCESS, BATTERY, AUTOSTART }

    private val MAGIC_REAR_PACKAGES = listOf("dev.kb896.aiusage", "dev.kb896.aiusage.dev")

    /**
     * @param satisfied null when the state cannot be read: shown as advice, not as a box that
     *   can never tick
     * @param open where a tap sends the user, or null when there is nowhere to send them
     */
    data class Step(
        val row: Row,
        val title: String,
        val why: String,
        val satisfied: Boolean?,
        val open: (() -> Intent)? = null,
    )

    /** Magic Rear drives the same display; both running at once fight over it. */
    fun magicRearInstalled(pm: PackageManager): Boolean = MAGIC_REAR_PACKAGES.any { pkg ->
        runCatching { pm.getPackageInfo(pkg, 0) }.isSuccess
    }

    fun notificationAccess(context: Context): Boolean =
        NotificationManagerCompat.getEnabledListenerPackages(context).contains(context.packageName)

    fun steps(context: Context): List<Step> {
        return listOf(
            Step(
                Row.OVERLAY, "Display over other apps",
                "Android lets an app in the background open a window only with this. Without it " +
                    "the pet cannot come back by itself (after a restart, or when something " +
                    "took the back), and the typing box cannot open on the front.",
                satisfied = Settings.canDrawOverlays(context),
                open = {
                    Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION)
                        .setData(Uri.fromParts("package", context.packageName, null))
                },
            ),
            Step(
                Row.NOTIFICATION_ACCESS, "Notification access",
                "Lets the pet carry notifications into its world.",
                satisfied = notificationAccess(context),
                open = { Intent("android.settings.ACTION_NOTIFICATION_LISTENER_SETTINGS") },
            ),
            Step(
                Row.USAGE_ACCESS, "Usage access (optional)",
                "Tells the app when the camera app is in front, so the viewfinder button shows " +
                    "only there. Without it the button shows over any app using a camera.",
                satisfied = FrontWatch.allowed(context),
                open = {
                    Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS)
                        .setData(Uri.fromParts("package", context.packageName, null))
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
