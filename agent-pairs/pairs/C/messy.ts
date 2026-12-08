// The weekly metrics as Markdown for the operator (D-87): scripts/weekly-metrics.ts prints it.
// Korean labels, like the dev docs; numbers from metrics/weekly.ts and metrics/installs.ts.
import { INSTALL_SOURCES_FROM } from "../funnel/install-source";
import type { EarlyRate, EarlySignals } from "./early";
import type { FixLift, LiftGroup } from "./fix-lift";
import type { PointRates } from "./point-rates";
import { UNKNOWN_SOURCE, type Activation, type Churn, type Cohort } from "./installs";
import { usd, type Revenue } from "./revenue";
import { startStepLines } from "./start-steps";
import type { Acquisition, Week } from "./weekly";

export interface WeeklyReport {
  week: Week;
  acquisition: Acquisition;
  /** Visitor public grades started this week, by their status now. */
  publicOutcomes: Record<string, number>;
  activation: Activation;
  /** Second PR in 7 days, week-one retention (D-90) and the Aha rate (D-108), counted from each install. */
  early: EarlySignals;
  /** How far re-graded pull requests rose (D-114), customers and our own accounts apart. */
  fixLift: { customers: FixLift; internal: FixLift };
  /** What became of the fix prompt's points, and comment reactions at close (D-116). */
  pointRates: { customers: PointRates; internal: PointRates };
  retention: Cohort[];
  churn: Churn;
  /** MRR at the week's start and end, and what moved it (D-89). */
  revenue: Revenue;
  /** The accounts left out of installation and billing numbers. */
  internal: readonly string[];
}

// A null rate or median means there was nothing to measure (no denominator, no installs); it is
// shown as "–" so it is never read as 0%.
export const pct = (v: number | null) => (v === null ? "–" : `${v}%`);
/** An early rate as "3/10곳 (30%)": installations that reached it out of those eligible. */
export const earlyRate = (r: EarlyRate) => `${r.count}/${r.eligible}곳 (${r.share === null ? "–" : `${r.share}%`})`;
/** "16/33 PR (48.5%), 중앙값 +1.2점": re-graded pull requests that rose 1 point or more. */
export const liftLine = (g: LiftGroup) =>
  `${g.lifted}/${g.regraded} PR (${g.share === null ? "–" : `${g.share}%`}), 중앙값 ${g.medianLift === null ? "–" : `${g.medianLift >= 0 ? "+" : ""}${g.medianLift}점`}`;

/** The MRR line: start → end, what moved it, and gross and net MRR churn. */
export function mrrLine(r: Revenue): string {
  const s = `신규 +${usd(r.newMrr)}, 확장 +${usd(r.expansion)}, 축소 −${usd(r.contraction)}, 이탈 −${usd(r.churned)}`;
  return `MRR: 주초 ${usd(r.startMrr)} → 주말 ${usd(r.endMrr)} (${s}), 총 MRR 이탈 ${r.grossChurn === null ? "–" : `${r.grossChurn}%`}, 순 MRR 이탈 ${r.netChurn === null ? "–" : `${r.netChurn}%`}`;
}

