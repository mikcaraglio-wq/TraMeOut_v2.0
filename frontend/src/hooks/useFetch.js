import { useEffect, useState } from "react";

/**
 * Loads data when a component appears (or when `deps` change).
 * It replaces the same ~20 lines that were copied into five components:
 * state for data and error, an effect, and the "outdated answer" guard.
 *
 * Usage:
 *   const { data, error, loading } = useFetch(() => getAthlete(id), [id]);
 *
 * Parameters:
 *  - fetcher: a function that STARTS the request and returns a promise.
 *             (We pass a function, not a promise, so we decide when it runs.)
 *  - deps:    when any value in this array changes, the data is reloaded.
 *             Same meaning as the dependency array of useEffect.
 *
 * Returns:
 *  - data:    null until loaded, then the result
 *  - error:   null, or the error message
 *  - loading: true while waiting
 */
export function useFetch(fetcher, deps) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    // Ignore answers that arrive after the component changed its mind
    // (new id) or disappeared. See AthletePage in step 4.
    let outdated = false;

    setData(null); // show "loading" again when the deps change
    setError(null);

    fetcher()
      .then((result) => {
        if (!outdated) setData(result);
      })
      .catch((e) => {
        if (!outdated) setError(e.message);
      });

    return () => {
      outdated = true;
    };
    // `fetcher` is a new function at every render, so including it would
    // reload endlessly. We deliberately depend only on `deps`.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return { data, error, loading: data === null && error === null };
}