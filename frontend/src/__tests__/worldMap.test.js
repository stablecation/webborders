import { act } from "react";
import { createRoot } from "react-dom/client";
import maplibregl from "maplibre-gl";
import { WorldMap } from "@/components/map/WorldMap";

jest.mock("maplibre-gl", () => ({
  __esModule: true,
  default: {
    Map: jest.fn(),
    NavigationControl: jest.fn(),
    AttributionControl: jest.fn(),
  },
}));
jest.mock("@/context/ThemeContext", () => ({ useTheme: () => ({ theme: "dark" }) }));
jest.mock("@/components/common/StatusBadge", () => ({ StatusBadge: () => null }));

describe("WorldMap WebGL compatibility", () => {
  let host;
  let root;
  let oldActEnvironment;

  beforeEach(() => {
    oldActEnvironment = global.IS_REACT_ACT_ENVIRONMENT;
    global.IS_REACT_ACT_ENVIRONMENT = true;
    host = document.createElement("div");
    document.body.appendChild(host);
    root = createRoot(host);
    maplibregl.Map.mockReset();
  });

  afterEach(() => {
    act(() => root.unmount());
    host.remove();
    global.IS_REACT_ACT_ENVIRONMENT = oldActEnvironment;
  });

  it("keeps the surrounding page usable when map initialization throws", () => {
    maplibregl.Map.mockImplementation(() => { throw new Error("Failed to initialize WebGL"); });
    act(() => root.render(<><h1>WebBorders</h1><WorldMap /></>));

    expect(host.querySelector("h1").textContent).toBe("WebBorders");
    const fallback = host.querySelector('[data-testid="map-unavailable"]');
    expect(fallback).not.toBeNull();
    expect(fallback.querySelector("a").getAttribute("href")).toBe("/countries");
    expect(host.querySelector('[data-testid="global-map-container"]').hidden).toBe(true);
  });

  it("preserves the interactive map when initialization succeeds", () => {
    const map = {
      touchZoomRotate: { disableRotation: jest.fn() },
      addControl: jest.fn(),
      on: jest.fn(),
      remove: jest.fn(),
    };
    maplibregl.Map.mockImplementation(() => map);
    act(() => root.render(<WorldMap />));

    expect(host.querySelector('[data-testid="map-unavailable"]')).toBeNull();
    expect(host.querySelector('[data-testid="global-map-container"]').hidden).toBe(false);
    expect(map.on).toHaveBeenCalledWith("load", expect.any(Function));
    act(() => root.render(null));
    expect(map.remove).toHaveBeenCalledTimes(1);
  });
});
