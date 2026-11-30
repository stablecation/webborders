// Geographic presentation is separate from the country code declared by an agent.
export const BOUNDARY_VIEWS = {
  india: "India (official claims)",
  administration: "Current administration",
};
const INDIA_OVERRIDES = new Set(["IND", "PAK", "CHN"]);
const INDIA_VIEW_REMOVALS = new Set(["KAS"]); // Siachen is included in India's claim in this view.

export function boundaryFeatures(world, indian, view) {
  if (view === "administration") return world;
  const overrides = new Map(indian.features.map(feature => [feature.properties.id, feature]));
  if ([...INDIA_OVERRIDES].some(id => !overrides.has(id))) throw new Error("India boundary layer is incomplete");
  return {
    type: "FeatureCollection",
    features: world.features
      .filter(feature => !INDIA_VIEW_REMOVALS.has(feature.properties.id))
      .map(feature => INDIA_OVERRIDES.has(feature.properties.id) ? overrides.get(feature.properties.id) : feature),
  };
}

async function readGeoJSON(path, signal) {
  const response = await fetch(path, { signal });
  if (!response.ok) throw new Error("Could not load map boundaries");
  const data = await response.json();
  if (data.type !== "FeatureCollection" || !Array.isArray(data.features)) throw new Error("Invalid map data");
  return data;
}

export async function loadBoundaryData(view, signal) {
  const [world, indian] = await Promise.all([
    readGeoJSON("/geo/countries.geojson", signal),
    view === "india" ? readGeoJSON("/geo/india-view.geojson", signal) : Promise.resolve(null),
  ]);
  return boundaryFeatures(world, indian, view);
}
