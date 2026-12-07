// E7 step 7: find splits of long files in each study repository's git history and match each with
// three files that were not split. Clones bare, shallow since 2022-06-01, into E7_REPOS (default
// ~/projects/mergegrade-e7-repos); writes e7/<owner>__<name>.json per repository (resumable) and
// then e7-events.csv and e7-units.csv.
//   node 7-splits.mjs            (all repositories in ../validity-study/repos.txt)
//   node 7-splits.mjs vuejs/core (one)
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { writeCsv } from "../validity-study/csv.mjs";
import { runIfMain } from "../validity-study/main.mjs";
import { parseRepoList } from "../validity-study/study.mjs";
import { DAY, WINDOWS, massChange, nearestControls, parseLog, pathIndex, seededRandom, shrankEnough, shrinkCandidates, splitFamily, windowCounts } from "./e7.mjs";
import { isCodePath, isTestPath } from "./szz.mjs";

const SINCE = "2022-06-01";
/** Splits from here to the last date whose 210-day window ends before the run. */
const FIRST = Date.parse("2023-06-01") / 1000;
const LAST = Date.parse("2026-05-10") / 1000;
const ROOT = process.env.E7_REPOS ?? join(homedir(), "projects", "mergegrade-e7-repos");
const CONTROL_SAMPLE = 40;

const git = (dir, args) => execFileSync("git", args, { cwd: dir, maxBuffer: 1 << 30, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] });
const tryGit = (dir, args) => {
  try {
    return git(dir, args);
  } catch {
    return null;
  }
};
const lineCount = (dir, spec) => {
  const text = tryGit(dir, ["cat-file", "-p", spec]);
  return text === null ? null : text.split("\n").length - (text.endsWith("\n") ? 1 : 0);
};

function clone(repo) {
  const dir = join(ROOT, repo.replace("/", "__"));
  if (!existsSync(dir)) {
    mkdirSync(ROOT, { recursive: true });
    console.log(`cloning ${repo}`);
    execFileSync("git", ["clone", "--bare", `--shallow-since=${SINCE}`, `https://github.com/${repo}.git`, dir], { stdio: "inherit" });
  }
  return dir;
}

/** Each file's diff in one commit, keyed by path. */
function commitPatches(dir, sha, paths) {
  const text = git(dir, ["show", "--no-renames", "-U0", "--format=", sha, "--", ...paths]);
  const patches = new Map();
  for (const part of text.split(/^diff --git /m).slice(1)) patches.set(part.split("\n")[0].split(" b/").at(-1), part);
  return patches;
}

/** The newest commit at or before time `t` (commits are newest first). */
const commitAt = (commits, t) => commits.find((c) => c.t <= t)?.sha ?? null;

function findSplits(dir, commits) {
  const events = [];
  const seenSources = new Set();
  for (const c of commits.filter((c) => c.t >= FIRST && c.t <= LAST)) {
    for (const f of shrinkCandidates(c)) {
      if (seenSources.has(f.path)) continue;
      const linesBefore = lineCount(dir, `${c.sha}^:${f.path}`);
      if (linesBefore === null || !shrankEnough(f, linesBefore)) continue;
      const added = (tryGit(dir, ["show", "--no-renames", "--name-status", "--format=", c.sha]) ?? "").split("\n").filter((l) => l.startsWith("A\t")).map((l) => l.slice(2));
      if (added.length === 0 || massChange(added)) continue;
      const family = splitFamily(f.path, added, commitPatches(dir, c.sha, [f.path, ...added]), lineCount(dir, `${c.sha}:${f.path}`) !== null);
      if (!family.isSplit) continue;
      seenSources.add(f.path);
      const postLines = family.paths.reduce((n, p) => n + (lineCount(dir, `${c.sha}:${p}`) ?? 0), 0);
      events.push({ sha: c.sha, t: c.t, subject: c.subject, source: f.path, linesBefore, family: family.paths, movedShare: family.movedShare, postLines, testsChanged: c.files.some((x) => isTestPath(x.path)) ? 1 : 0 });
    }
  }
  return events;
}

/** Files of similar size at the split's parent, not split themselves within 210 days, that still
 *  exist when the after window ends; the three nearest on lines and prior activity. */
