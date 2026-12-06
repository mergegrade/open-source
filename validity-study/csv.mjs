// CSV as the study writes it: a header line, then one line per row; fields with a comma, a quote
// or a newline are quoted. Pure formatting and parsing, plus thin file wrappers.
import { readFileSync, writeFileSync } from "node:fs";
import { StudyError } from "./errors.mjs";

const quote = (value) => {
  const text = String(value ?? "");
  return /[",\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
};

/** Rows (objects sharing the first row's keys) as CSV text with a header line. */
export function formatCsv(rows) {
  if (rows.length === 0) throw new StudyError("CSV", "no rows to write");
  const keys = Object.keys(rows[0]);
  return [keys.join(","), ...rows.map((row) => keys.map((key) => quote(row[key])).join(","))].join("\n") + "\n";
}

// A field is either quoted (doubled quotes inside) or runs to the next comma.
const FIELD = /("(?:[^"]|"")*"|[^,]*)(,|$)/g;
const unquote = (field) => (field.startsWith('"') ? field.slice(1, -1).replaceAll('""', '"') : field);
const splitLine = (line) => [...line.matchAll(FIELD)].slice(0, -1).map((m) => unquote(m[1]));

/** CSV text as rows keyed by the header; every value stays a string. */
export function parseCsv(text) {
  const [header, ...lines] = text.trim().split("\n");
  if (!header) throw new StudyError("CSV", "empty file");
  const keys = splitLine(header);
  return lines.map((line) => Object.fromEntries(splitLine(line).map((value, i) => [keys[i], value])));
}

export const readCsv = (path) => {
  try {
    return parseCsv(readFileSync(path, "utf8"));
  } catch (err) {
    if (err instanceof StudyError) throw err;
    throw new StudyError(String(path), "cannot read it; run the step that writes it first");
  }
};

export const writeCsv = (path, rows) => writeFileSync(path, formatCsv(rows));
