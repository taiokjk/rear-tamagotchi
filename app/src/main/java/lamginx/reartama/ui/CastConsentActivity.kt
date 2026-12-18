package lamginx.reartama.ui

import android.app.Activity
import android.content.Intent
import android.media.projection.MediaProjectionConfig
import android.media.projection.MediaProjectionManager
import android.os.Bundle
import android.util.Log
import lamginx.reartama.service.PetService

/**
 * Shows Android's screen capture prompt on the front screen and hands its answer to the service
 * (only an activity can ask). It draws nothing of its own. The whole main display is asked for:
 * the mirror shows the screen, not one app.
 */
class CastConsentActivity : Activity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Recreated with the prompt already up: its answer still comes here.
        if (savedInstanceState != null) return
        try {
            startActivityForResult(
                getSystemService(MediaProjectionManager::class.java)
                    .createScreenCaptureIntent(MediaProjectionConfig.createConfigForDefaultDisplay()),
                REQUEST,
            )
        } catch (e: Exception) {
            Log.w(TAG, "the capture prompt could not be shown: $e")
            answer(RESULT_CANCELED, null)
        }
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        if (requestCode == REQUEST) answer(resultCode, data)
    }

    private fun answer(resultCode: Int, data: Intent?) {
        runCatching {
            startService(
                Intent(this, PetService::class.java).setAction(PetService.ACTION_CAST_RESULT)
                    .putExtra(PetService.EXTRA_CAST_CODE, resultCode)
                    .putExtra(PetService.EXTRA_CAST_DATA, data),
            )
        }.onFailure { Log.w(TAG, "the service could not be told the answer: $it") }
        finish()
    }

    private companion object {
        const val TAG = "ReartamaCast"
        const val REQUEST = 1
    }
}