export function weeklyMarkdown(r: WeeklyReport): string {
  /** "key n, key n" with the largest counts first, so the main reason or source leads. */
  const f = (x: Record<string, number>) => {
    if (Object.keys(x).length !== 0) {
      return Object.entries(x)
        .sort((a, b) => b[1] - a[1])
        .map(([k, n]) => `${k} ${n}`)
        .join(", ");
    } else {
      return "없음";
    }
  };
  const out: string[] = [];
  out.push(`# MergeGrade 주간 지표: ${r.week.start} ~ ${r.week.end} (UTC, 끝 날짜 제외)`, "");
  out.push(`설치·결제 숫자에서 뺀 내부 계정: ${r.internal.join(", ")}. 설치 전 집계(funnel_counts)는 봇·미리보기(2026-12-04부터)와 내부 계정이 로그인한 적 있는 브라우저(2026-12-04부터)를 세지 않음. 그 밖의 내부 방문은 섞일 수 있음.`, "");
  const a = r.acquisition;
  out.push("## 1. 유입 퍼널 (설치 전)", "", "| 단계 | 이번 주 | 지난주 | 직전 단계 대비 |", "|---|---:|---:|---:|");
  let tmp = "|";
  let tmp2 = "|---|";
  for (let i = 0; i < a.steps.length; i++) {
    const s = a.steps[i]!;
    let x = "";
    if (s.step === "start_view") {
      x = "/start 방문";
    } else {
      if (s.step === "grade_started") {
        x = "공개 채점 시작";
      } else {
        if (s.step === "result_seen") {
          x = "채점 결과 확인";
        } else {
          if (s.step === "install_click") {
            x = "설치 클릭";
          } else {
            x = "설치 완료";
          }
        }
      }
    }
    out.push(`| ${x} | ${s.thisWeek} | ${s.lastWeek} | ${s.fromPrevious === null ? "–" : `${s.fromPrevious}%`} |`);
    tmp += ` ${x} |`;
    tmp2 += i === 0 ? "---:" : "|---:";
  }
  let n = 0;
  for (const v of Object.values<number>(a.checkouts)) n += v;
  out.push("");
  out.push(`- 채점 거절: ${f(a.refused)}`);
  out.push(`- 결과 확인(처음 본 결과의 상태): ${f(a.seen)}`);
  out.push(`- 로그인: 화면 ${a.logins.views}, 완료 ${a.logins.signedIn}`);
  out.push(`- webhook·결제 집계(출처 없음): ${f(a.lifecycle)}`);
  out.push(`- 결제 페이지(Polar 체크아웃) 진입: ${n} (${f(a.checkouts)}), 구독 시작 ${a.lifecycle.subscription_started ?? 0}`);
  out.push("- 설치 클릭은 사이트·로그인·대시보드에서도 들어와 앞 단계보다 많을 수 있음. 랜딩(mergegrade.dev) 방문은 Cloudflare Web Analytics에서 봄.", "");
  out.push("### 출처별", "");
  if (a.steps.length) {
    out.push(`| 출처 ${tmp}`, `${tmp2}|`);
  } else {
    out.push("| 출처 |  |", "|---||");
  }
  if (a.bySource.length) {
    for (const d of a.bySource) {
      out.push(`| ${d.source} | ${a.steps.map((s) => d.counts[s.step]).join(" | ")} |`);
    }
  } else {
    out.push(`| (없음) | ${a.steps.map(() => 0).join(" | ")} |`);
  }
  out.push("", ...startStepLines(a, f));
  const b = r.activation;
  out.push(`## 2. 활성화 (최근 ${b.weeks}주 설치 ${b.size}곳)`, "", "| 단계 | 설치 수 | 비율 |", "|---|---:|---:|");
  for (const m of b.milestones) {
    const x =
      m.milestone === "installed" ? "설치"
      : m.milestone === "first_grade" ? "첫 등급 받음"
      : m.milestone === "setup_opened" ? "설치 PR 열림"
      : m.milestone === "setup_merged" ? "설치 PR 머지"
      : m.milestone === "first_pr" ? "첫 PR 채점"
      : "유료";
    out.push(`| ${x} | ${m.count} | ${m.share === null ? "–" : `${m.share}%`} |`);
  }
  out.push("", `- 첫 등급까지 중앙값 ${b.medianHoursToFirstGrade === null ? "–" : String(b.medianHoursToFirstGrade)}시간, 첫 PR 채점까지 중앙값 ${b.medianHoursToFirstPr === null ? "–" : String(b.medianHoursToFirstPr)}시간`);
  out.push(`- 이번 주 방문자 공개 채점의 결과: ${f(r.publicOutcomes)}`, "");
  out.push("### 초기 신호 (설치 시각부터 센 창, 창이 끝난 최근 4주 설치)", "");
  // Each early line names the install dates it covers: the rates use different windows (7 or 14
  // days), so their denominators are different installations and must not be compared as one cohort.
  const e1 = r.early.secondPrIn7Days;
  out.push(`- 설치 7일 안에 PR 2건 이상 채점: ${e1.count}/${e1.eligible}곳 (${e1.share === null ? "–" : `${e1.share}%`}), 설치 ${e1.from} ~ ${e1.to}`);
  const e2 = r.early.weekOneRetention;
  out.push(`- 1주차 리텐션 (설치 7~14일에 PR 채점): ${e2.count}/${e2.eligible}곳 (${e2.share === null ? "–" : `${e2.share}%`}), 설치 ${e2.from} ~ ${e2.to}`);
  const e3 = r.early.ahaIn14Days;
  out.push(`- Aha (설치 14일 안에 같은 PR 재채점 점수 1점 이상 상승): ${e3.count}/${e3.eligible}곳 (${e3.share === null ? "–" : `${e3.share}%`}), 설치 ${e3.from} ~ ${e3.to}`);
  out.push("");
  out.push("### 설치 출처별");
  out.push("");
  out.push(`설치 출처는 ${INSTALL_SOURCES_FROM.slice(0, 16)}Z 이후, 로그인과 함께 돌아온 새 설치만 기록됨. 그 밖은 ${UNKNOWN_SOURCE}.`, "");
  out.push("| 출처 | 설치 | 첫 등급 | 첫 PR 채점 | 유료 |", "|---|---:|---:|---:|---:|");
  if (b.bySource.length) {
    for (const d of b.bySource) {
      out.push(`| ${d.source} | ${d.size} | ${d.firstGrade} | ${d.firstPr} | ${d.paid} |`);
    }
  } else {
    out.push("| (없음) | 0 | 0 | 0 | 0 |");
  }
  out.push("", `## 2-1. 개선 폭 (Fix Lift, ${r.fixLift.customers.from} ~ ${r.fixLift.customers.to}에 처음 채점된 PR)`, "");
  out.push("같은 PR의 이후 최고 점수 − 첫 점수. 1점 미만은 채점 흔들림(±0.4)으로 보고 세지 않음.", "");
  const c1 = r.fixLift.customers;
  out.push(`- 고객: 첫 채점 ${c1.graded} PR 중 재채점 ${c1.regraded}, 1점 이상 상승 ${liftLine(c1)}, 등급 상승 ${c1.gradeUps}`);
  out.push(`  - 그중 mergegrade-fix 커밋으로 재채점: ${liftLine(c1.viaFix)}`);
  const c2 = r.fixLift.internal;
  out.push(`- 내부 계정(참고): 첫 채점 ${c2.graded} PR 중 재채점 ${c2.regraded}, 1점 이상 상승 ${liftLine(c2)}, 등급 상승 ${c2.gradeUps}`);
  out.push(`  - 그중 mergegrade-fix 커밋으로 재채점: ${liftLine(c2.viaFix)}`);
  out.push("", `## 2-2. 지적 반영률 (${r.pointRates.customers.from} ~ ${r.pointRates.customers.to}에 보인 지적)`, "");
  out.push("반영 = 다음 푸시에서 그 기준이 3.5 이상(게이트 지적은 한 단계 위). 분모는 파일이 바뀐 지적만. 도움 안 됨이 10%를 넘는 기준은 문구·임계값을 손볼 후보.", "");
  for (let i = 0; i < 2; i++) {
    const d = i === 0 ? r.pointRates.customers : r.pointRates.internal;
    const o = d.outcomes;
    const x = d.reactions;
    out.push(`- ${i === 0 ? "고객" : "내부 계정(참고)"}: 지적 ${d.points}개, 반영률 ${o.addressed}/${o.addressed + o.improved + o.not_addressed} (${d.rate === null ? "–" : `${d.rate}%`}), 개선 ${o.improved}, 손대지 않은 파일 ${o.untouched}, 사라짐 ${o.gone}, 다음 푸시 전 ${d.pending}`);
    if (d.byCriterion.length) {
      out.push(`  - 기준별(바뀐 파일): ${d.byCriterion.slice(0, 5).map((c) => `${c.criterion} ${c.addressed}/${c.changed}`).join(", ")}`);
    }
    out.push(`  - 닫힌 PR 코멘트 반응: ${x.withAny}/${x.prs} PR (${x.share === null ? "–" : `${x.share}%`}), 👍 ${x.plusOne}, 👎 ${x.minusOne}`);
    let t = "";
    if (d.answers.byCriterion.length) {
      /** "; 기준별 testability 1/3, naming 0/2": not-useful answers per criterion, most answered first. */
      t = `; 기준별 ${d.answers.byCriterion.slice(0, 5).map((c) => `${c.criterion} ${c.notUseful}/${c.answers}`).join(", ")}`;
    }
    out.push(`  - 지적별 답: ${d.answers.answers}개 중 도움 안 됨 ${d.answers.notUseful} (${d.answers.share === null ? "–" : `${d.answers.share}%`})${t}`);
  }
  // Younger cohorts have fewer weeks: their missing cells stay blank (not yet measurable), while an
  // empty cohort shows "–" (nothing to divide). active[k] exists whenever k < active.length.
  let w = 0;
  for (const c of r.retention) {
    if (c.active.length > w) w = c.active.length;
  }
  let h = "";
  let h2 = "";
  for (let k = 0; k < w; k++) {
    h += k === 0 ? `W${k}` : ` | W${k}`;
    h2 += k === 0 ? "---:" : "|---:";
  }
  out.push("", "## 3. 리텐션 (설치 주 코호트, 그 주에 PR을 1건 이상 채점한 설치)", "");
  out.push(`| 설치 주 | 설치 | ${h} |`, `|---|---:|${h2}|`);
  for (const c of r.retention) {
    const arr: string[] = [];
    for (let k = 0; k < w; k++) {
      if (k < c.active.length) {
        if (c.size) {
          arr.push(`${Math.round((c.active[k]! / c.size) * 100)}% (${c.active[k]})`);
        } else {
          arr.push("–");
        }
      } else {
        arr.push("");
      }
    }
    out.push(`| ${c.start} | ${c.size} | ${arr.join(" | ")} |`);
  }
  const z = r.churn;
  out.push("");
  out.push("## 4. 이탈");
  out.push("");
  out.push(`- 로고 이탈: 주초 설치 ${z.installedAtStart}곳 중 제거 ${z.uninstalls}곳 (${z.logoChurn === null ? "–" : `${z.logoChurn}%`})`);
  out.push(`- 유료 이탈: 주초 유료 ${z.paidAtStart}곳 중 종료 ${z.paidEnded}곳 (${z.paidChurn === null ? "–" : `${z.paidChurn}%`}), 신규 유료 ${z.paidStarted}곳, 해지 예약 ${z.cancelScheduled}곳`);
  out.push(`- ${mrrLine(r.revenue)}`, "");
  if (z.churned.length) {
    out.push("| 계정 | 설치 후 일수 | 채점 PR(최근 8주) | 플랜 |", "|---|---:|---:|---|");
    for (const q of z.churned) out.push(`| ${q.login} | ${q.days} | ${q.prs} | ${q.plan ?? "free"} |`);
    out.push("");
  }
  return out.join("\n");
}
