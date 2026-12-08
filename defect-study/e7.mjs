// E7, pure logic: does splitting a long file into several reduce later defect fixes on the same
// code? A split is a natural experiment: the code stays, only the file length changes. Each split
// is compared with similar files that were not split (difference in differences). 7-splits.mjs
// does the git I/O; 8-e7-analyze.mjs the report.
import { isCodePath, isTestPath, patchLines } from "./szz.mjs";
import { isDefectFix } from "./szz.mjs";

export const DAY = 86_400;
export const SPLIT = { minLines: 400, minDrop: 0.4, minMoved: 0.5, minFamilyLines: 10, minFromSource: 0.5, maxAdded: 15, maxFamily: 10 };
/** Generated, vendored and documentation paths: their "splits" are copies, not refactors. */
const NOT_SOURCE = /(^|\/)(node_modules|vendor(ed)?|dist|build|generated|__generated__|docs?|examples?|fixtures?)\/|\.d\.ts$|\.min\.js$/i;
/** Windows in days around the split, [start, end). The first 30 days after are the split's own
 *  aftermath and are reported apart, not in the main estimate. */
export const WINDOWS = { pre2: [-360, -180], pre: [-180, 0], early: [0, 30], post: [30, 210] };

/** `git log --format=@%H %ct %s --numstat` output as commits with their touched paths. */
export function parseLog(text) {
  const commits = [];
  for (const line of text.split("\n")) {
    if (line.startsWith("@")) {
      const [sha, ct, ...subject] = line.slice(1).split(" ");
      commits.push({ sha, t: Number(ct), subject: subject.join(" "), files: [] });
    } else if (line.includes("\t") && commits.length) {
      const [added, deleted, path] = line.split("\t");
      commits.at(-1).files.push({ path, added: Number(added) || 0, deleted: Number(deleted) || 0 });
    }
  }
  return commits;
}

/** path -> [{sha, t, fix}] for every commit that touched it. */
export function pathIndex(commits) {
  const index = new Map();
  for (const c of commits) {
    const entry = { sha: c.sha, t: c.t, fix: isDefectFix(c.subject) };
    for (const f of c.files) index.set(f.path, [...(index.get(f.path) ?? []), entry]);
  }
  return index;
}

/** Fix and other commits touching any of `paths` in a window, each commit counted once even
 *  when it touches several of the paths (a split file's fix would otherwise count per piece). */
export function windowCounts(index, paths, t0, [from, to]) {
  const seen = new Map();
  for (const p of paths) for (const c of index.get(p) ?? []) if (c.t >= t0 + from * DAY && c.t < t0 + to * DAY) seen.set(c.sha, c.fix);
  const fixes = [...seen.values()].filter(Boolean).length;
  return { fixes, commits: seen.size };
}

const studied = (path) => isCodePath(path) && !isTestPath(path) && !NOT_SOURCE.test(path);

/** Files a commit cut by at least SPLIT.minDrop of a SPLIT.minLines file, before line counts
 *  are known: deleted minus added must reach the drop on the smallest qualifying file. */
export const shrinkCandidates = (commit) =>
  commit.files.filter((f) => studied(f.path) && f.deleted - f.added >= SPLIT.minLines * SPLIT.minDrop);

/** Whether the file shrank enough, given its line count before the commit. */
export const shrankEnough = (file, linesBefore) => linesBefore >= SPLIT.minLines && file.deleted - file.added >= SPLIT.minDrop * linesBefore;

/** The split's family and the share of the shrunk file's lines that moved into new files.
 *  `patches` maps each path in the commit to its unified diff. Amendment 1 (2026-12-07): the
 *  source must remain (a source that disappears was moved, not split), a receiving file must take
 *  at least half of its own lines from the source (so a mass move of unrelated files that share a
 *  few lines is not a family), and a family has at most SPLIT.maxFamily files. */
export function splitFamily(source, newPaths, patches, sourceStillExists) {
  const removed = new Set(patchLines(patches.get(source), "-"));
  const receivers = newPaths.filter(studied).map((p) => {
    const added = patchLines(patches.get(p), "+");
    return { path: p, added: added.length, lines: added.filter((l) => removed.has(l)) };
  });
  const family = receivers.filter((r) => r.lines.length >= SPLIT.minFamilyLines && r.lines.length >= SPLIT.minFromSource * r.added);
  const moved = new Set(family.flatMap((r) => r.lines));
  const paths = [source, ...family.map((r) => r.path)];
  const movedShare = removed.size ? moved.size / removed.size : 0;
  const isSplit = sourceStillExists && family.length >= 1 && family.length < SPLIT.maxFamily && movedShare >= SPLIT.minMoved;
  return { paths, movedShare, isSplit };
}

/** A commit that adds many files at once is a reorganization or an import, not a split. */
export const massChange = (addedPaths) => addedPaths.length > SPLIT.maxAdded;

/** The `k` candidates closest to the split file before the split: log lines, prior fixes and
 *  prior commits, each on a log scale so a busy file is not matched with an idle one. */
export function nearestControls(target, candidates, k = 3) {
  const near = (a, b) => Math.abs(Math.log1p(a ?? 0) - Math.log1p(b ?? 0));
  // Amendment 2 (2026-12-07): also the fixes 361-181 days before, so a control follows the same
  // trajectory into the split (run 1 failed the pre-trend check).
  const distance = (c) => Math.abs(Math.log(c.lines) - Math.log(target.lines)) + near(c.preFixes, target.preFixes) + near(c.preCommits, target.preCommits) + near(c.pre2Fixes, target.pre2Fixes);
  return [...candidates].sort((a, b) => distance(a) - distance(b) || a.path.localeCompare(b.path)).slice(0, k);
}

/** A small deterministic generator, so control sampling repeats exactly. */
export function seededRandom(seed) {
  let s = seed >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32);
}
