import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getAthlete } from "../api/athletes";
import Section from "../components/Section";
import { calculateAge } from "../utils/dates";
import ActivityList from "../components/ActivityList";
import StatsPanel from "../components/StatsPanel";
import RunningPerYearChart from "../components/RunningPerYearChart";

/**
 * Page shown at /athletes/:id
 *
 * It has to do three things:
 *  1. read the athlete id from the URL
 *  2. ask the backend for that athlete
 *  3. display the result (or a loading message, or an error)
 *
 * Later steps will fill the empty sections below with real content.
 */
export default function AthletePage() {
  // useParams() returns an object with the dynamic parts of the URL.
  // The route is defined as "/athletes/:id" (see App.jsx), so for the URL
  // "/athletes/3" we get { id: "3" }. Note: it is a STRING, not a number.
  const { id } = useParams();

  // Three pieces of state describe everything this page can be:
  //  - athlete: null while loading, then the data from the backend
  //  - error:   null if all is fine, otherwise a message to display
  // "Loading" is not a separate state: it is simply "athlete is null
  // and there is no error yet".
  const [athlete, setAthlete] = useState(null);
  const [error, setError] = useState(null);

  // useEffect runs code AFTER the page has been drawn. We use it for
  // "side effects": things that reach outside React, such as network calls.
  //
  // The array at the end ([id]) is the list of dependencies: the effect
  // runs again whenever one of them changes. Here, if the URL changes from
  // /athletes/3 to /athletes/4, we load the new athlete.
  useEffect(() => {
    // Imagine the user navigates quickly from athlete 3 to athlete 4.
    // Two requests are in flight, and the answer for 3 could arrive AFTER
    // the answer for 4, overwriting it with the wrong data.
    // This flag protects us: the cleanup function (returned below) runs
    // when the effect is replaced, and marks the old request as outdated.
    let outdated = false;

    getAthlete(id)
      .then((data) => {
        if (!outdated) setAthlete(data);
      })
      .catch((e) => {
        if (!outdated) setError(e.message);
      });

    // The function returned by an effect is its "cleanup".
    return () => {
      outdated = true;
    };
  }, [id]);

  // A second, separate effect: put the athlete's name in the browser tab
  // title. With several tabs open, this helps you tell them apart!
  // Keeping unrelated tasks in separate effects keeps each one simple.
  useEffect(() => {
    if (athlete) document.title = athlete.name;
  }, [athlete]);

  // --- "Early returns": handle the special cases first ---
  // A component can return different things depending on its state.
  // Doing this at the top means the main JSX below can safely assume
  // that `athlete` is not null.
  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (!athlete) return <p>Loading...</p>;

  // `a ?? b` means "use a, unless it is null or undefined, then use b".
  // Heart-rate values are optional, so they may be null.
  // (We don't use `||` because it would also replace the value 0.)
  const showHr = (value) => (value ?? "not set");

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: 20 }}>
      {/* Link navigates inside the app WITHOUT reloading the page.
          A normal <a href> would reload everything from scratch. */}
      <Link to="/">&larr; All athletes</Link>

      <h1>{athlete.name}</h1>

      {/* Main data of the athlete. */}
      <Section title="Profile">
        <p>
          Sex: {athlete.sex === "M" ? "Male" : "Female"} &middot; Age:{" "}
          {calculateAge(athlete.birth_date)} (born {athlete.birth_date})
        </p>
        <p>
          Max HR: {showHr(athlete.max_hr)} &middot; Anaerobic threshold HR:{" "}
          {showHr(athlete.anaerobic_threshold_hr)} &middot; Aerobic threshold
          HR: {showHr(athlete.aerobic_threshold_hr)}
        </p>
      </Section>

      {/* ---- Placeholders: each will be replaced in a later step ---- */}

      <Section title="Statistics">
        {/* Step 7: the component loads and displays the statistics. */}
        <StatsPanel athleteId={id} />
      </Section>

      <Section title="Running time per year">
        {/* Step 8: bar chart with one bar per year. */}
        <RunningPerYearChart athleteId={id} />
      </Section>

      <Section title="Activities">
        {/* Step 5: the component loads and displays the activities.
            `id` comes from the URL (a string), which is fine for building
            the request URL. In step 6 each row will open the detail page. */}
        <ActivityList athleteId={id} />
      </Section>
    </div>
  );
}
