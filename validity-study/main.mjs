// Runs a step's `main` when its file is the one node was started with, and turns a StudyError
// into one readable line and exit code 1. Other errors are bugs and keep their stack trace.
import { pathToFileURL } from "node:url";
import { StudyError } from "./errors.mjs";

export function runIfMain(moduleUrl, main) {
  if (!process.argv[1] || moduleUrl !== pathToFileURL(process.argv[1]).href) return;
  main().catch((err) => {
    if (!(err instanceof StudyError)) throw err;
    console.error(err.message);
    process.exitCode = 1;
  });
}
