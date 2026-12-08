// Point addressed rate and comment reactions (D-116): of the points a PR comment's fix prompt
// raised, how many the next pushes fixed, and how readers reacted to the comment. Pure, like the
// rest of src/metrics/; the caller splits customer and internal installations.
//
// Decisions:
//  - The window is the 28 days before the report week's end, like Fix Lift (D-114), so a point
//    shown late in a week still gets a few days for its next push.
//  - The rate's base is points on files a later push changed (addressed + improved + not
//    addressed). A file nobody touched ("untouched") says nothing about the point, and a removed
//    file ("gone") cannot be judged; both are reported beside the rate, not inside it.
//  - "pending" is a point whose pull request has no later scored push yet (outcome NULL).
//  - Reactions are read once per pull request when it closes, so the window is on the read time.
//  - Answers from the comment's Useful / Not useful links (D-117) count once per point and voter
//    and fall in the window of the point they answer. "Not useful" over 10% for a criterion is
//    the cue to reword it or raise its bar (Tricorder's threshold, plan Doc).
//
// No failure modes: the rows come from our own query. An outcome string this code does not know
// and a time that does not parse are skipped rather than counted.
import { POINT_OUTCOMES, type PointOutcome } from "../points/outcome";
import { percent, type Week } from "./weekly";

export interface PointRow {
  installation_id: number;
  criterion: string;
  /** null until a later push of the pull request was scored. */
  outcome: string | null;
  at: string;
}

export interface ReactionRow {
  installation_id: number;
  plus_one: number;
  minus_one: number;
  other: number;
  read_at: string;
}

export interface AnswerRow {
  installation_id: number;
  criterion: string;
  /** "useful" or "not_useful". */
  vote: string;
  /** When the answered point was shown. */
  at: string;
}

export interface AnswerShare {
  answers: number;
  notUseful: number;
  /** notUseful / answers, as a percentage. */
  share: number | null;
}

export interface CriterionAnswers extends AnswerShare {
  criterion: string;
}

export interface CriterionRate {
  criterion: string;
  /** Points on files a later push changed (addressed + improved + not addressed). */
  changed: number;
  addressed: number;
  rate: number | null;
}

export interface PointRates {
  from: string;
  to: string;
  points: number;
  pending: number;
  outcomes: Record<PointOutcome, number>;
  /** addressed / (addressed + improved + not addressed), as a percentage. */
  rate: number | null;
  byCriterion: CriterionRate[];
  reactions: { prs: number; withAny: number; share: number | null; plusOne: number; minusOne: number };
  /** Answers to "Was this point useful?", overall and by criterion (most answered first). */
  answers: AnswerShare & { byCriterion: CriterionAnswers[] };
}

export function pointRates(points: PointRow[], reactions: ReactionRow[], week: Week, answers: AnswerRow[] = []): PointRates {
  const x = Date.parse(week.end);
  const y = x - 28 * 86_400_000;
  const arr: PointRow[] = [];
  const tmp: Record<PointOutcome, number> = { addressed: 0, improved: 0, not_addressed: 0, untouched: 0, gone: 0 };
  let n = 0;
  for (const p of points) {
    /** NaN (a time that does not parse) fails both comparisons and is left out. */
    const t = Date.parse(p.at);
    if (t >= y) {
      if (t < x) {
        arr.push(p);
        if (p.outcome === null) {
          n++;
        } else {
          /** Outcome counts of judged points; pending points and unknown outcomes are not counted. */
          if ((POINT_OUTCOMES as readonly string[]).includes(p.outcome)) {
            tmp[p.outcome as PointOutcome]++;
          }
        }
      }
    }
  }
  /** The rate per criterion, most changed first; criteria with no changed file are left out. */
  const list: CriterionRate[] = [];
  for (const k of new Set(arr.map((p) => p.criterion))) {
    const obj: Record<PointOutcome, number> = { addressed: 0, improved: 0, not_addressed: 0, untouched: 0, gone: 0 };
    for (const p of arr) {
      if (p.criterion === k) {
        if (p.outcome !== null) {
          if ((POINT_OUTCOMES as readonly string[]).includes(p.outcome)) {
            obj[p.outcome as PointOutcome]++;
          }
        }
      }
    }
    /** Points on files a later push changed: the rate's base. */
    const val = obj.addressed + obj.improved + obj.not_addressed;
    if (val > 0) {
      list.push({ criterion: k, changed: val, addressed: obj.addressed, rate: percent(obj.addressed, val) });
    }
  }
  list.sort((a, b) => b.changed - a.changed || a.criterion.localeCompare(b.criterion));
  let a1 = 0, a2 = 0, a3 = 0, a4 = 0;
  for (const r of reactions) {
    const t = Date.parse(r.read_at);
    if (t >= y) {
      if (t < x) {
        a1++;
        if (r.plus_one + r.minus_one + r.other > 0) a2++;
        a3 += r.plus_one;
        a4 += r.minus_one;
      }
    }
  }
  const data: AnswerRow[] = [];
  let m = 0;
  for (const a of answers) {
    const t = Date.parse(a.at);
    if (t >= y) {
      if (t < x) {
        data.push(a);
        if (a.vote === "not_useful") m++;
      }
    }
  }
  const res: CriterionAnswers[] = [];
  for (const k of new Set(data.map((a) => a.criterion))) {
    let c1 = 0, c2 = 0;
    for (const a of data) {
      if (a.criterion === k) {
        c1++;
        if (a.vote === "not_useful") c2++;
      }
    }
    res.push({ criterion: k, answers: c1, notUseful: c2, share: percent(c2, c1) });
  }
  res.sort((a, b) => b.answers - a.answers || a.criterion.localeCompare(b.criterion));
  return {
    from: new Date(y).toISOString().slice(0, 10),
    to: week.end,
    points: arr.length,
    pending: n,
    outcomes: tmp,
    rate: percent(tmp.addressed, tmp.addressed + tmp.improved + tmp.not_addressed),
    byCriterion: list,
    reactions: { prs: a1, withAny: a2, share: percent(a2, a1), plusOne: a3, minusOne: a4 },
    answers: { answers: data.length, notUseful: m, share: percent(m, data.length), byCriterion: res },
  };
}
