/* Natural Earth geography is shipped with the site; no tile server or API key. */
window.EOEMaps = {
  enablePageScroll(map) {
    map.scrollWheelZoom.disable();
    // Keep two-finger zoom and marker taps available without grabbing a swipe.
    if (navigator.maxTouchPoints || matchMedia("(any-pointer: coarse)").matches) {
      const pan = L.control({ position: "topright" });
      pan.onAdd = () => {
        const button = L.DomUtil.create("button", "map-pan-toggle");
        button.type = "button";
        button.setAttribute("aria-controls", map.getContainer().id);
        L.DomEvent.disableClickPropagation(button);
        const setPan = (enabled) => {
          if (enabled) map.dragging.enable();
          else map.dragging.disable();
          button.textContent = enabled ? "Done moving" : "Move map";
          button.setAttribute("aria-pressed", String(enabled));
        };
        setPan(false);
        button.onclick = () => setPan(!map.dragging.enabled());
        map.on("popupopen", () => setPan(false));
        map.getContainer().addEventListener("keydown", (event) => {
          if (event.key === "Escape") setPan(false);
        });
        map.on("eoe:reset", () => setPan(false));
        return button;
      };
      pan.addTo(map);
    }
    let popup;
    map.on("popupopen", (event) => { popup = event.popup; });
    map.on("popupclose", () => { popup = null; });
    map.on("resize", () => popup?.update());
  },
  createBaseLayer(theme = "dark") {
    const light = theme === "light";
    return L.geoJSON(window.EOE_LAND, {
      interactive: false,
      smoothFactor: 0.5,
      style: {
        color: light ? "#99928a" : "#7b8297",
        weight: 0.7,
        fillColor: light ? "#ddd6c9" : "#373a49",
        fillOpacity: 1,
      },
      attribution:
        '<a href="https://www.naturalearthdata.com/about/terms-of-use/">Natural Earth</a> · geographic context; no historical political boundaries',
    });
  },
  createLabelLayer(theme = "dark") {
    const labels = [
      [43, -38, "Atlantic Ocean", 1],
      [10, -125, "Pacific Ocean", 1],
      [64, 7, "Norwegian Sea", 4],
      [39, 15, "Mediterranean Sea", 4],
      [14, 67, "Indian Ocean", 2],
    ];
    const LabelLayer = L.Layer.extend({
      onAdd(map) {
        this.map = map;
        this.group = L.layerGroup().addTo(map);
        this.update = () => {
          this.group.clearLayers();
          for (const [lat, lon, name, minZoom] of labels) {
            if (map.getZoom() < minZoom) continue;
            L.marker([lat, lon], {
              interactive: false,
              keyboard: false,
              icon: L.divIcon({
                className: "eoe-map-label " + theme,
                html: name,
                iconSize: [130, 20],
                iconAnchor: [65, 10],
              }),
            }).addTo(this.group);
          }
        };
        map.on("zoomend", this.update);
        this.update();
      },
      onRemove(map) {
        map.off("zoomend", this.update);
        map.removeLayer(this.group);
      },
    });
    return new LabelLayer();
  },
};
