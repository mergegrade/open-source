-- Run against mergegrade-prod. Fork repo ids are the ten Ustay-coder forks.
WITH r AS (
  SELECT repo_id, pr_number, status, score, json_extract(summary_json, '$.delta') AS delta, grade,
         ROW_NUMBER() OVER (PARTITION BY repo_id, pr_number ORDER BY id DESC) AS rn
  FROM runs
  WHERE kind = 'pr' AND status IN ('done', 'skipped')
    AND repo_id IN (1485714591, 1485715235, 1485715287, 1485715333, 1485715391,
                    1485715442, 1485715509, 1485715563, 1485715604, 1485715749)
)
SELECT repos.full_name AS fork, r.pr_number AS fork_pr, r.status, r.score, r.delta, r.grade
FROM r JOIN repos ON repos.id = r.repo_id
WHERE r.rn = 1;
