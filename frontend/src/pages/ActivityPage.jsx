import { useEffect } from "react";
import { Link, useParams } from "react-router-dom";
import { getActivity } from "../api/activities";
import ActivityCharts from "../components/ActivityCharts";
import Section from "../components/Section";
import ActivityData from "../components/ActivityData";
import { useFetch } from "../hooks/useFetch";
import {
  capitalize,
  formatDateTime,
  formatDistance,
  formatElevationGain,
  formatDuration,
  formatPace,
} from "../utils/format";

/**
 * Page shown at /activities/:id
 * Same structure as AthletePage: read the id from the URL, load the data,
 * handle loading / error / success, then display.
 */
export default function ActivityPage() {
  // For the URL "/activities/42", useParams() gives { id: "42" }.
  const { id } = useParams();

  const { data: activity, error } = useFetch(() => getActivity(id), [id]);

  // Put the activity name in the browser tab title.
  useEffect(() => {
    if (activity) document.title = activity.name;
  }, [activity]);

  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (!activity) return <p>Loading...</p>;

  // Pace only makes sense for running, so we show that row conditionally.
  const isRunning = activity.sport === "running";

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: 20 }}>
      {/* The activity knows its athlete (athlete_id), so we can link back. */}
      <Link to={`/athletes/${activity.athlete_id}`}>&larr; Back to athlete</Link>

      <h1>{activity.name}</h1>

      <Section title="Summary">
        <dl
          style={{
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
      </Section>

      <Section title="Details">
        <ActivityCharts activityId={id} sport={activity.sport} />
      </Section>

      <Section title="All data">
        <ActivityData activityId={id} />
      </Section>
    </div>
  );
}