package lamginx.reartama.data

import android.app.LocaleManager
import android.content.Context
import android.os.LocaleList
import lamginx.reartama.R
import java.util.Locale

/**
 * The app's two languages. The choice is Android's per-app language, so with none made the app
 * follows the phone: Vietnamese on a Vietnamese phone, English on any other. It covers both
 * processes, and the game on the rear asks for it through [lamginx.reartama.rear.PhoneBridge.language].
 */
enum class AppLanguage(val tag: String) {
    EN("en"),
    VI("vi");

    companion object {
        fun of(locale: Locale): AppLanguage = if (locale.language == VI.tag) VI else EN

        /**
         * The language this context's texts are in right now: asked of the resources themselves
         * (`language_tag`), because Android picks them from the whole list of the phone's
         * languages, not only the first. A phone set to French then Vietnamese shows Vietnamese.
         */
        fun effective(context: Context): AppLanguage =
            if (context.getString(R.string.language_tag) == VI.tag) VI else EN

        /** Android recreates the front activities, and tells the rear one, which reloads the game. */
        fun apply(context: Context, language: AppLanguage) {
            context.getSystemService(LocaleManager::class.java)?.applicationLocales = LocaleList.forLanguageTags(language.tag)
        }
    }
}
