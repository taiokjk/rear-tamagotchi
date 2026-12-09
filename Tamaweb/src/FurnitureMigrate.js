(function (root, factory) {
    const api = factory();
    if (typeof module !== "undefined" && module.exports) module.exports = api;
    else root.FurnitureMigrate = api;
})(typeof window !== "undefined" ? window : globalThis, function () {
    const SHIFT = 51;
    const PlayArea =
        typeof module !== "undefined" && module.exports
            ? require("./PlayArea.js")
            : globalThis.PlayArea;

    // One-time: furniture saved on the 96-wide world moves right by the strip width.
    function migrateFurniture(data, widthOf) {
        const src = data && typeof data === "object" ? data : {};
        if (src.furnitureWide === true) return src;
        const furniture = Array.isArray(src.furniture)
            ? src.furniture.map((item) => {
                  if (!item || typeof item !== "object") return item;
                  if (typeof item.x !== "number" || !Number.isFinite(item.x)) return item;
                  const width = (widthOf && Number(widthOf(item))) || 0;
                  return { ...item, x: PlayArea.clampX(item.x + SHIFT, width) };
              })
            : src.furniture;
        return { ...src, furniture, furnitureWide: true };
    }

    return { migrateFurniture, SHIFT };
});
