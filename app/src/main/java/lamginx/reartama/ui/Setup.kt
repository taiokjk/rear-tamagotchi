package lamginx.reartama.ui

import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.PowerManager
import android.provider.Settings
import androidx.core.app.NotificationManagerCompat
import lamginx.reartama.R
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
                Row.OVERLAY, context.getString(R.string.setup_overlay_title),
                context.getString(R.string.setup_overlay_why),
                satisfied = Settings.canDrawOverlays(context),
                open = {
                    Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION)
                        .setData(Uri.fromParts("package", context.packageName, null))
                },
            ),
            Step(
                Row.NOTIFICATION_ACCESS, context.getString(R.string.setup_notifications_title),
                context.getString(R.string.setup_notifications_why),
                satisfied = notificationAccess(context),
                open = { Intent("android.settings.ACTION_NOTIFICATION_LISTENER_SETTINGS") },
            ),
            Step(
                Row.USAGE_ACCESS, context.getString(R.string.setup_usage_title),
                context.getString(R.string.setup_usage_why),
                satisfied = FrontWatch.allowed(context),
                open = {
                    Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS)
                        .setData(Uri.fromParts("package", context.packageName, null))
                },
            ),
            Step(
                Row.BATTERY, context.getString(R.string.setup_battery_title),
                context.getString(R.string.setup_battery_why),
                satisfied = (context.getSystemService(Context.POWER_SERVICE) as PowerManager)
                    .isIgnoringBatteryOptimizations(context.packageName),
                open = {
                    Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS)
                        .setData(Uri.fromParts("package", context.packageName, null))
                },
            ),
            Step(
                Row.AUTOSTART, context.getString(R.string.setup_autostart_title),
                context.getString(R.string.setup_autostart_why),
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
