import { useEffect } from "react";
import { Link, useParams } from "react-router-dom";
import { getAthlete } from "../api/athletes";
import ActivityList from "../components/ActivityList";
import RunningPerYearChart from "../components/RunningPerYearChart";
import Section from "../components/Section";
import StatsPanel from "../components/StatsPanel";
import { useFetch } from "../hooks/useFetch";
import { calculateAge } from "../utils/dates";

/**
 * Page shown at /athletes/:id
 *
 * It reads the athlete id from the URL, loads the athlete, and arranges
 * the sections. Each section component loads its own data.
 */
export default function AthletePage() {
  // useParams() returns the dynamic parts of the URL. For "/athletes/3"
  // we get { id: "3" }. Note: it is a STRING, not a number.
  const { id } = useParams();

  const { data: athlete, error } = useFetch(() => getAthlete(id), [id]);

  // Put the athlete's name in the browser tab title: with several tabs
  // open, this helps you tell them apart. A separate effect keeps each
  // effect simple.
  useEffect(() => {
    if (athlete) document.title = athlete.name;
  }, [athlete]);

  // "Early returns": handle the special cases first, so the main JSX
  // below can safely assume that `athlete` is not null.
  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (!athlete) return <p>Loading...</p>;

  // `a ?? b` means "use a, unless it is null or undefined, then use b".
  // Heart-rate values are optional, so they may be null.
  const showHr = (value) => value ?? "not set";

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: 20 }}>
      {/* Link navigates inside the app WITHOUT reloading the page. */}
      <Link to="/">&larr; All athletes</Link>

      <h1>{athlete.name}</h1>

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

      <Section title="Statistics">
        <StatsPanel athleteId={id} />
      </Section>

      <Section title="Running time per year">
        <RunningPerYearChart athleteId={id} />
      </Section>

      <Section title="Activities">
        <ActivityList athleteId={id} />
      </Section>
    </div>
  );
}