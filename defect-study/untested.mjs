// E3, "behaviour change without a test change" (idea D4), pure logic. A pull request is flagged
// when it changes logic in a source file and changes no test file at all. Rule only, no model.
import { isCodePath, isTestPath, patchLines } from "./szz.mjs";

/** A source file whose diff adds or removes at least one significant line, so not only
 *  comments, imports or punctuation. */
const logicChanged = (f) => isCodePath(f.filename) && !isTestPath(f.filename) && (patchLines(f.patch, "+").length + patchLines(f.patch, "-").length) > 0;

/** E3's flag and the counts behind it for one pull request's files. */
export function untestedChange(files) {
  const logic = files.filter(logicChanged).length;
  const tests = files.filter((f) => isTestPath(f.filename)).length;
  return { logicFiles: logic, testFiles: tests, untested: logic > 0 && tests === 0 ? 1 : 0 };
}
