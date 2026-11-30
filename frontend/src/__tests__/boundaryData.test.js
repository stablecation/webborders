import fs from "fs";
import path from "path";
import { boundaryFeatures } from "@/components/map/boundaryData";

const read = name => JSON.parse(fs.readFileSync(path.resolve(__dirname, "../../public/geo", name + ".geojson"), "utf8"));
const world = read("countries");
const india = read("india-view");
const disputed = read("disputed-boundaries");

function inRing([x, y], ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
function contains(feature, point) {
  const { type, coordinates } = feature.geometry;
  const polygons = type === "Polygon" ? [coordinates] : coordinates;
  return polygons.some(([outer, ...holes]) => inRing(point, outer) && !holes.some(hole => inRing(point, hole)));
}

test("all worldwide map features have unique identifiers independent of country codes", () => {
  expect(world.features.length).toBeGreaterThan(250);
  const ids = world.features.map(feature => feature.properties.id);
  expect(ids.every(Boolean)).toBe(true);
  expect(new Set(ids).size).toBe(ids.length);
  expect(disputed.features.length).toBeGreaterThan(0);
});

test("India viewpoint includes claimed territory without overlapping neighboring polygons", () => {
  const selected = boundaryFeatures(world, india, "india");
  const regional = selected.features.filter(feature => ["IND", "PAK", "CHN", "KAS"].includes(feature.properties.id));
  expect(regional.length).toBe(3);
  for (const point of [[77.209, 28.6139], [74.31, 35.92], [73.47, 34.37], [79.3, 35.1]]) {
    expect(regional.filter(feature => contains(feature, point)).map(feature => feature.properties.id)).toEqual(["IND"]);
  }
  expect(selected.features.find(feature => feature.properties.id === "IND").properties.iso).toBe("IN");
  expect(selected.features.find(feature => feature.properties.id === "FRA")).toBe(world.features.find(feature => feature.properties.id === "FRA"));
  expect(boundaryFeatures(world, null, "administration")).toBe(world);
});

test("an incomplete India viewpoint cannot silently display incorrect boundaries", () => {
  expect(() => boundaryFeatures(world, { features: [] }, "india")).toThrow("incomplete");
});
