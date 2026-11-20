// Small helper functions about dates.
//
// Why a separate "utils" folder? A function that doesn't depend on React
// (it just takes values and returns a value) is called a "pure function".
// Keeping these separate from components makes them easy to reuse and,
// later, easy to test on their own.

/**
 * Compute an age in full years from a birth date.
 *
 * @param {string} birthDate - a date as sent by the API, e.g. "1990-05-23"
 * @returns {number} the age in years
 */
export function calculateAge(birthDate) {
  // We split the string by hand instead of using `new Date("1990-05-23")`.
  // Reason: JavaScript reads that format as UTC midnight, and depending on
  // your timezone it can then shift to the previous day. A classic bug!
  const [year, month, day] = birthDate.split("-").map(Number);

  const today = new Date();
  let age = today.getFullYear() - year;

  // getMonth() counts from 0 (January = 0), so we add 1 to compare
  // it with the month coming from the string (January = 1).
  const monthNow = today.getMonth() + 1;
  const dayNow = today.getDate();

  // If the birthday has not happened yet this year, the person is
  // one year younger than the simple subtraction says.
  const birthdayNotYetReached =
    monthNow < month || (monthNow === month && dayNow < day);
  if (birthdayNotYetReached) age -= 1;

  return age;
}

/** A Date -> "2025-03-14" in LOCAL time (toISOString would use UTC and can shift the day). */
export function toIsoDate(date) {
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
}

/** `from` minus a number of days, as a new Date. */
export function daysBefore(days, from = new Date()) {
  const date = new Date(from);
  date.setDate(date.getDate() - days);
  return date;
}

/** `from` minus a number of calendar months; 31 March - 1 month = 28/29 February. */
export function monthsBefore(months, from = new Date()) {
  const day = from.getDate();
  const date = new Date(from.getFullYear(), from.getMonth() - months, 1);
  const lastDay = new Date(date.getFullYear(), date.getMonth() + 1, 0).getDate();
  date.setDate(Math.min(day, lastDay));
  return date;
}