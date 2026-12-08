package lamginx.reartama

/** The rear display's fixed facts: the 17 Pro's panel units (the Pro Max's display is stretched to them). */
object Panel {
    /** HyperOS's own rear-screen app; it and this one want the same display. */
    const val XIAOMI_REAR_APP = "com.xiaomi.subscreencenter"

    const val DISPLAY_ID = 1
    const val WIDTH = 904
    const val HEIGHT = 572

    /** Camera cutout bounding box is x in [0, CUTOUT_RIGHT). The display is live inside it. */
    const val CUTOUT_RIGHT = 296
}
