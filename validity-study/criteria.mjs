// M2b's data, pure: which criteria are studied, the SQL that reads their judgments from
// MergeGrade's file cache, and how cached judgments become one criteria.csv row per file.
import { StudyError } from "./errors.mjs";
import { fileKey } from "./study.mjs";

/** The rubric's criteria in the order the results list them. file_length is kept in the CSV but
 *  left out of the analysis: it measures size, which the models already hold through lines. */
export const CRITERIA = ["error_handling", "analysability", "cohesion", "testability", "naming", "comments", "dead_code", "types", "unchecked_casts", "file_length"];
export const STUDIED = CRITERIA.filter((c) => c !== "file_length");
/** The four criteria the study expects to predict fixes, named before any criterion was analysed. */
export const HYPOTHESES = ["error_handling", "analysability", "cohesion", "testability"];

const BLOB_SHA = /^[0-9a-f]{40}$/;

/** One SELECT over the file cache for every blob in blobs.csv. Shas are checked before they enter
 *  the SQL, so the file cannot carry anything but hex. */
export function criteriaQuery(blobs) {
  const shas = [...new Set(blobs.map((b) => b.blob))];
  const bad = shas.find((sha) => !BLOB_SHA.test(sha));
  if (bad !== undefined) throw new StudyError("blobs.csv", `not a blob sha: ${bad}`);
  if (shas.length === 0) throw new StudyError("blobs.csv", "no blobs");
  return [
    "SELECT blob_sha, rubric_version, created_at,",
    "  json_extract(result_json, '$.criteria') AS criteria,",
    "  json_extract(result_json, '$.confidence') AS confidence",
    "FROM file_cache",
    `WHERE json_extract(result_json, '$.status') = 'scored' AND blob_sha IN (${shas.map((s) => `'${s}'`).join(", ")});`,
    "",
  ].join("\n");
}

/** The newest cached judgment per blob from a `wrangler d1 execute --json` result. */
export function newestJudgments(exported) {
  const results = Array.isArray(exported) ? exported.flatMap((part) => part?.results ?? []) : [];
  const newest = new Map();
  for (const row of results) {
    const held = newest.get(row.blob_sha);
    if (!held || row.created_at > held.created_at) newest.set(row.blob_sha, row);
  }
  return newest;
}

const parsed = (json) => (typeof json === "string" ? JSON.parse(json) : json ?? {});

/** One row per file with a cached judgment: repo, path, then each criterion and its confidence
 *  (empty when the rubric gave none). Files without a judgment are left out and counted by the caller. */
export function criteriaRows(blobs, judgments) {
  return blobs.flatMap((b) => {
    const judgment = judgments.get(b.blob);
    if (!judgment) return [];
    const scores = parsed(judgment.criteria);
    const confidence = parsed(judgment.confidence);
    const row = { repo: b.repo, path: b.path, rubric: judgment.rubric_version };
    for (const c of CRITERIA) {
      row[c] = scores[c] ?? "";
      row[`${c}_conf`] = confidence[c] ?? "";
    }
    return [row];
  });
}

/** Rows of several CSVs joined on the file: every outcome row that has criteria and prior activity. */
export function joinFiles(outcomes, criteria, prior) {
  const criteriaOf = new Map(criteria.map((r) => [fileKey(r), r]));
  const priorOf = new Map(prior.map((r) => [fileKey(r), r]));
  return outcomes.flatMap((o) => {
    const c = criteriaOf.get(fileKey(o));
    const p = priorOf.get(fileKey(o));
    return c && p ? [{ ...o, ...c, priorCommits: p.priorCommits }] : [];
  });
}
