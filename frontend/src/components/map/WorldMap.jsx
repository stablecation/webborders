import { useEffect, useMemo, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { useTheme } from "@/context/ThemeContext";
import { STATUS_COLORS, formatMs, formatRatio, timeAgo } from "@/lib/status";
import { StatusBadge } from "@/components/common/StatusBadge";
import { BOUNDARY_VIEWS, loadBoundaryData } from "./boundaryData";

const PALETTES = {
  dark: { ocean: "#060b14", land: "#111b33", hatch: "#1c2a4a", border: "#22335a", highlight: "#38BDF8" },
  light: { ocean: "#eef3f8", land: "#e2e8f0", hatch: "#cbd5e1", border: "#b6c2d3", highlight: "#0284C7" },
};
const EMPTY_GEOJSON = { type: "FeatureCollection", features: [] };
const TRANSPARENT = "rgba(0,0,0,0)";

function hatchImage(palette) {
  const size = 8;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = palette.land;
  ctx.fillRect(0, 0, size, size);
  ctx.strokeStyle = palette.hatch;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(0, size);
  ctx.lineTo(size, 0);
  ctx.stroke();
  const image = ctx.getImageData(0, 0, size, size);
  return { width: size, height: size, data: new Uint8Array(image.data.buffer) };
}

// Country codes are data keys, not feature IDs: multiple features can share one code.
function fillColor(byCode) {
  const entries = Object.entries(byCode).filter(([code, c]) => code && c.status !== "insufficient_data" && STATUS_COLORS[c.status]);
  if (!entries.length) return TRANSPARENT;
  return ["match", ["get", "iso"], ...entries.flatMap(([code, c]) => [code, STATUS_COLORS[c.status]]), TRANSPARENT];
}

const MapTooltip = ({ hover, info, vantage, windowHours }) => (
  <div
    data-testid="map-country-tooltip"
    className="pointer-events-none absolute z-10 w-64 max-w-[calc(100%_-_16px)] rounded-lg border bg-popover/95 p-3 text-xs shadow-xl backdrop-blur"
    style={{ left: Math.max(8, Math.min(hover.x + 14, hover.width - 270)), top: Math.max(hover.y - 10, 8) }}
  >
    <div className="mb-2 flex items-center justify-between gap-2">
      <span className="truncate text-sm font-semibold">{hover.name}</span>
      <span className="font-mono text-muted-foreground">{hover.iso}</span>
    </div>
    <StatusBadge status={info?.status || "insufficient_data"} confidence={info?.confidence} vantage={vantage} />
    {info ? (
      <dl className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1 font-mono text-[11px]">
        <dt className="text-muted-foreground">Samples</dt><dd>{info.samples}</dd>
        <dt className="text-muted-foreground">Agents</dt><dd>{info.agents}</dd>
        {info.ok_ratio !== undefined && <><dt className="text-muted-foreground">Success</dt><dd>{formatRatio(info.ok_ratio)}</dd></>}
        {info.median_ms !== undefined && info.median_ms !== null && <><dt className="text-muted-foreground">Median</dt><dd>{formatMs(info.median_ms)}</dd></>}
        <dt className="text-muted-foreground">Last</dt><dd>{timeAgo(info.last_at)}</dd>
      </dl>
    ) : (
      <p className="mt-2 text-muted-foreground">No {vantage} measurements in the last {windowHours}h.</p>
    )}
  </div>
);

export const WorldMap = ({ countries = [], vantage = "community", windowHours = 6, onSelect, height = 520, testId = "global-map-container" }) => {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const hoverId = useRef(null);
  const onSelectRef = useRef(onSelect);
  const [ready, setReady] = useState(false);
  const [unavailable, setUnavailable] = useState(false);
  const [dataError, setDataError] = useState(false);
  const [view, setView] = useState("india");
  const [loadedView, setLoadedView] = useState(null);
  const [hover, setHover] = useState(null);
  const { theme } = useTheme();
  const byCode = useMemo(() => Object.fromEntries(countries.map((c) => [c.country, c])), [countries]);

  useEffect(() => {
    onSelectRef.current = onSelect;
  }, [onSelect]);

  useEffect(() => {
    const palette = PALETTES[document.documentElement.classList.contains("dark") ? "dark" : "light"];
    let map;
    try {
      map = new maplibregl.Map({
        container: containerRef.current,
        style: { version: 8, sources: {}, layers: [{ id: "ocean", type: "background", paint: { "background-color": palette.ocean } }] },
        center: [12, 22], zoom: 0.9, minZoom: 0.5, maxZoom: 6, renderWorldCopies: false,
        dragRotate: false, pitchWithRotate: false, attributionControl: false,
      });
    } catch {
      // Unavailable WebGL (e.g. disabled hardware acceleration or a remote browser)
      // must never crash the rest of the React application.
      setUnavailable(true);
      return;
    }
    map.touchZoomRotate.disableRotation();
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    map.addControl(new maplibregl.AttributionControl({ compact: true, customAttribution: "Boundaries: Natural Earth" }));
    map.on("load", () => {
      map.addImage("hatch", hatchImage(palette));
      map.addSource("countries", { type: "geojson", data: EMPTY_GEOJSON, promoteId: "id" });
      map.addLayer({ id: "country-base", type: "fill", source: "countries", paint: { "fill-pattern": "hatch" } });
      map.addLayer({ id: "country-status", type: "fill", source: "countries", paint: { "fill-color": TRANSPARENT, "fill-opacity": ["case", ["boolean", ["feature-state", "hover"], false], 0.95, 0.8] } });
      map.addLayer({ id: "country-line", type: "line", source: "countries", paint: { "line-color": palette.border, "line-width": 0.6 } });
      map.addLayer({ id: "country-hover", type: "line", source: "countries", paint: { "line-color": palette.highlight, "line-width": ["case", ["boolean", ["feature-state", "hover"], false], 1.6, 0] } });
      map.addSource("disputed-boundaries", { type: "geojson", data: "/geo/disputed-boundaries.geojson" });
      map.addLayer({ id: "disputed-boundary", type: "line", source: "disputed-boundaries", paint: {
        "line-color": "#d97706", "line-opacity": 0.8, "line-width": 1.2, "line-dasharray": [2, 2],
      } });
      setReady(true);
    });
    const clearHover = () => {
      if (hoverId.current) map.setFeatureState({ source: "countries", id: hoverId.current }, { hover: false });
      hoverId.current = null;
    };
    map.on("mousemove", "country-base", (e) => {
      const feature = e.features?.[0];
      const id = feature?.properties?.id;
      const iso = feature?.properties?.iso;
      if (!id) { clearHover(); setHover(null); return; }
      if (hoverId.current !== id) {
        clearHover();
        hoverId.current = id;
        map.setFeatureState({ source: "countries", id }, { hover: true });
      }
      map.getCanvas().style.cursor = iso && onSelectRef.current ? "pointer" : "";
      setHover({ x: e.point.x, y: e.point.y, width: containerRef.current.clientWidth, iso, name: feature.properties.name });
    });
    map.on("mouseleave", "country-base", () => { clearHover(); setHover(null); map.getCanvas().style.cursor = ""; });
    map.on("click", "country-base", (e) => {
      const iso = e.features?.[0]?.properties?.iso;
      if (iso && onSelectRef.current) onSelectRef.current(iso);
    });
    mapRef.current = map;
    return () => { map.remove(); mapRef.current = null; };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    map.setPaintProperty("country-status", "fill-color", fillColor(byCode));
  }, [ready, byCode]);

  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    const controller = new AbortController();
    setDataError(false);
    setHover(null);
    hoverId.current = null;
    loadBoundaryData(view, controller.signal).then(data => {
      if (controller.signal.aborted) return;
      map.removeFeatureState({ source: "countries" });
      map.getSource("countries").setData(data);
      setLoadedView(view);
    }).catch(() => {
      if (!controller.signal.aborted) setDataError(true);
    });
    return () => controller.abort();
  }, [ready, view]);

  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    const palette = PALETTES[theme];
    map.setPaintProperty("ocean", "background-color", palette.ocean);
    map.setPaintProperty("country-line", "line-color", palette.border);
    map.setPaintProperty("country-hover", "line-color", palette.highlight);
    map.updateImage("hatch", hatchImage(palette));
  }, [ready, theme]);

  return (
    <div className="relative overflow-hidden rounded-xl border" style={{ height }}>
      <div ref={containerRef} data-testid={testId} className="h-full w-full" aria-label="World availability map" role="region" hidden={unavailable} />
      {unavailable && (
        <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-background p-6 text-center" role="status" data-testid="map-unavailable">
          <p className="font-semibold">Interactive map unavailable</p>
          <p className="max-w-sm text-sm text-muted-foreground">This browser could not initialize the map. Live measurements and country details are still available.</p>
          <a className="rounded-md border px-4 py-2 text-sm font-medium text-primary hover:underline" href="/countries">Browse countries</a>
        </div>
      )}
      {!unavailable && (
        <div className="absolute left-2 top-2 z-10 max-w-[calc(100%_-_4rem)] rounded-md border bg-popover/95 p-2 text-xs shadow-sm">
          <label className="block font-medium" htmlFor={`${testId}-boundary-view`}>Boundary view</label>
          <select id={`${testId}-boundary-view`} className="mt-1 w-full max-w-full rounded border bg-background p-1 text-xs" value={view}
            onChange={event => setView(event.target.value)} data-testid={`${testId}-boundary-view`}>
            {Object.entries(BOUNDARY_VIEWS).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
          </select>
          <p className="mt-1 max-w-52 text-[10px] text-muted-foreground">
            {dataError ? "Unable to load the chosen boundaries." : loadedView !== view ? "Loading boundaries…" : view === "india"
              ? "India’s claimed outline; administration elsewhere." : "Natural Earth’s current-administration view."}
          </p>
          {dataError && <a className="mt-1 block text-primary underline" href="/countries">Browse countries</a>}
        </div>
      )}
      {hover && <MapTooltip hover={hover} info={byCode[hover.iso]} vantage={vantage} windowHours={windowHours} />}
    </div>
  );
};

export const MapLegend = ({ className = "" }) => (
  <div data-testid="map-legend" className={`flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-muted-foreground ${className}`}>
    {[["available", "Available"], ["partial", "Partial"], ["unreachable", "Unreachable"]].map(([s, label]) => (
      <span key={s} className="inline-flex items-center gap-1.5"><span className="h-3 w-3 rounded-sm" style={{ background: STATUS_COLORS[s] }} />{label}</span>
    ))}
    <span className="inline-flex items-center gap-1.5"><span className="hatch h-3 w-3 rounded-sm border" />Insufficient data</span>
    <span className="inline-flex items-center gap-1.5"><span className="w-4 border-t-2 border-dashed border-amber-600" />Disputed or claim boundary</span>
    <span className="basis-full text-[11px]">Boundaries reflect the selected cartographic view, not a sovereignty determination. Colors show reported country-level observations, not measurements throughout the territory.</span>
  </div>
);
