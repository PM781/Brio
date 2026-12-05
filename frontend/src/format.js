export const inr = (n) =>
  "₹" + Number(n || 0).toLocaleString("en-IN", { maximumFractionDigits: 0 });

export const tonnes = (n) =>
  Number(n || 0).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

// Local calendar date as YYYY-MM-DD (toISOString would shift to UTC and can be off by a day).
export function isoDate(d) {
  const p = (x) => String(x).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export function parseIso(s) {
  const [y, m, d] = s.split("-").map(Number);
  return new Date(y, m - 1, d);
}

export function shiftDate(iso, period, dir) {
  const d = parseIso(iso);
  if (period === "daily") d.setDate(d.getDate() + dir);
  else if (period === "weekly") d.setDate(d.getDate() + 7 * dir);
  else if (period === "monthly") d.setMonth(d.getMonth() + dir, 1);
  else if (period === "half_yearly") d.setMonth(d.getMonth() + 6 * dir, 1);
  else d.setFullYear(d.getFullYear() + dir, 0, 1);
  return isoDate(d);
}
