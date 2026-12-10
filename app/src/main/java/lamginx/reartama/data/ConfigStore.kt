package lamginx.reartama.data

import android.content.Context
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json

/** Persists [PetConfig] as one JSON blob; unreadable or missing data falls back to defaults. */
object ConfigStore {
    private const val PREFS = "pet_config"
    private const val KEY = "config"
    private val json = Json { ignoreUnknownKeys = true }

    fun load(context: Context): PetConfig {
        val raw = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(KEY, null)
            ?: return PetConfig()
        return runCatching { json.decodeFromString<PetConfig>(raw) }.getOrDefault(PetConfig())
    }

    /**
     * For the `:rear` process. SharedPreferences caches per process, so a value the front app saved
     * after this process first read the file would otherwise never be seen; MULTI_PROCESS rereads a
     * changed file.
     */
    @Suppress("DEPRECATION")
    fun loadFromOtherProcess(context: Context): PetConfig {
        val raw = context.getSharedPreferences(PREFS, Context.MODE_MULTI_PROCESS).getString(KEY, null)
            ?: return PetConfig()
        return runCatching { json.decodeFromString<PetConfig>(raw) }.getOrDefault(PetConfig())
    }

    fun save(context: Context, config: PetConfig) {
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit().putString(KEY, json.encodeToString(config)).apply()
    }
}
