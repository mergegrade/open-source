// E7's estimate, pure. With one before and one after count per unit, a Poisson model with unit
// fixed effects is the same as a binomial model of "after" among the unit's events (conditional
// Poisson). The log ratio of exposures (lines x days) is the offset. exp(split coefficient) is
// the difference-in-differences rate ratio. Intervals come from resampling whole events (a split
// with its controls), which keeps matched units together.
import { seededRandom } from "./e7.mjs";

/** Newton fit of logit(p) = offset + a + b*x on binomial rows {after, total, x, offset}. */
export function fitConditional(rows, steps = 50) {
  let [a, b] = [0, 0];
  for (let i = 0; i < steps; i++) {
    let [ga, gb, haa, hab, hbb] = [0, 0, 0, 0, 0];
    for (const r of rows) {
      const p = 1 / (1 + Math.exp(-(r.offset + a + b * r.x)));
      const w = r.total * p * (1 - p);
      ga += r.after - r.total * p;
      gb += (r.after - r.total * p) * r.x;
      haa += w;
      hab += w * r.x;
      hbb += w * r.x * r.x;
    }
    const det = haa * hbb - hab * hab;
    if (!(det > 1e-12)) return null;
    const da = (hbb * ga - hab * gb) / det;
    const db = (haa * gb - hab * ga) / det;
    [a, b] = [a + da, b + db];
    if (Math.abs(da) + Math.abs(db) < 1e-10) break;
  }
  return { a, b };
}

/** Binomial rows for two windows of each unit; units with no events in either carry nothing. */
export function conditionalRows(units, before, after, count = "fixes") {
  return units
    .map((u) => ({ event: u.event, after: u[after][count], total: u[before][count] + u[after][count], x: u.split ? 1 : 0, offset: Math.log(u[after].exposure / u[before].exposure) }))
    .filter((r) => r.total > 0);
}

/** Rate ratio with a 95% interval and two-sided p from `draws` resamples of whole events. */
export function didRatio(units, before, after, { count = "fixes", draws = 2000, seed = 20261207 } = {}) {
  const fit = fitConditional(conditionalRows(units, before, after, count));
  if (!fit) return null;
  const events = [...new Set(units.map((u) => u.event))];
  const byEvent = new Map(events.map((e) => [e, units.filter((u) => u.event === e)]));
  const random = seededRandom(seed);
  const boots = [];
  for (let d = 0; d < draws; d++) {
    const sample = events.flatMap((_, i) => byEvent.get(events[Math.floor(random() * events.length)]).map((u) => ({ ...u, event: `${u.event}#${i}` })));
    const f = fitConditional(conditionalRows(sample, before, after, count));
    if (f) boots.push(f.b);
  }
  boots.sort((x, y) => x - y);
  const q = (p) => boots[Math.min(boots.length - 1, Math.floor(p * boots.length))];
  const below = boots.reduce((n, x) => n + (x < 0 ? 1 : x === 0 ? 0.5 : 0), 0) / boots.length;
  return { ratio: Math.exp(fit.b), low: Math.exp(q(0.025)), high: Math.exp(q(0.975)), p: Math.min(1, 2 * Math.min(below, 1 - below)), events: events.length };
}
