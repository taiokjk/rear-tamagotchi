package lamginx.reartama.rear

import java.net.URI

/**
 * Which requests the pet's WebView may make. Mirrors `REAR_FETCH_ALLOWLIST` in web/phone/boot.js:
 * the game's own origin is served from the app, `script.google.com` (Tamaweb's online pet
 * features) goes out as it is, and everything else, images included, gets an empty 403.
 */
object RequestPolicy {
    const val ASSET_HOST = "appassets.androidplatform.net"
    const val ASSET_ORIGIN = "https://$ASSET_HOST"
    private val PASS_HOSTS = setOf("script.google.com")

    enum class Decision { SERVE, PASS, BLOCK }

    fun decide(url: String): Decision {
        val uri = runCatching { URI(url) }.getOrNull() ?: return Decision.BLOCK
        val scheme = uri.scheme?.lowercase() ?: return Decision.BLOCK
        // data: and blob: carry their bytes with them and name no host.
        if (scheme == "data" || scheme == "blob") return Decision.PASS
        if (scheme != "https") return Decision.BLOCK
        return when (uri.host?.lowercase()) {
            ASSET_HOST -> Decision.SERVE
            in PASS_HOSTS -> Decision.PASS
            else -> Decision.BLOCK
        }
    }

    /** Whether the WebView may navigate to [url]: only within the game's own origin. */
    fun mayNavigate(url: String): Boolean = decide(url) == Decision.SERVE
}
