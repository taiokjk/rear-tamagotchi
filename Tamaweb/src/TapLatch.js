// Games read App.mouse.isDown once per drawn frame. Frames are 33 ms apart at best and 83-100 ms
// apart while idle (web/phone/idle-fps.js), and a tap lasts 30-100 ms, so a press that was cleared
// on release was often never seen by any frame. The latch keeps a press down until one whole
// frame has had the chance to read it; a hold is unchanged.
(function (root, factory) {
    const api = factory();
    if (typeof module !== "undefined" && module.exports) module.exports = api;
    else root.TapLatch = api;
})(typeof window !== "undefined" ? window : globalThis, function () {
    function createTapLatch(mouse) {
        let unseen = false;
        let releaseDue = false;
        return {
            down() {
                mouse.isDown = true;
                unseen = true;
                releaseDue = false;
            },
            up() {
                if (unseen) releaseDue = true;
                else mouse.isDown = false;
            },
            /** Call after everything in a drawn frame has had its turn to read mouse.isDown. */
            endFrame() {
                unseen = false;
                if (!releaseDue) return;
                releaseDue = false;
                mouse.isDown = false;
            },
        };
    }

    return { createTapLatch };
});
