import { CircleMarker, MapContainer, Polyline, TileLayer, Tooltip } from "react-leaflet";
// Leaflet's own stylesheet: without it the map tiles are scattered
// around the page instead of forming a map.
import "leaflet/dist/leaflet.css";

/**
 * Map with the GPS trace of an activity.
 *
 * Props:
 *  - points: [[lat, lon], ...], at least two (see gpsPoints() in utils/gps.js)
 *
 * The map picture itself (the "tiles") comes from OpenStreetMap's public
 * server, so the browser needs internet access to draw the background.
 * The trace is drawn on top by Leaflet.
 */
export default function ActivityMap({ points }) {
  const start = points[0];
  const finish = points[points.length - 1];

  return (
    <MapContainer
      // Zoom so that the whole trace fits, with a small margin.
      bounds={points}
      boundsOptions={{ padding: [20, 20] }}
      style={{ height: 380, width: "100%", borderRadius: 6 }}
    >
      <TileLayer
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        maxZoom={19}
      />
      <Polyline positions={points} pathOptions={{ color: "#1c7ed6", weight: 4, opacity: 0.85 }} />

      {/* CircleMarker instead of the usual pin: Leaflet's pin images are
          not found by bundlers like Vite unless you add extra setup. */}
      <CircleMarker
        center={start}
        radius={7}
        pathOptions={{ color: "#fff", weight: 2, fillColor: "#2b8a3e", fillOpacity: 1 }}
      >
        <Tooltip>Start</Tooltip>
      </CircleMarker>
      <CircleMarker
        center={finish}
        radius={7}
        pathOptions={{ color: "#fff", weight: 2, fillColor: "#e03131", fillOpacity: 1 }}
      >
        <Tooltip>Finish</Tooltip>
      </CircleMarker>
    </MapContainer>
  );
}