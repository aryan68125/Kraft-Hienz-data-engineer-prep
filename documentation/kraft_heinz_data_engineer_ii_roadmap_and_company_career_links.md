**KRAFT HEINZ**

# Data Engineer II Preparation Roadmap

*A practical transition plan from AI-agent / Python development to enterprise data engineering*

**TARGET: MARCH 2027 | LOCATION: BENGALURU – BROOKFIELD GCC**

| Your starting point | Target by March 2027 |
|---|---|
| \~2 years professional IT experience; Python development background; recent AI-agent development at Credencys; Databricks/AWS training; limited recent hands-on coding practice. | Demonstrate independent Python and SQL skills, practical ETL ownership, data modelling, testing, dbt/warehouse familiarity, deployment/monitoring basics, and a credible end-to-end portfolio project. |

**Important positioning note:** The role asks for 1+ years delivering software and data engineering capabilities, but also expects end-to-end ownership with limited guidance. Your professional software and AI-agent experience is relevant, but do not present training as production experience or claim code ownership you cannot substantiate. The plan is designed to close that evidence gap.

## How to use this document

- Follow the weekly milestones rather than trying to learn every platform at once.
- Write core Python and SQL yourself before asking Claude or another assistant to review your work.
- Apply when suitable vacancies appear; do not wait until every topic is complete.
- Re-check all job links and role status before applying. Openings can close or change.

## 1. What Kraft Heinz is asking for

The supplied Data Engineer II description is broader than a PySpark-only role. It expects an engineer who can design, build, test, deploy and operate pipelines, contribute reusable frameworks, review code, maintain platform stability and work with product owners.

| JD requirement | What you should be ready to demonstrate |
|---|---|
| Core Python and OOP | Write modular, readable Python; use classes, composition, dependency injection, type hints, exceptions and logging. |
| SQL and analytics | Joins, CTEs, window functions, aggregations, query reasoning and data analysis. |
| Enterprise data engineering | Ingestion, transformation, integration, modelling, incremental loads, idempotency and pipeline recovery. |
| Testing and data quality | pytest/unittest, fixtures, mocking, schema checks, uniqueness, null checks and referential integrity. |
| dbt and warehouse tools | Models, sources, tests, snapshots, incremental models; understand Snowflake or BigQuery fundamentals. |
| Operations and DevOps | Git, pull requests, CI/CD, monitoring, alerting, retries, runbooks and operational SLAs. |
| Governance and collaboration | Metadata, lineage, access controls, stakeholder communication, Agile delivery and constructive code reviews. |

## 2. Current fit and priority gaps

This is a working assessment based on the experience you described, not a formal evaluation by Kraft Heinz.

| Area | Current evidence described | Priority |
|---|---|---|
| Python | Professional background, but about nine months without directly touching code | Critical |
| SQL | Needs a practical skills assessment and structured revision | Critical |
| OOP / software design | Prior Python development; refresh and demonstrate clean design | High |
| ETL / AWS | AWS Glue, S3, Catalog, Lambda and Athena training; some pipeline exposure | High |
| Databricks / PySpark | Databricks training, but no production assignment described | High |
| dbt / Snowflake / BigQuery | Hands-on experience not established | High |
| pytest / data testing | Needs practical implementation | High |
| CI/CD / monitoring / governance | Needs practical implementation and interview preparation | Medium–High |

## 3. Preparation allocation

| Pillar | Suggested share | Focus |
|---|---|---|
| Software engineering | 30% | Python, OOP, SOLID, design patterns, testing |
| SQL and data engineering | 30% | SQL, ETL, modelling, PySpark, data reliability |
| Data platforms | 20% | dbt, Snowflake or BigQuery, AWS and Databricks |
| Production engineering | 10% | CI/CD, monitoring, governance, operational readiness |
| Interview communication | 10% | Project walkthroughs, STAR stories, design explanations |

## 4. Roadmap: 17 November 2026 – March 2027

The sequence below aims to make you interview-ready by late February / March. It is a target schedule, not a guarantee of selection.

### Phase 1 — Recover software engineering fundamentals

