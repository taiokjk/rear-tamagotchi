package lamginx.reartama.data

import lamginx.reartama.BuildConfig

/** The User-Agent every server sees: name, version, platform, and nothing about the phone. */
object Agent {
    fun saying(note: String): String = "reartama/" + BuildConfig.VERSION_NAME + " (android; " + note + ")"
}
