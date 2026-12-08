// The one error type the study scripts throw, so a run stops with a message that names the step
// and what to do, instead of a stack trace from deep inside a fetch or a parse.

export class StudyError extends Error {
  /** @param {string} step which part failed, such as "GitHub" or "scores.csv" @param {string} message */
  constructor(step, message) {
    super(`${step}: ${message}`);
    this.name = "StudyError";
    this.step = step;
  }
}
