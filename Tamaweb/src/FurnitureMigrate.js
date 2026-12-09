(function (root, factory) {
    const api = factory();
    if (typeof module !== "undefined" && module.exports) module.exports = api;
    else root.FurnitureMigrate = api;
})(typeof window !== "undefined" ? window : globalThis, function () {
    const SHIFT = 51;

    // One-time: furniture saved on the 96-wide world moves right by the strip width.
    function migrateFurniture(data) {
        const src = data && typeof data === "object" ? data : {};
        if (src.furnitureWide === true) return src;
        const furniture = Array.isArray(src.furniture)
            ? src.furniture.map((item) => {
                  if (!item || typeof item !== "object") return item;
                  if (typeof item.x !== "number" || !Number.isFinite(item.x)) return item;
                  return { ...item, x: item.x + SHIFT };
              })
            : src.furniture;
        return { ...src, furniture, furnitureWide: true };
    }

    return { migrateFurniture, SHIFT };
});