Practice questions : [https://github.com/anshlambagit/Python_Roadmap_Data_Engineer/tree/main/Cheatsheets](https://github.com/anshlambagit/Python_Roadmap_Data_Engineer/tree/main/Cheatsheets)

| Dates | Focus | Work to complete / exit criteria |
|---|---|---|
| 17–30 Nov<br>Weeks 1–2 | Python + OOP | Revise data structures, comprehensions, iterators/generators, file handling, JSON/CSV, API pagination, exceptions, logging, type hints, OOP, composition, SOLID, dependency injection, Factory/Strategy patterns. Build a reusable CSV/JSON/API ingestion module. Write pytest tests. Exit: independently implement and explain small Python programs. |
| 1–14 Dec<br>Weeks 3–4 | SQL + relational databases | Use PostgreSQL. Practise joins, GROUP BY/HAVING, CTEs, subqueries, window functions, CASE, NULL handling, date operations, transactions, ACID, indexes and EXPLAIN. Target \~80 exercises: 30 basic, 30 intermediate, 20 advanced. Exit: solve business SQL problems without AI. |

### Phase 2 — Build data engineering capability

| Dates | Focus | Work to complete / exit criteria |
|---|---|---|
| 15–28 Dec<br>Weeks 5–6 | Data engineering + PySpark | Learn ETL/ELT, batch vs streaming, lake vs warehouse, OLTP/OLAP, star/snowflake schemas, facts/dimensions, SCD 1/2, incremental loads, idempotency, late data, schema evolution and lineage. Practise PySpark DataFrames, joins, windows, Parquet, lazy evaluation, shuffles, partitioning, repartition/coalesce and broadcast joins. |
| 29 Dec–11 Jan<br>Weeks 7–8 | dbt + Snowflake or BigQuery | Learn dbt sources, models, staging/intermediate/marts, materializations, incremental models, snapshots, tests, macros/Jinja and documentation. Choose ONE warehouse first: Snowflake or BigQuery. Learn loading, schemas, permissions/RBAC, query execution and performance basics. |
| 12–25 Jan<br>Weeks 9–10 | AWS + Databricks revision | Revisit S3, Glue Jobs/Crawlers, Glue Catalog, Athena, Lambda, IAM, CloudWatch and Redshift basics. Databricks: Spark, Delta Lake, Delta tables, Bronze/Silver/Gold, Unity Catalog and Workflows. Build one small working pipeline rather than collecting certificates. |

### Phase 3 — Production readiness and portfolio

| Dates | Focus | Work to complete / exit criteria |
|---|---|---|
| 26 Jan–1 Feb<br>Week 11 | Automated testing + data quality | Use pytest fixtures, parameterization, mocking, unit/integration tests and coverage. Add data checks for nulls, uniqueness, accepted values, referential integrity, freshness and row counts. Implement dbt tests; understand Great Expectations. |
| 2–8 Feb<br>Week 12 | DevOps + operations | Use Git branches and pull requests. Add GitHub Actions for tests/linting, Docker basics, structured logs, metrics, alerts, retries, checkpoints and a runbook. Practise code reviews for correctness, readability, performance and test coverage. |
| 9–22 Feb<br>Weeks 13–14 | Flagship project | Complete the FMCG supply-chain data platform described below. Include architecture diagram, README, setup instructions, tests, sample data, failure handling and screenshots/results. Explain every module and design choice. |
| 23 Feb–8 Mar<br>Weeks 15–16 | Resume + mock interviews | Tailor resume to the JD. Complete at least 3 mock interviews: Python/OOP, SQL/data engineering, and project/system design. Practise behavioral STAR stories and a 5–10 minute project walkthrough. |
| 9–31 Mar<br>Week 17 onward | Applications + interview execution | Apply to relevant Kraft Heinz openings and comparable roles. Revise weak areas after each interview. Keep practising Python/SQL while applications are active. Do not wait for the end of March to start applying. |

## 5. Daily study schedule

A sustainable target is about 2.5 hours on weekdays and 4 hours across each weekend day only if your work and personal commitments allow. If you have less time, protect the Python and SQL practice blocks.

| Time | Weekday activity | Method |
|---|---|---|
| 45 min | Python coding | Solve without Claude; explain data structures and complexity. |
| 45 min | SQL | Write queries in PostgreSQL; compare alternative solutions. |
| 45 min | Weekly technical topic | Study and implement PySpark, dbt, AWS, testing or DevOps. |
| 15 min | Recall and notes | Explain concepts from memory; write down gaps. |

- Weekend: reserve a longer block for the portfolio project, plus one mock coding session and weekly review.
- AI rule: attempt first, then use Claude as a reviewer, close it, and rewrite the corrected solution yourself.

## 6. Flagship project: FMCG Supply Chain and Product Analytics Data Platform

Build a portfolio project inspired by a food and beverage manufacturer. Use synthetic or public data only; never use confidential Credencys or client data. This project should demonstrate pipeline ownership rather than just a notebook.

### Business scenario and source data

| Dataset | Example fields |
|---|---|
| Products | product_id, SKU, brand, category, pack_size |
| Sales | transaction_id, product_id, quantity, revenue, transaction_date |
| Inventory | product_id, plant_id, available_stock, snapshot_date |
| Suppliers | supplier_id, supplier_name, region |
| Shipments | shipment_id, supplier_id, delivery_date, status |
| Manufacturing | plant_id, product_id, production_quantity, production_date |

### Reference architecture

1. Sources: CSV sales, JSON supplier/product records, inventory API and manufacturing extracts.
2. Python ingestion framework: reusable connectors, pagination, schema validation, retries and source metadata.
3. Raw/Bronze storage: preserve source records with ingestion timestamp and source identifier.
4. Transformation/Silver: PySpark or SQL cleaning, deduplication, standardization, validation and quarantine of bad records.
5. Warehouse: Snowflake or BigQuery; design fact and dimension tables.
6. dbt: staging, intermediate and mart models; incremental materialization, snapshots, tests and documentation.
7. Business outputs: sales trends, product performance, inventory risk, supplier delays and manufacturing output.
8. Operations: pytest, dbt tests, GitHub Actions, structured logging, metrics, alerts and a runbook.

### Required engineering features

- Incremental loading using a timestamp or watermark; explain how the watermark advances safely.
- Idempotency: rerunning a batch must not create duplicate business records.
- SCD Type 2 for product or supplier attributes; preserve history with effective dates/current flag.
- Schema evolution handling and a quarantine path for invalid records.
- Data quality checks: null, unique, accepted values, referential integrity, freshness and row counts.
- Failure recovery: retries, checkpoints, error logging, alerting and safe reruns.
- Document the design trade-offs, assumptions, expected scale and limitations.

### Suggested star schema

| Table | Example columns |
|---|---|
| Fact_Sales | transaction_id, product_key, date_key, plant_key, quantity, revenue |
| Dim_Product | product_key, SKU, brand, category, pack_size, effective_from, effective_to, current_flag |
| Dim_Date | date_key, day, month, quarter, year |
| Dim_Plant | plant_key, plant_name, region |
| Dim_Supplier | supplier_key, supplier_name, region |

### Project questions to rehearse

- How do you prevent duplicates if the same source file arrives twice?
- How do you recover if the transformation fails after some data has been written?
- How do you handle a new column or changed data type in a source file?
- Why did you choose Parquet and how would you partition the data?
- How do you implement SCD Type 2 and incremental loading?
- What would you monitor and how would you alert on a missed SLA?
- How would you test a transformation and validate data quality?
- How would you support 100 suppliers with different file formats?

## 7. Interview preparation checklist

| Area | Questions / exercises to prepare |
|---|---|
| Python | OOP pillars; composition vs inheritance; dependency injection; generators; memory-efficient large-file processing; API pagination/retries; exceptions; pytest; mocking. |
| SQL | Second-highest value; latest row per key; deduplication; top N per group; running totals; month-over-month change; consecutive activity; join duplication. |
| Data engineering | ETL vs ELT; full vs incremental load; idempotency; SCD 1/2; late-arriving data; schema evolution; partitioning; data lake vs warehouse. |
| PySpark | Driver/executors; lazy evaluation; transformations/actions; joins; shuffle; broadcast joins; repartition vs coalesce; skew; Parquet. |
| dbt / warehouse | Models, sources, tests, snapshots, incremental models, materializations, lineage, Snowflake compute/storage separation or BigQuery query/storage basics. |
| Production | Pipeline failure mid-run; retries; monitoring; CI/CD; access controls; data lineage; code review; stakeholder communication. |

### Behavioral stories to prepare

- A time you solved an ambiguous technical problem.
- A time you handled a failure or unexpected data/source issue.
- A time you worked with a cross-functional stakeholder.
- A time you received code review feedback or changed your design.
- A time you took ownership and communicated a delay or risk.

Use STAR (Situation, Task, Action, Result). Be precise about what you personally did, what Claude generated, what you reviewed or modified, and what outcome you can substantiate.

## 8. How to present Credencys experience honestly

Position your experience as Python/software development and AI-agent workflow development with transferable data skills. Do not describe agent work as a production ETL platform unless it actually was one.

| Work you described | Relevant transferable framing |
|---|---|
| Product data enrichment agent | Product information integration, attribute enrichment and data standardization workflows |
| Price comparison tool | Data extraction, normalization and comparison across sources |
| OpenSERP web search and crawling/scraping | External-source extraction and ingestion |
| Auto-tagging and category classification | Data classification, standardization and metadata enrichment |
| Product description generator | Derived data generation and downstream content workflows |
| Image enhancement, background removal, upscaling, watermark removal and sequencing | Unstructured data processing and media metadata workflows |

Resume wording should reflect your actual contribution. For example: “Contributed to Python-based AI-agent workflows for product information enrichment, external data extraction, price comparison, classification and image-processing automation.” Add implementation details only where you can explain the code and decisions.

For Databricks, state: “Completed Databricks training; seeking to build further hands-on project experience.” Do not claim production Databricks experience if you did not have it.

## 9. Company career pages and Data Engineering role leads

Research checked on 17 November 2026. The status labels distinguish a role found in a current listing from a general careers portal to monitor. A live search page can change; always confirm the job is still open, its experience requirement and location on the employer’s own portal.

### A. Specific Data Engineering roles found in current listings

**Kraft Heinz:** Data Engineer II — Bengaluru, Brookfield GCC; job description supplied by you and a recent listing was found. This is the primary target; verify current status on the official Workday portal.

[Official careers / job search](https://heinz.wd1.myworkdayjobs.com/kraftheinz_careers)

**Amazon India:** Data Engineer I listings in Bengaluru and Hyderabad; examples in current search results specify 1+ years or 2+ years and require SQL, Python, modelling, warehousing and ETL.

[Official careers / job search](https://www.amazon.jobs/en/search?base_query=Data%20Engineer%20I&country=IND)

**Mondelēz International:** Associate Data Engineer roles in Mumbai (job IDs R-178819 and R-178806) were listed in the India careers portal on 11 November 2026. Check the detailed job page for exact requirements.

[Official careers / job search](https://www.mondelezinternational.com/careers/jobs/?countrycode=IN)

**IBM India:** Current India career search surfaced Data Engineer–Data Modeling (Hyderabad) and Data Engineer–Data Integration roles (including Bengaluru). Exact experience requirements vary by requisition.

[Official careers / job search](https://www.ibm.com/in-en/careers/search?q=data)

**Citi India:** Current India job search surfaced Data Engineer – Bigdata Technologies in Chennai. Check experience requirements before applying.

[Official careers / job search](https://jobs.citi.com/search-jobs?keywords=Data%20Engineer&location=India)

**EXL:** Official India job portal has Data Engineering and Cloud Data Engineering job families; an AWS Data Engineer listing appeared in Pune on 16 November. Filter by 0–3 years and check the exact requisition.

[Official careers / job search](https://fa-ewjt-saasfaprod1.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_2/jobs)

**Genpact:** A Data Engineer – Data Engineering 4A role in Bengaluru (requisition JR10012111) appeared in a recent listing. Confirm current status and experience criteria on the employer portal.

[Official careers / job search](https://genpact.wd108.myworkdayjobs.com/en-US/External_Careers/job/Data-Engineer---Data-Engineering-4A_JR10012111-1)

**Tiger Analytics:** Current openings include Databricks Azure Data Engineer / Senior Data Engineer, but the listed experience band is 3–12 years, so this is a stretch target rather than a clear 1–2 year match.

[Official careers / job search](https://www.tigeranalytics.com/about-us/current-openings/)

**Sigmoid:** Official Greenhouse page currently shows Data Engineering roles, including Technical Lead positions; these are not junior matches in the surfaced listing. Monitor for associate roles.

[Official careers / job search](https://job-boards.greenhouse.io/sigmoid)

**LatentView Analytics:** Official careers page has an open-positions portal and data/analytics focus. A specific 1–2 year Data Engineer requisition was not confirmed in this check; monitor and search by title.

[Official careers / job search](https://www.latentview.com/career/)

### B. Additional employers to monitor

These are relevant enterprise data, analytics or technology employers from the earlier target list. This research pass did not verify a specific currently open 1–2 year Data Engineer vacancy for each one; use the official portals to search for Data Engineer, ETL Developer, PySpark, Cloud Data Engineer and Data Platform Engineer.

- Capgemini India — [Careers page](https://www.capgemini.com/in-en/careers/)
- Fractal Analytics — [Careers page](https://fractal-analytics.hirehive.com/)
- Tredence — [Careers page](https://www.tredence.com/careers)
- Accenture India — [Careers page](https://www.accenture.com/in-en/careers)
- Deloitte India — [Careers page](https://www.deloitte.com/in/en/careers.html)
- Genpact — [Careers page](https://www.genpact.com/careers)
- Informatica — [Careers page](https://www.informatica.com/about-us/careers.html)
- Persistent Systems — [Careers page](https://www.persistent.com/careers/)
- LTIMindtree — [Careers page](https://www.ltimindtree.com/careers/)
- Wipro — [Careers page](https://careers.wipro.com/)
- Infosys — [Careers page](https://career.infosys.com/)
- YASH Technologies — [Careers page](https://www.yash.com/careers/)
- Ecolab — [Careers page](https://jobs.ecolab.com/)

## 10. How to search these portals efficiently

- Use job titles: Data Engineer I, Associate Data Engineer, Junior Data Engineer, Data Platform Engineer, ETL Developer, Python Data Engineer, AWS Data Engineer, PySpark Developer and Analytics Engineer.
- Filter for India, Bengaluru, Hyderabad, Pune, Chennai, Mumbai, Noida and remote/hybrid options.
- Prioritize roles requiring 1–3 years, but also assess 2–4 year roles if the core requirements match.
- Read the minimum qualifications carefully. A job title alone does not establish that the role is suitable.
- Track company, requisition ID, date checked, location, experience, core skills, application date and status in a spreadsheet.

## 11. Weekly progress tracker

| Milestone | Evidence you should have |
|---|---|
| Python recovery | 10–15 independent solutions; API/CSV/JSON mini-project; tested modules |
| SQL readiness | \~80 exercises; explain joins, CTEs and window functions |
| Data engineering fundamentals | Explain data modelling, incremental loads, idempotency and SCD |
| PySpark | Working DataFrame transformations, joins, windows and Parquet output |
| dbt + warehouse | Staging and mart models, tests, incremental model and documentation |
| Production project | End-to-end pipeline with tests, CI, logs, error handling and runbook |
| Interview readiness | 3 mock interviews; project walkthrough; STAR stories; targeted resume |

## 12. Recommended learning resources

- Python documentation — [https://docs.python.org/3/](https://docs.python.org/3/)
- pytest documentation — [https://docs.pytest.org/](https://docs.pytest.org/)
- PostgreSQL documentation — [https://www.postgresql.org/docs/](https://www.postgresql.org/docs/)
- LeetCode SQL 50 — [https://leetcode.com/studyplan/top-sql-50/](https://leetcode.com/studyplan/top-sql-50/)
- SQLBolt — [https://sqlbolt.com/](https://sqlbolt.com/)
- PySpark documentation — [https://spark.apache.org/docs/latest/api/python/](https://spark.apache.org/docs/latest/api/python/)
- dbt documentation — [https://docs.getdbt.com/](https://docs.getdbt.com/)
- Snowflake documentation — [https://docs.snowflake.com/](https://docs.snowflake.com/)
- BigQuery documentation — [https://cloud.google.com/bigquery/docs](https://cloud.google.com/bigquery/docs)
- Great Expectations documentation — [https://docs.greatexpectations.io/](https://docs.greatexpectations.io/)
- GitHub Actions documentation — [https://docs.github.com/en/actions](https://docs.github.com/en/actions)
- Docker documentation — [https://docs.docker.com/](https://docs.docker.com/)
- AWS Glue documentation — [https://docs.aws.amazon.com/glue/](https://docs.aws.amazon.com/glue/)
- Amazon Athena documentation — [https://docs.aws.amazon.com/athena/](https://docs.aws.amazon.com/athena/)
- Databricks documentation — [https://docs.databricks.com/](https://docs.databricks.com/)

## Final recommendation

**Your three non-negotiables:** write Python and SQL independently; build one production-minded FMCG data pipeline project; and be able to explain testing, data quality, failure recovery, monitoring and architecture. Apply as soon as a suitable opening appears—do not wait until the roadmap is completely finished.

**A realistic goal is to become interview-ready by late February or March 2027.** Selection depends on vacancy timing, the interview bar and how convincingly you can demonstrate the skills.

## Research notes

The job-market and career-portal checks above were performed on 17 November 2026. Primary links point to employer-owned career pages where available. Where a role was surfaced by a job aggregator, the document labels it as a lead and directs you to verify/apply through the employer’s own portal. Job availability and requisition details can change at any time.

## 13. Time management: balancing a full-time job with preparation

The goal is to prepare consistently for the Kraft Heinz Data Engineer II opportunity without treating interview preparation as a second full-time job. Use a sustainable routine, protect sleep and allow recovery after demanding workdays. Adjust clock times to your actual office hours and commute.

### 13.1 Weekly study timetable

| Day | Main subject | Time |
|---|---|---|
| Monday | Python + Data Structures | 2 hours |
| Tuesday | SQL | 2 hours |
| Wednesday | Python + OOP | 2 hours |
| Thursday | SQL + Data Engineering concepts | 2 hours |
| Friday | Weekly revision + coding test | 1–1.5 hours |
| Saturday | Main portfolio project | 3–4 hours |
| Sunday | PySpark / AWS / dbt + mock interview | 3–4 hours |

This timetable balances coding, SQL, technical concepts and practical implementation. Do not try to study every subject every day; focus on the scheduled subject to reduce context switching.

### 13.2 Structure of a two-hour study session

**Total: 120 minutes**

| Time block | Activity | What to do |
|---|---|---|
| First 45 minutes | Independent coding | Solve Python problems, SQL queries or PySpark exercises. Attempt the work without AI assistance initially. |
| Next 45 minutes | Learn a new concept | Read documentation, understand the theory and implement a small example. |
| Last 30 minutes | Revision and explanation | Review mistakes, explain your solution aloud and write down interview notes. |

### 13.3 Practical time-management rules

- **Keep a minimum-study option for difficult workdays:** if you are exhausted, do 15 minutes of revision or one small coding problem rather than forcing a full session.
- **Protect recovery time:** keep one evening free each week and avoid sacrificing sleep to catch up.
- **Use weekends for deeper work:** reserve the longer Saturday block for the portfolio project and Sunday for platform practice, a mock interview and weekly review.
- **Use AI deliberately:** attempt the problem first, use Claude as a reviewer, then close the assistant and rewrite the corrected solution yourself.
- **Measure outputs, not just hours:** track problems solved, concepts explained, project features completed and mistakes corrected.

**Suggested weekday rhythm (example only)**

| When | Suggested time | Purpose |
|---|---|---|
| Before work (optional) | 20–30 minutes | Light revision of the previous day's notes; skip if it reduces sleep. |
| After work | 30–45 minutes | Commute, dinner and rest before focused study. |
| Evening study block | 2 hours | Use the weekly subject timetable and the 45/45/30 session structure. |
| After study | Wind down | Stop studying and prepare for sleep. |

**Weekly review:** At the end of each week, check whether you wrote Python without Claude, solved SQL problems, understood a new Data Engineering concept, progressed on the project and can explain what you learned. Aim for consistent progress rather than perfect attendance.

---

*Converted verbatim from the Word document `Kraft_Heinz_Data_Engineer_II_Roadmap_and_Company_Career_Links_Updated.docx`. Page header: "KRAFT HEINZ | DATA ENGINEER II PREPARATION PLAN". Page footer: "Prepared 17 November 2026  •  Career preparation document".*
