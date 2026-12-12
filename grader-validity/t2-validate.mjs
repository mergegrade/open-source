// T2: does a cleaned JS/TS file still parse, and does it export exactly what the original exported?
//   node t2-validate.mjs <path> <original-file> <cleaned-file>  → prints JSON
import { readFileSync } from "node:fs";
import { exportedNames, syntaxErrors } from "./e1-transform.mjs";

const [path, orig, clean] = process.argv.slice(2);
const a = readFileSync(orig, "utf8");
const b = readFileSync(clean, "utf8");
const errors = syntaxErrors(path, b);
const ea = exportedNames(path, a);
const eb = errors.length ? [] : exportedNames(path, b);
console.log(JSON.stringify({ syntax_ok: errors.length === 0, exports_same: JSON.stringify(ea) === JSON.stringify(eb), removed: ea.filter((x) => !eb.includes(x)), added: eb.filter((x) => !ea.includes(x)) }));
