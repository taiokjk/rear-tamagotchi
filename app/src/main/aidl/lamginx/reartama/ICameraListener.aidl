package lamginx.reartama;

/**
 * Told by the shell service when the system camera app starts or stops using a camera. The
 * app's own CameraManager cannot see this on HyperOS: the camera app opens vendor camera ids
 * (5 on the 18 Pro Max) that are hidden from other apps, so their availability never changes.
 */
oneway interface ICameraListener {
    void cameraInUse(boolean inUse) = 1;
}
