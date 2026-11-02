import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getActivity } from "../api/activities";
import Section from "../components/Section";
import {
  capitalize,
  formatDateTime,
  formatDistance,
  formatDuration,
  formatPace,
} from "../utils/format";

/**
 * Page shown at /activities/:id
 *
 * Same structure as AthletePage: read the id from the URL, load the data,
 * handle the three states (loading / error / success), then display.
 * Recognising this recurring pattern is a big part of learning React.
 * (In step 10 we could extract it into a reusable "useFetch" hook.)
 */
export default function ActivityPage() {
  // For the URL "/activities/42", useParams() gives { id: "42" }.
  const { id } = useParams();

  const [activity, setActivity] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    // Ignore answers that arrive after the id has changed (see AthletePage).
    let outdated = false;

    getActivity(id)
      .then((data) => {
        if (!outdated) setActivity(data);
      })
      .catch((e) => {
        if (!outdated) setError(e.message);
      });

    return () => {
      outdated = true;
    };
  }, [id]);

  // Put the activity name in the browser tab title, so that several
  // open tabs can be told apart.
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
        {/* <dl> is the HTML element for "label: value" pairs:
            <dt> = term (label), <dd> = description (value).
            The CSS grid puts the labels in a left column and the values
            in a right column, so everything lines up. */}
        <dl
          style={{
            display: "grid",
            gridTemplateColumns: "160px 1fr", // fixed label column, flexible value column
            rowGap: 8,
            margin: 0,
          }}
        >
          <dt>Sport</dt>
          <dd>{capitalize(activity.sport)}</dd>

          <dt>Start</dt>
          <dd>{formatDateTime(activity.start_time)}</dd>

          <dt>Duration</dt>
          <dd>{formatDuration(activity.duration_s)}</dd>

          <dt>Distance</dt>
          <dd>{formatDistance(activity.distance_m)}</dd>

          {/* Conditional rendering: `cond && <jsx>` draws the JSX only if
              cond is true. A fragment <>...</> groups the two elements
              without adding an extra HTML tag. */}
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

      {/* Placeholder: after the Garmin download we will have second-by-second
          data (heart rate, pace, GPS track) to plot here. */}
      <Section title="Details">
        <p style={{ color: "#888" }}>
          Coming soon: heart rate and pace charts, map.
        </p>
      </Section>
    </div>
  );
}
