package lamginx.reartama;

/**
 * From the shell service back to the app process: what was decided on the rear that only the
 * app can act on. Registered with IRearService.setEvents. oneway: the shell never waits.
 */
oneway interface IRearEvents {
    // The camera opened from the scene is gone and the pet's window is back on top.
    void onCameraClosed() = 1;
}