function controlsFor(dir, commits, index, event, excluded) {
  const tree = tryGit(dir, ["ls-tree", "-r", "-l", `${event.sha}^`]) ?? "";
  const sourceBytes = Number(tree.split("\n").find((l) => l.endsWith(`\t${event.source}`))?.split(/\s+/)[3] ?? 0);
  const end = commitAt(commits, event.t + WINDOWS.post[1] * DAY);
  const random = seededRandom(event.t);
  const pool = tree
    .split("\n")
    .map((l) => ({ bytes: Number(l.split(/\s+/)[3]), path: l.split("\t")[1] }))
    .filter((x) => x.path && isCodePath(x.path) && !isTestPath(x.path) && !excluded(x.path, event.t) && x.bytes >= sourceBytes / 2 && x.bytes <= sourceBytes * 2)
    .map((x) => ({ ...x, r: random() }))
    .sort((a, b) => a.r - b.r)
    .slice(0, CONTROL_SAMPLE);
  const candidates = pool.flatMap((x) => {
    const lines = lineCount(dir, `${event.sha}^:${x.path}`);
    if (lines === null || lines < 400 || !end || lineCount(dir, `${end}:${x.path}`) === null) return [];
    return [{ path: x.path, lines, ...priorActivity(index, x.path, event.t) }];
  });
  return nearestControls({ lines: event.linesBefore, ...priorActivity(index, event.source, event.t) }, candidates);
}

/** What controls are matched on: fixes and commits in the 180 days before, fixes in the 180 before that. */
function priorActivity(index, path, t) {
  const pre = windowCounts(index, [path], t, WINDOWS.pre);
  return { preFixes: pre.fixes, preCommits: pre.commits, pre2Fixes: windowCounts(index, [path], t, WINDOWS.pre2).fixes };
}

const windowsOf = (index, before, after, t) => Object.fromEntries(Object.entries(WINDOWS).map(([name, w]) => [name, windowCounts(index, name.startsWith("pre") ? before : after, t, w)]));

function unitRows(repo, index, event, controls) {
  const id = `${repo}@${event.sha.slice(0, 10)}:${event.source}`;
  const row = (group, before, after, linesPre, linesPost) => {
    const w = windowsOf(index, before, after, event.t);
    return { event: id, repo, group, paths: after.join(" "), linesPre, linesPost, ...Object.fromEntries(Object.entries(w).flatMap(([n, v]) => [[`${n}Fixes`, v.fixes], [`${n}Commits`, v.commits]])) };
  };
  return [row("split", [event.source], event.family, event.linesBefore, event.postLines), ...controls.map((c) => row("control", [c.path], [c.path], c.lines, c.lines))];
}

function studyRepo(repo) {
  const out = join("e7", `${repo.replace("/", "__")}.json`);
  if (existsSync(out)) return JSON.parse(readFileSync(out, "utf8"));
  const dir = clone(repo);
  const commits = parseLog(git(dir, ["log", "--no-merges", "--no-renames", "--format=@%H %ct %s", "--numstat", "HEAD"]));
  const index = pathIndex(commits);
  const events = findSplits(dir, commits);
  const excluded = (path, t) => events.some((e) => (e.source === path || e.family.includes(path)) && Math.abs(e.t - t) <= WINDOWS.post[1] * DAY);
  const units = events.flatMap((e) => unitRows(repo, index, e, controlsFor(dir, commits, index, e, excluded)));
  const result = { repo, commits: commits.length, events: events.map((e) => ({ repo, ...e, family: e.family.join(" ") })), units };
  mkdirSync("e7", { recursive: true });
  writeFileSync(out, JSON.stringify(result));
  console.log(`${repo}: ${commits.length} commits, ${events.length} splits`);
  return result;
}

runIfMain(import.meta.url, async () => {
  const repos = process.argv[2] ? [process.argv[2]] : parseRepoList(readFileSync("../validity-study/repos.txt", "utf8"));
  const results = [];
  for (const repo of repos) {
    try {
      results.push(studyRepo(repo));
    } catch (err) {
      console.error(`${repo}: failed (${err.message.split("\n")[0]}); rerun to retry`);
    }
  }
  const events = results.flatMap((r) => r.events);
  if (events.length) {
    writeCsv("e7-events.csv", events);
    writeCsv("e7-units.csv", results.flatMap((r) => r.units));
  }
  console.log(`e7: ${events.length} splits in ${results.length} repositories`);
});
