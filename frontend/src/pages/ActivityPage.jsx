import { useEffect } from "react";
import { Link, useParams } from "react-router-dom";
import { getActivity, getActivityDetails } from "../api/activities";
import ActivityCharts from "../components/ActivityCharts";
import ActivityMap from "../components/ActivityMap";
import Section from "../components/Section";
import ActivityData from "../components/ActivityData";
import ZonePie from "../components/ZonePie";
import { useFetch } from "../hooks/useFetch";
import {
  capitalize,
  formatDateTime,
  formatDistance,
  formatElevationGain,
  formatDuration,
  formatPace,
} from "../utils/format";
import { gpsPoints } from "../utils/gps";
import { getZoneLimits, timeInZones } from "../utils/zones";

/**
 * Page shown at /activities/:id
 * Same structure as AthletePage: read the id from the URL, load the data,
 * handle loading / error / success, then display.
 */
export default function ActivityPage() {
  // For the URL "/activities/42", useParams() gives { id: "42" }.
  const { id } = useParams();

  const { data: activity, error } = useFetch(() => getActivity(id), [id]);

  // The time series (heart rate, GPS...) are loaded HERE, once, because
  // three parts of the page use them: the zones pie, the map and the charts.
  // If they were not downloaded yet, the first call can take a few seconds.
  const {
    data: details,
    error: detailsError,
    loading: detailsLoading,
  } = useFetch(() => getActivityDetails(id), [id]);

  // Put the activity name in the browser tab title.
  useEffect(() => {
    if (activity) document.title = activity.name;
  }, [activity]);

  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (!activity) return <p>Loading...</p>;

  // Pace only makes sense for running, so we show that row conditionally.
  const isRunning = activity.sport === "running";

  // Heart-rate zones. `limits` is null when the activity has none.
  const limits = getZoneLimits(activity);
  const zoneSeconds = details && limits
    ? timeInZones(details.time_s, details.heart_rate, limits)
    : null;
  const route = details ? gpsPoints(details) : [];

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: 20 }}>
      {/* The activity knows its athlete (athlete_id), so we can link back. */}
      <Link to={`/athletes/${activity.athlete_id}`}>&larr; Back to athlete</Link>

      <h1>{activity.name}</h1>
      <Link
        to={`/activities/${activity.id}/edit`}
        target="_blank"
        rel="noopener noreferrer"
      >
        <button type="button">Edit</button>
      </Link>

      <Section title="Summary">
        {/* Pie on the left, text on the right. flexWrap puts the pie
            above the text when the window is too narrow for both. */}
        <div style={{ display: "flex", flexWrap: "wrap", gap: 24, alignItems: "flex-start" }}>
          

          <dl
            style={{
              flex: "1 1 320px",
              minWidth: 0,
              display: "grid",
              gridTemplateColumns: "160px 1fr", // fixed label column, flexible value column
              rowGap: 8,
              margin: 0,
            }}
          >
            <dt>Sport</dt>
            <dd>{capitalize(activity.sport)} ({activity.sport_category})</dd>

            <dt>Description</dt>
            <dd>{activity.description}</dd>

            <dt>Start</dt>
            <dd>{formatDateTime(activity.start_time)}</dd>

            <dt>Duration</dt>
            <dd>{formatDuration(activity.duration_s)}</dd>

            <dt>Distance</dt>
            <dd>{formatDistance(activity.distance_m)}</dd>

            <dt>Elevation gain</dt>
            <dd>{formatElevationGain(activity.elevationGain_m)}</dd>

            {/* Conditional rendering: `cond && <jsx>`. A fragment <>...</>
                groups the two elements without adding an extra HTML tag. */}
            {isRunning && (
              <>
                <dt>Average pace</dt>
                <dd>{formatPace(activity.duration_s, activity.distance_m)}</dd>
              </>
            )}

            <dt>Average HR</dt>
            <dd>{activity.avg_hr ? `${activity.avg_hr} bpm` : "-"}</dd>

            <dt>Source</dt>
            <dd>{activity.source}</dd>
          </dl>

          {limits && detailsLoading && (
            <p style={{ flex: "0 0 220px", margin: 0, color: "#888", textAlign: "left" }}>
              Loading time in zones...
            </p>
          )}
          {zoneSeconds && <ZonePie seconds={zoneSeconds} limits={limits} />}

        </div>
      </Section>

      {/* No GPS (indoor activity, strength session...) -> no map section. */}
      {route.length >= 2 && (
        <Section title="Map">
          <ActivityMap points={route} />
        </Section>
      )}

      <Section title="Details">
        {detailsError ? (
          <p style={{ color: "red" }}>{detailsError}</p>
        ) : detailsLoading ? (
          <p>Loading details... (if they were not downloaded yet, this can take a few seconds)</p>
        ) : (
          <ActivityCharts details={details} sport={activity.sport} limits={limits} />
        )}
      </Section>

      <Section title="All data">
        <ActivityData activityId={id} />
      </Section>
    </div>
  );
}