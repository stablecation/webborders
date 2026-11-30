import { useEffect, useMemo, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { useTheme } from "@/context/ThemeContext";
import { STATUS_COLORS, formatMs, formatRatio, timeAgo } from "@/lib/status";
import { StatusBadge } from "@/components/common/StatusBadge";

const PALETTES = {
  dark: { ocean: "#060b14", land: "#111b33", hatch: "#1c2a4a", border: "#22335a", highlight: "#38BDF8" },
  light: { ocean: "#eef3f8", land: "#e2e8f0", hatch: "#cbd5e1", border: "#b6c2d3", highlight: "#0284C7" },
};
const GEOJSON_URL = () => new URL("/geo/countries.geojson", window.location.href).href;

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

const fillColor = ["match", ["coalesce", ["feature-state", "status"], "none"],
  "available", STATUS_COLORS.available, "partial", STATUS_COLORS.partial, "unreachable", STATUS_COLORS.unreachable, "rgba(0,0,0,0)"];

const MapTooltip = ({ hover, info, vantage, windowHours }) => (
  <div
    data-testid="map-country-tooltip"
    className="pointer-events-none absolute z-10 w-64 rounded-lg border bg-popover/95 p-3 text-xs shadow-xl backdrop-blur"
    style={{ left: Math.min(hover.x + 14, hover.width - 270), top: Math.max(hover.y - 10, 8) }}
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
      map.addSource("countries", { type: "geojson", data: GEOJSON_URL(), promoteId: "iso" });
      map.addLayer({ id: "country-base", type: "fill", source: "countries", paint: { "fill-pattern": "hatch" } });
      map.addLayer({ id: "country-status", type: "fill", source: "countries", paint: { "fill-color": fillColor, "fill-opacity": ["case", ["boolean", ["feature-state", "hover"], false], 0.95, 0.8] } });
      map.addLayer({ id: "country-line", type: "line", source: "countries", paint: { "line-color": palette.border, "line-width": 0.6 } });
      map.addLayer({ id: "country-hover", type: "line", source: "countries", paint: { "line-color": palette.highlight, "line-width": ["case", ["boolean", ["feature-state", "hover"], false], 1.6, 0] } });
      setReady(true);
    });
    const clearHover = () => {
      if (hoverId.current) map.setFeatureState({ source: "countries", id: hoverId.current }, { hover: false });
      hoverId.current = null;
    };
    map.on("mousemove", "country-base", (e) => {
      const feature = e.features?.[0];
      const iso = feature?.properties?.iso;
      if (!iso) { clearHover(); setHover(null); return; }
      if (hoverId.current !== iso) {
        clearHover();
        hoverId.current = iso;
        map.setFeatureState({ source: "countries", id: iso }, { hover: true });
      }
      map.getCanvas().style.cursor = "pointer";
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
    map.removeFeatureState({ source: "countries" });
    Object.values(byCode).forEach((c) => {
      if (c.status !== "insufficient_data") map.setFeatureState({ source: "countries", id: c.country }, { status: c.status });
    });
  }, [ready, byCode]);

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
  </div>
);
