# Automated PR & Codebase Review Agent — MNC Research Report

**Project:** Automated PR & Codebase Review Agent (Multi-Agent)
**Total Sections Researched:** 6

## Automated PR & Codebase Review Agent (Multi-Agent) - Architecture Design (end-to-end flow, components, aur tradeoffs)

Chalo is system ko bilkul waisa design karte hain jaise ek MNC mein Senior Architect whiteboard par karta hai—practical, scalable, aur cost-controlled.

---

### 1. Is hisse ka asli goal kya hai (2 lines)
Human engineers ka repetitive review load kam karna aur PR merge hone se pehle bugs, security flaws, aur architectural drift ko pakadna.
Ek single generic LLM prompt ke bajaye ek **context-aware Multi-Agent architecture** banana jo high-accuracy, low-noise, aur cost-effective reviews de sake.

---

### 2. Step-by-step kya samajhna aur build karna zaroori hai

Pehle end-to-end flow visually samajh lo:

```text
GitHub/GitLab Webhook (PR Opened / Sync)
          │
          ▼
[API Gateway] ── HMAC verify + Ignore bot events + Idempotency (PR_ID + SHA)
          │
          ▼
[Async Queue (SQS/Redis)] ── Return 200 OK immediately (<10s rule)
          │
          ▼
[Orchestrator Worker]
   ├─► 1. Static Checks & Filter (skip lockfiles, run Semgrep/ESLint)
   ├─► 2. Context Builder (Git Diff + Tree-sitter AST + Repo Rules / RAG)
   │
   ├─► 3. Parallel Specialist Agents (Fan-Out)
   │       ├── Security Agent (OWASP, auth, secrets)
   │       ├── Performance/DB Agent (N+1 queries, memory leaks)
   │       ├── Logic/Bug Agent (edge cases, race conditions)
   │       └── Architecture Agent (SOLID, team conventions)
   │
   └─► 4. Aggregator & Critique Agent (Fan-In)
           (Deduplicate, score severity, drop nitpicks, verify diff line numbers)
          │
          ▼
[Comment Poster] ── GitHub API inline comments + Summary (Save state in DB)
```

Ab isko step-by-step kaise samjho aur build karo:

*   **Step 1: Async Ingestion & Job Control (Backend Foundation)**
    Webhook handler ke andar kabhi LLM call mat karo—GitHub 10 seconds mein timeout maarke retry kar dega. API Gateway par sirf HMAC signature verify karo, `PR_ID + commit_SHA` se job enqueue karo, aur turant `200 OK` bhejo. Agar developer ne turant naya commit push kar diya, toh purane commit ka running job cancel karne ka logic rakho.
*   **Step 2: Context Engineering (Sirf Git Diff kaafi nahi hai)**
    Sirf `diff` bhejoge toh AI hallucinate karega kyunki usko helper functions ya DB schema nahi dikhega.
    *   *Context Builder* mein 3 cheezein jodo: (1) Changed file ka relevant code (`unified diff` + surrounding lines), (2) `Tree-sitter` (AST parser) se us function ke callers/callees aur types, aur (3) Repo ke custom rules file (jaise `REVIEW_GUIDELINES.md`).
    *   *Tradeoff:* Poora codebase prompt mein daalna = High accuracy, but insane token cost & latency. Sirf diff = Sasta, par incomplete review. **Sweet spot:** Diff + AST Graph + targeted RAG.
*   **Step 3: Multi-Agent Design (Orchestrator-Workers Pattern)**
    Ek hi prompt mein "bug, security, style, performance sab dekho" bolne se LLM confuse ho jaata hai aur middle instructions bhool jaata hai.
    *   *Triage/Router Step:* Chhote/saste model (ya regex rules) se decide karo ki konsi files review karni hain (e.g., `package-lock.json`, generated code skip karo).
    *   *Parallel Specialist Agents:* Har agent ka narrow system prompt aur strict JSON output schema (`file`, `line`, `severity`, `issue`, `suggested_fix`) rakho. Sabko parallel chalao taaki latency kam rahe.
    *   *Tradeoff:* Multi-Agent se recall aur modularity mast milti hai, **lekin** token cost (4x context pass karna padta hai) aur debugging complexity badh jaati hai. *Pro tip:* Chhote PRs (<50 lines) ke liye single agent chalao, bade PRs ke liye Multi-Agent fan-out karo!
*   **Step 4: Synthesis & Critique Layer (Sabse Zaroori Component)**
    Raw agent outputs seedha PR par post mat karo. Ek *Critique/Judge Agent* rakho jo:
    1. Duplicate comments merge kare (e.g., Security aur Logic agent dono same line par SQL injection bol rahe hain).
    2. False positives aur low-confidence "nitpicks" ko drop kare.
    3. Verify kare ki comment jis line number par jaa raha hai wo actually PR diff ke andar exist karta hai.
*   **Step 5: Action Layer, Cost Guards & Feedback Loop**
    *   Per-PR max token budget aur max comment cap (e.g., max 5-8 high-signal comments) set karo.
    *   Comment ke saath thumbs-up / thumbs-down reaction ya DB tracking lagao. Isi data se tum baad mein prompts tune karoge (Evals).

---

### 3. Recommended tools / libraries / APIs

*   **Git Integration:** **GitHub Apps API** (PAT tokens avoid karo—rate limits aur security issue), `Octokit` (Node/TS) ya `PyGithub` (Python).
*   **Queue & Async Workers:** **Redis + BullMQ** (TS), **Celery/ARQ** (Python), ya production scale par **AWS SQS / Temporal** (durable retries aur cancellation ke liye best).
*   **Code Parsing & Search:** **Tree-sitter** (AST parsing), **ripgrep** (fast reference lookup), aur **pgvector / Qdrant** (agar Semantic RAG chahiye).
*   **Hybrid Deterministic Tools (Zero AI Cost):** **Semgrep** (security patterns), **ESLint / Ruff** (formatting & syntax). AI se wo kaam mat karwao jo linter 10ms mein free kar sakta hai.
*   **Agent Orchestration:** **LangGraph** (stateful workflows aur conditional routing ke liye solid), ya simple **asyncio.gather / Promise.all** with **Pydantic / Zod** structured outputs (beginners ko over-engineered frameworks ke bajaye isi se start karna chahiye).
*   **Model Tiering Strategy:**
    *   *Triage / Critique / Dedup:* Fast & cheap models (e.g., GPT-4o-mini / Claude Haiku / Gemini Flash).
    *   *Specialist Deep Reviews:* Strong reasoning models (e.g., Claude Sonnet / GPT-4o / o3-mini).
*   **Observability & Storage:** **PostgreSQL** (PR states, review history, feedback) + **Langfuse** ya **Arize Phoenix** (per-PR token cost aur trace dekhne ke liye).

---

### 4. 2 real production gotchas ya mistakes jo beginners karte hain

1.  **Alert Fatigue & GitHub API `422` Line-Number Crashes:**
    Beginners har chhoti cheez (variable naming, comments missing) PR par post kar dete hain. 1 week ke andar developers bot ko completely ignore karna shuru kar dete hain. Upar se LLMs aksar line numbers galat count karte hain ya aisi line par comment generate karte hain jo diff hunk mein nahi hai—jisse GitHub API `422 Unprocessable Entity` throw karke poora review fail kar deti hai.
    *Fix:* Strict unified diff hunk mapper code se validate karo aur sirf `HIGH/CRITICAL` issues post karo.

2.  **Infinite Webhook Loops & Outdated Race Conditions:**
    Agar tumhara bot comment karta hai ya auto-fix commit push karta hai aur tumne event filter nahi lagaya, toh webhook khud ko dobara trigger karega aur raaton-raat bill explode ho jaayega. Doosra common issue: developer ne 2 minute mein 3 commits push kiye, aur bot ne Commit 1 ka outdated review Commit 3 ke upar chipka diya.
    *Fix:* Bot ke apne actor/author events ignore karo, `PR_ID + head_SHA` idempotency lagao, aur comment post karne se pehle check karo ki current `head_SHA` abhi bhi same hai ya nahi.

---

### 5. 1 crisp interview takeaway

> *"Production-grade AI Code Review ka secret zyada agents lagana nahi, balki **Hybrid Pipeline + High Signal-to-Noise Ratio** hai—deterministic rules (Linters/Semgrep) se sasta noise pehle kaato, focused AST context ke saath parallel specialist agents chalao, aur ek Critique layer se strict filtering karo; kyunki developer trust ek baar gaya toh tumhara architecture kitna bhi fancy ho, koi use nahi karega."*

## Automated PR & Codebase Review Agent (Multi-Agent) - Webhook Server (GitHub webhook, payload verification, idempotency)

Yeh **Automated PR & Codebase Review Agent** ka sabse pehla aur critical entry point hai. MNCs mein is layer ko ek **"thin, bulletproof gatekeeper"** ki tarah design kiya jata hai—iska kaam AI chalana nahi, balki traffic ko safely aur cleanly handle karna hai.

---

### 1. Is hisse ka asli goal kya hai
GitHub se aane wale real-time PR events ko securely verify karke receive karna taaki koi unauthorized request ya duplicate processing na ho.  
Phir relevant events ko turant background queue mein daal kar GitHub ko fast `200 OK` response dena, jisse multi-agent AI pipeline asynchronously code review start kar sake.

---

### 2. Step-by-step kya samajhna aur build karna zaroori hai

1. **GitHub App Setup (PAT use mat karo):**  
   Production mein Personal Access Token (PAT) ki jagah **GitHub App** banao. Isse fine-grained permissions milti hain, per-repo installation aasan hota hai, aur API rate limits kaafi high milti hain. Webhook mein sirf `pull_request` event subscribe karo.

2. **HTTP Endpoint & Raw Body Capture:**  
   Ek `POST /webhooks/github` endpoint banao. Sabse pehla kaam: JSON parse hone se **pehle** request ki **raw body (bytes/buffer)** capture karo. Security verification sirf raw body par hi kaam karta hai.

3. **Payload Verification (Security Layer):**  
   GitHub har request ke saath `X-Hub-Signature-256` header bhejta hai.
   * Apne Webhook Secret aur raw body se **HMAC-SHA256** hash generate karo (`sha256=<hex_digest>`).
   * GitHub ke header aur apne computed hash ko **constant-time comparison** se match karo (e.g., `hmac.compare_digest` in Python ya `crypto.timingSafeEqual` in Node) taaki timing attacks na hon.
   * Match na ho toh seedha `401 Unauthorized` return karo.

4. **Event Filtering & Cost Control:**  
   `X-GitHub-Event` header aur payload ka `action` check karo. Sirf kaam ke actions (`opened`, `synchronize`, `reopened`) allow karo.  
   *Pro Architect Tip:* **Draft PRs** (`pull_request.draft == true`) aur **bot PRs** (e.g., `dependabot[bot]`) ko yahin drop kar do—warna faltu LLM tokens jalenge.

5. **Idempotency Layer (Zero Duplicate Reviews):**  
   GitHub *at-least-once delivery* follow karta hai (network glitch par same event dobara aa sakta hai).
   * **Delivery-level:** `X-GitHub-Delivery` UUID header ko Redis mein atomically store karo (`SET webhook:{delivery_id} 1 NX EX 86400`). Agar key pehle se exist karti hai, ignore karo aur `200 OK` bhej do.
   * **Commit-level (Bonus):** Queue mein bhejne se pehle `(repo_id, pr_number, head_sha)` ka combination track karo taaki same commit par dobara AI review comment spam na ho.

6. **Async Queue Handoff (Decoupling):**  
   Payload se sirf zaroori metadata extract karo (`repo`, `pr_number`, `head_sha`, `installation_id`, `action`) aur ek normalized job object bana kar Message Queue (Redis/Celery/BullMQ/SQS) mein push kar do. Turant GitHub ko `202 Accepted` ya `200 OK` return karo.

---

### 3. Recommended Tools / Libraries / APIs

* **Web Framework:** **FastAPI** (Python—best agar Multi-Agent pipeline LangGraph/CrewAI mein hai) ya **NestJS / Express** (TypeScript).
* **GitHub Integration:** `PyGithub` / `httpx` (Python) ya `@octokit/webhooks` & `Octokit` (Node.js—isme signature verification built-in milta hai).
* **Security / Hashing:** Built-in `hmac` + `hashlib` (Python) ya `crypto` (Node.js). Koi third-party package zaroori nahi.
* **Idempotency Store:** **Redis** (atomic `SET NX` with TTL ke liye gold standard).
* **Message Queue / Worker:** **AWS SQS**, **Celery / ARQ** (Python), ya **BullMQ** (Node.js).
* **Local Development Testing:** **Smee.io** (GitHub ka official webhook proxy) ya **ngrok**—local machine par live GitHub events receive karne ke liye.
* **Secrets Management:** Local mein `.env`, production mein **AWS Secrets Manager / HashiCorp Vault** (webhook secret aur GitHub App `.pem` private key ke liye).

---

### 4. Do (2) Real Production Gotchas jo beginners karte hain

1. **Webhook Handler ke andar hi AI/LLM call chala dena:**  
   GitHub ka strict **10-second webhook timeout** hota hai. Agar tum synchronous way mein code diff fetch karke multi-agent review run kar doge, toh timeout hoga, GitHub request ko failed maan kar retry karega—result: duplicate reviews, stalled server, aur heavy LLM billing spike. Webhook sirf enqueue karega, processing hamesha background worker mein hogi.

2. **Parsed JSON par HMAC signature verify karna:**  
   Beginners middleware se JSON parse kar lete hain aur phir `JSON.stringify(req.body)` par HMAC nikalte hain. Whitespace ya key ordering slightly change hote hi hash fail ho jata hai, aur genuine GitHub webhooks `401` se reject hone lagte hain. Hamesha **unmodified raw bytes** par signature verify karo.

---

### 5. Crisp Interview Takeaway

> *"A production-grade GitHub Webhook server is a thin, stateless gatekeeper—verify HMAC-SHA256 on raw bytes using constant-time comparison, filter noisy events early to save LLM costs, enforce idempotency using `X-GitHub-Delivery` and `head_sha`, push to an async queue, and return `200 OK` within milliseconds."*

Agar chaho, toh next step mein iska production-ready FastAPI + Redis skeleton code ya **Queue & Multi-Agent Orchestrator** wala architecture breakdown dekh sakte hain.

## Automated PR & Codebase Review Agent (Multi-Agent) - Multi-Agent Workflow (Orchestrator, parallel specialist agents, Critic)

### 1. Is Hisse ka Asli Goal (Exact 2 Lines)
Ek single "God Prompt" LLM se poora PR review karwane ke bajay, review ko **Orchestrator, focused Parallel Specialists, aur ek Critic** mein split karna taaki har bug/vulnerability deep analysis ke saath pakdi jaye.  
Iska ultimate aim hai **high precision, low latency (parallel execution), aur zero noisy/hallucinated comments** jo real engineering team ka trust bana sakein.

---

### 2. Step-by-Step Kya Samajhna aur Build Karna Zaroori Hai

Architecture ka mental model pehle clear rakho:
```text
PR Diff + Repo Context
         │
         ▼
   [ Orchestrator ]  ──► (Skip irrelevant agents, chunk big diffs)
    ┌────┼────┐
    ▼    ▼    ▼      ──► (Parallel Fan-Out with Concurrency Cap)
 [Sec] [Perf] [Logic]
    └────┼────┘
         ▼
     [ Critic ]      ──► (Dedup, Verify vs Diff, Drop Noise, Rank)
         │
         ▼
 [ Deterministic Gate ] ──► (Validate line numbers + Post PR Review)
```

#### Step 1: Strict Shared State & JSON Schema Define Karo
Agents free-text mein baat na karein. Ek common **Finding Schema** banao (Pydantic use karke):
`{ file_path, line_number, category, severity, confidence_score, issue_summary, suggested_fix, code_evidence }`.  
Isse Orchestrator, Specialists, aur Critic clean contract ke saath interact karte hain.

#### Step 2: Orchestrator (Smart Triage & Routing Node)
Orchestrator khud code review nahi karta—wo **Dispatcher** hota hai:
- File extensions aur diff content check karke decide karta hai kaunsa specialist run hoga (e.g., sirf `.md` ya CSS change ho toh **Security** aur **DB Performance** agents ko skip karo -> token cost bachao).
- Agar PR bahut bada hai, toh diff ko logical chunks (per-file ya per-module) mein split karke **Map-Reduce** pattern chalao.
- Ek `max_concurrency` limit (semaphore) set karo taaki rate limits hit na hon.

#### Step 3: Parallel Specialist Agents (Fan-Out)
Har specialist ka scope **narrow aur opinionated** rakho, chhote focused system prompt aur relevant tools ke saath:
- **Security Agent:** SQLi, auth bypass, secrets leak, SSRF.
- **Logic/Bug Agent:** Null pointers, race conditions, edge cases, off-by-one errors.
- **Performance/DB Agent:** N+1 queries, missing indexes, blocking calls inside async loops.
- **Architecture/Maintainability Agent:** Project conventions, duplicate helpers, API contract breaks.  
*(Tip: Inhe parallel run karo using `asyncio.gather(return_exceptions=True)` ya LangGraph fan-out, taaki total latency = slowest single agent, sum of all nahi.)*

#### Step 4: Critic / Verifier Agent (Fan-In Quality Gate)
Yahi wo component hai jo ek **toy project** ko **MNC-grade agent** banata hai:
- **Deduplicate:** Agar Security aur Logic dono ne same line flag ki hai, unhe merge karo.
- **Evidence Check:** Kya LLM ka claim actually diff snippet mein exist karta hai? Agar speculative ("maybe this variable is null elsewhere") hai without proof, drop it.
- **Noise Suppression:** Low-confidence nitpicks ("rename variable `x`") ya style issues (jo already ESLint/Ruff pakad lete hain) filter out karo.
- **Ranking:** Top 5–8 highest-impact findings hi final output mein bhejo.

#### Step 5: Deterministic Post-Processor & Publisher
Critic ke baad ek **non-LLM Python guardrail** zaroor lagao:
- Check karo ki `line_number` actually PR diff hunk ke andar exist karta hai ya nahi (warna GitHub API fail ho jayegi).
- Saare comments ko ek single batched **PR Review** request mein post karo, na ki har comment ke liye alag API call/email notification.

---

### 3. Recommended Tools / Libraries / APIs

| Layer | Recommended Tools | Kyun Use Karein? |
| :--- | :--- | :--- |
| **Orchestration** | **LangGraph** (top pick for prod) / OpenAI Agents SDK | Fan-out/fan-in (`Send` API), shared typed state, retries aur conditional routing bahut clean aur deterministic hai. |
| **Structured Output** | **Pydantic v2** + **Instructor** | Guaranteed JSON schema compliance aur automatic validation/retry on malformed LLM output. |
| **Model Routing** | Cheap/Fast (`gpt-4o-mini` / `gemini-flash` / `haiku`) + Strong (`claude-sonnet` / `gpt-4o` / reasoning model) | Orchestrator ko fast/sasta model do; Security, Logic aur Critic ko strong reasoning model do (best cost-to-accuracy ratio). |
| **Diff & Code Context** | **`unidiff`**, **`tree-sitter`**, **GitHub REST/GraphQL API** (`PyGithub` / `Octokit`) | Line numbers/hunks accurately parse karne ke liye aur functions ki surrounding AST context fetch karne ke liye. |
| **Reliability & Async** | Python `asyncio` + `tenacity` (exponential backoff) | Parallel execution, partial failure isolation, aur API retry handling. |
| **Observability & Evals** | **Langfuse** / **LangSmith** + OpenTelemetry | Har PR review ka exact token cost, per-agent latency, aur false-positive rate track karne ke liye. |

---

### 4. 2 Real Production Gotchas (Mistakes jo Beginners Karte Hain)

1. **Comment Fatigue & Hallucinated Line Numbers (Developer Trust Killers):**  
   Beginners Critic layer skip kar dete hain aur saare specialists ke raw output seedha PR par daal dete hain. Result: 25 noisy nitpicks + galat line numbers par comments (`422 Unprocessable Entity` from GitHub API). Real MNC teams 1 hafte mein aise bot ko **mute/uninstall** kar deti hain. **Fix:** Critic confidence threshold (`>= 0.75`) + strict deterministic diff-hunk validation before posting.

2. **Unbounded Fan-Out & All-or-Nothing Failures:**  
   Ek 120-file migration PR aaya -> Orchestrator ne bina cap ya chunking ke 400 parallel LLM calls fire kar diye -> `429 Rate Limit` errors, token bill explode, aur kisi **ek** specialist ke timeout hone par poora review workflow crash ho gaya. **Fix:** File-count/diff-size caps, concurrency semaphores, per-agent timeouts, aur `return_exceptions=True` taaki agar Performance agent fail bhi ho jaye, toh Security aur Logic ka valid review phir bhi smoothly post ho.

---

### 5. 1 Crisp Interview Takeaway
> *"Production multi-agent code review sirf prompts ko parallel chalane ka naam nahi hai—iska asli architecture **specialization (narrow, high-recall agents)** ko **centralized Critic + deterministic diff validation (high-precision filter)** ke saath pair karna hai, taaki latency parallel rahe, cost model-routed ho, aur developer ko sirf actionable, verified bugs dikhein."*

## Automated PR & Codebase Review Agent (Multi-Agent) - PR Comment Integration (GitHub App permissions, inline line mapping, rate limits)

### 1. Is hisse ka asli goal kya hai
Multiple AI agents ke raw JSON findings (bugs, security issues, code smells) ko safely, accurately, aur bina noise create kiye GitHub PR ke **exact diff lines** par native inline comments ki tarah publish karna.  
Production mein iska matlab hai: right GitHub App security, zero broken line mappings, aur rate-limit-proof delivery taaki developers bot ko mute na karein.

---

### 2. Step-by-step kya samajhna aur build karna zaroori hai

#### Step 1: GitHub App Setup & Least-Privilege Permissions
Personal Access Token (PAT) ki jagah hamesha **GitHub App** banao (short-lived Installation Access Tokens milte hain, aur comment `your-agent[bot]` ke naam se jaata hai).
* **Permissions (minimum required):**
  * `Pull requests`: **Read & write** (diff fetch + review comments post karne ke liye)
  * `Contents`: **Read-only** (full file context padhne ke liye, agar needed ho)
  * `Metadata`: **Read-only** (GitHub default/mandatory)
  * `Checks`: **Read & write** *(optional — agar PR status check badge dikhana ho)*
* **Webhook Events:** `pull_request` (`opened`, `synchronize`, `reopened`) aur optional `pull_request_review_comment` (developer reply handle karne ke liye).
* **Security Gate:** Webhook endpoint par sabse pehle `X-Hub-Signature-256` HMAC verify karo, aur event ko turant **Queue** (BullMQ/Celery/SQS) mein push karke `202 Accepted` return karo (webhook timeout avoid karne ke liye).

#### Step 2: Token Lifecycle Management
GitHub App ki Private Key (`.pem`) se ek **JWT** (10 min expiry) sign karo, phir usse specific repo installation ke liye **Installation Access Token** (1 hour expiry) exchange karo. Token ko Redis ya in-memory cache mein `expiry - 5 mins` buffer ke saath cache karo.

#### Step 3: Unified Diff Parsing & Inline Line Mapping (Sabse Critical Step)
LLM ko raw diff mat do — raw diff mein line numbers nahi hote, isliye LLM galti karta hai.
1. PR ka **Unified Diff** fetch karo (`Accept: application/vnd.github.v3.diff`) aur `HEAD` commit SHA (`commit_id`) note karo.
2. Diff ko parse karke har **hunk header** (`@@ -oldStart,oldCount +newStart,newCount @@`) se ek **valid line map** banao:
   * `+` aur unchanged context lines → `side: "RIGHT"` (new file line number)
   * `-` (deleted) lines → `side: "LEFT"` (old file line number)
3. **LLM Prompting Hack:** Diff har line ke aage explicit line number aur side inject karke LLM ko do (e.g., `[RIGHT:42] + const user = await db.find()`).
4. **Deterministic Validator:** LLM se output lo `{ path, line, side, body, severity }`. Post karne se pehle apne valid line map se check karo ki woh `(path, line, side)` actually diff hunk ke andar exist karta hai ya nahi.
   * *Valid hai* → inline comment list mein daalo.
   * *Invalid / outside diff hai* → crash mat hone do; fallback ke taur par PR ke top-level **Summary Review Body** mein bullet point banake daal do.

#### Step 4: Batched Review Posting & Deduplication
* **Single Batched Call:** 15 alag-alag API calls loop mein karne ki jagah GitHub ke **Create a Review API** (`POST /repos/{owner}/{repo}/pulls/{pull_number}/reviews`) se saare inline comments ek hi array (`comments: [...]`) mein bhejo with `event: "COMMENT"` (ya `"REQUEST_CHANGES"` agar policy strict ho).
* **Commit Pinning:** Request mein hamesha latest `commit_id` pass karo.
* **Deduplication (Anti-Spam):** Jab developer naya commit push karta hai (`synchronize`), toh pehle check karo ki same `path` + `line` + issue fingerprint par bot pehle hi comment kar chuka hai kya (fingerprint ko DB mein ya hidden HTML comment `<!-- agent-fp:abc123 -->` mein store karo).

#### Step 5: Rate Limit & Backoff Handling
GitHub par 2 tarah ke limits hote hain:
* **Primary Rate Limit:** GitHub App installation ko default **5,000 req/hr** milte hain (badi orgs/repos par automatically scale hota hai). `x-ratelimit-remaining` aur `x-ratelimit-reset` headers track karo.
* **Secondary Rate Limit (Anti-Abuse):** Rapid bursts ya notifications create karne wale `POST` calls par GitHub `403` / `429` + `Retry-After` header deta hai.
* **Solution:**
  * Per-installation concurrency limit lagao queue worker par (e.g., max 5 concurrent jobs).
  * `429` ya `Retry-After` aane par **Exponential Backoff with Jitter** lagao.
  * Batching (Step 4) already 90% secondary rate limit risk khatam kar deti hai.

---

### 3. Recommended Tools / Libraries / APIs

* **GitHub SDKs:**
  * **Node.js/TS:** `@octokit/app` + `@octokit/rest` + `@octokit/webhooks` + `@octokit/plugin-throttling` (rate-limit retry built-in!)
  * **Python:** `PyGithub` ya `gidgethub` + `httpx` + `PyJWT`
* **Diff Parsing Libraries:**
  * **JS/TS:** `parse-diff` ya `gitdiff-parser`
  * **Python:** `unidiff`
* **Queue & Retry Orchestration:**
  * `BullMQ` (Redis) / `Celery` / `AWS SQS` + `Temporal` (enterprise multi-agent workflows ke liye)
* **Local Testing (Webhooks):**
  * `smee.io` (GitHub ka official webhook proxy) ya `ngrok`
* **Core GitHub REST Endpoints:**
  * `GET /repos/{owner}/{repo}/pulls/{pull_number}` (diff + `head.sha`)
  * `POST /repos/{owner}/{repo}/pulls/{pull_number}/reviews` (batched inline comments)
  * `GET /repos/{owner}/{repo}/pulls/{pull_number}/comments` (existing bot comments for deduplication)

---

### 4. 2 Real Production Gotchas (Beginners ki Common Mistakes)

1. **`422 Unprocessable Entity` — Diff Hunk ke Bahar Comment ya Stale SHA:**
   * **Galti:** Beginners LLM ko bolte hain "bug ka line number batao", aur seedha GitHub API ko hit kar dete hain. Problem yeh hai ki GitHub inline comment **sirf diff hunk ke andar wali lines** par allow karta hai (plus kuch tutorials deprecated `position` field use karte hain modern `line` + `side` ki jagah). Ek bhi invalid line poore batched review call ko fail kar deti hai (`422`). Similarly, agar review running ke beech developer ne force-push kar diya, toh purana `commit_id` stale ho jaata hai.
   * **Fix:** Diff hunk map se har comment pre-validate karo, aur `422` par graceful fallback rakho (invalid comments ko strip karke top-level summary mein daalo aur retry karo).

2. **Webhook Storm + Secondary Rate Limit Ban (Looping Individual Comments):**
   * **Galti:** Ek PR mein 20 comments ke liye `for` loop mein 20 alag `POST` requests maarte hain — ya agar PR mein bot reply feature hai toh bot **apne hi comments** (`sender.type === "Bot"`) par trigger hokar infinite loop bana leta hai. Result: GitHub API block (`403 Secondary Rate Limit`), hazaron email notifications, aur angry dev team.
   * **Fix:** Webhook handler mein sabse pehle `if (payload.sender.type === 'Bot') return;` lagao, aur comments hamesha **1 batched Review API call** se post karo.

---

### 5. Crisp Interview Takeaway
> *"AI PR reviewer mein LLM reasoning se zyada tough engineering **deterministic GitHub integration** hai — short-lived GitHub App auth, unified diff hunk-level line validation (taaki `422` kabhi na aaye), commit-pinned deduplication, aur batched Review API calls with throttling taaki system scale aur rate limits dono survive kare."*

## Automated PR & Codebase Review Agent (Multi-Agent) - Evals & Testing (golden dataset, precision/recall, false-positive control)

Yeh MNC-grade, practical guide hai **Multi-Agent PR & Codebase Review System** ke **Evals & Testing** layer ke liye.

---

### 1. Is hisse ka asli goal kya hai (2 lines)
Multi-agent PR review system ko sirf "demo mein achha chal raha hai" se nikaal kar measurable, trustworthy, aur production-ready banana.  
Real metrics (**Precision**, **Recall**, **FPR**) ke through ensure karna ki agent genuine bugs pakde aur faltu noise (**False Positives**) faila kar developers ka time waste na kare.

---

### 2. Step-by-step kya samajhna aur build karna zaroori hai

#### **Step 1: Golden Dataset Banana (Ground Truth)**
Bina test dataset ke prompt ya model improve karna blind shooting hai.
* **Kya collect karo:** Company ke real historical PR diffs — (a) **Buggy PRs** (jahan baad mein bug ya incident mila), (b) **Security/Performance PRs**, aur (c) **Clean PRs** (jinmein koi bug nahi tha — **False Positives** pakadne ke liye ye sabse zaroori hain).
* **Schema (JSONL format):** Har sample mein ye fields rakho:
  ```json
  {
    "pr_id": "PR-104",
    "diff": "...",
    "expected_issues": [
      {
        "file": "auth/service.py",
        "line_range": [42, 48],
        "category": "security",
        "severity": "high",
        "description": "SQL injection via raw string concatenation"
      }
    ]
  }
  ```
* **Size target:** Day 1 pe 30–50 curated PRs se start karo (manual architect review ke saath), aur dheere-dheere 200+ tak grow karo.

#### **Step 2: Core Metrics Define Karna**
Multi-agent setup mein metrics **end-to-end** aur **per-agent** (e.g., Security Agent vs Logic Agent) dono track karo:
* **Precision (Comment Quality):** `TP / (TP + FP)` — Agent ne 10 comments kiye, unmein se kitne actually valid bugs the? *(PR agents mein High Precision — ideally 80–85%+ — sabse zyada critical hai).*
* **Recall (Bug Catch Rate):** `TP / (TP + FN)` — Ground truth ke 10 real bugs mein se agent ne kitne pakde?
* **False Positive Rate (FPR):** Clean PRs par agent ne kitne useless/wrong comments drop kiye?
* **F1 Score:** Precision aur Recall ka balanced average, jab different models/prompts compare karne hon.

#### **Step 3: Hybrid Evaluation Harness Build Karna**
Exact text match kaam nahi karega kyunki LLM same bug alag wording mein likhega. Isliye **2-stage evaluator** banao:
1. **Deterministic Filter (Code):** Check karo ki agent ka commented `file_path` match karta hai, aur `line_number` expected range ke `±5 lines` ke andar hai.
2. **LLM-as-a-Judge:** Ek alag, pinned model (`temperature=0`, strict JSON output) ko agent ka comment + golden dataset ka expected issue do aur pucho: *"Kya dono semantically same root-cause bug describe kar rahe hain? Return `match: true/false` + short `reason`."*

#### **Step 4: False-Positive Control Layer (Noise Killer)**
Review comment GitHub/GitLab par post hone se pehle ye 4 guardrails lagao:
* **Dedicated Critic / Verifier Agent:** Har specialist agent ke output ko ek separate Judge Agent double-check kare ki issue *actual diff* mein exist karta hai ya hallucinated hai.
* **Confidence & Severity Threshold:** `severity == low` ya `style/nitpick` comments ko silently drop karo (sirf `high/medium` impact bugs dikhao).
* **Deduplication & Hard Cap:** Similar comments merge karo aur per PR max limit rakho (e.g., top 5 most critical issues).
* **Implicit Feedback Loop:** Track karo developers ne kaunse comments ko *thumbs-down / dismissed / won't-fix* mark kiya — un cases ko review karke golden dataset mein add karo.

#### **Step 5: CI/CD Regression Gate**
* Har prompt edit, model upgrade, ya orchestration change par automated eval pipeline chalao.
* **Release Gate:** Example — *"Agar Precision baseline se >5% gire ya Clean PRs par FPR spike kare, toh PR/deployment block kar do."*

---

### 3. Recommended Tools / Libraries / APIs

* **Eval & Experiment Tracking:** **Promptfoo** (CI/CD-friendly, YAML-based regression tests), **Braintrust** / **LangSmith** / **Arize Phoenix** (multi-agent tracing + dataset versioning + eval dashboards), ya **DeepEval** (Python pytest-style evals).
* **Strict Output Validation:** **Pydantic** (Python) ya **Zod** (TypeScript) — structured JSON outputs enforce karne ke liye (agent findings + judge verdicts).
* **LLM Setup:** Worker agents ke liye fast/cost-effective models (e.g., **Gemini Flash / GPT-4o-mini / Claude Haiku**) aur LLM-as-a-Judge ke liye version-pinned strong reasoning model with `temperature=0`.
* **PR Diffs & Feedback APIs:** **GitHub REST/GraphQL API** (`PyGithub` / `Octokit`) ya **GitLab API** — diffs fetch karne, inline review comments read karne, aur thumbs-up/down reactions log karne ke liye.
* **Automation & Versioning:** **GitHub Actions** (automated nightly/on-PR eval runs) + **JSONL files in Git / DVC** (versioned golden datasets).

---

### 4. 2 Real Production Gotchas (Jo Beginners Karte Hain)

1. **Recall chase karna & Alert Fatigue create karna**  
   Beginners ko lagta hai agent jitne zyada bugs report kare utna smart hai. Real MNC team mein agar ek clean PR par 10 comments aaye aur 7 useless nitpicks hue, toh devs **1 hafte mein bot ko mute ya ignore kar denge**. Developer tools mein **Precision always beats Recall**.
2. **Self-Judging Bias & Contaminated Golden Datasets**  
   Public open-source bugs (jo LLM training data mein already memorized hain) ya same LLM model ko generator aur judge dono bana dene se eval score artificially 90%+ dikhta hai. Production ke private PR diffs (especially **clean negative PRs**) aur independent judge model ke bina eval score completely fake hota hai.

---

### 5. Crisp Interview Takeaway
> "Automated PR review agent ka asli benchmark high Recall nahi, balki high **Precision with controlled False Positives** hota hai — agar hum versioned golden dataset (buggy + clean PRs) aur CI regression gates ke saath noisy comments nahi rok paye, toh developer trust 1 week mein khatam ho jata hai."

## Automated PR & Codebase Review Agent (Multi-Agent) - Role Ownership & Delivery (kya tum own karte ho vs DevOps/Security/PM)

MNCs mein ek Multi-Agent PR Review system sirf code likhne ka kaam nahi hota—asli delivery tab fail hoti hai jab **ownership boundaries** unclear hoti hain. Yahan ek Senior Architect ka practical blueprint hai.

---

### 1. Is hisse ka asli goal kya hai
Clear ownership (**RACI Matrix**) aur delivery contracts set karna taaki pata ho ki AI quality, CI/CD pipelines, code security, aur business ROI ka maalik kaun hai.  
Isse zero blame-game ke saath smooth, secure, aur high-adoption production rollout ensure hota hai.

---

### 2. Step-by-step kya samajhna aur build karna zaroori hai

**Step 1: Role Ownership Boundaries lock karo (Who Owns What)**
Code likhne se pehle team ke saath ye responsibility split agree karo:
* **Tum (AI & Backend Architect/Eng):** Webhook backend, multi-agent orchestration (e.g., Bug Agent, Style Agent, Security Pre-check Agent), prompt engineering, context fetching (AST/RAG), strict JSON output schema, aur AI evaluation metrics (precision/recall, false positives, hallucination rate).
* **DevOps / Platform Team:** CI/CD runners (GitHub Actions/GitLab CI), Kubernetes/Cloud infrastructure, auto-scaling, secrets management (Vault/AWS Secrets Manager), network/VPC routing, aur uptime SLAs.
* **InfoSec / Security Team:** Data privacy sign-off (**Zero Data Retention / ZDR**), compliance (SOC2/GDPR), approving which repos can use LLMs, prompt injection threat modeling, aur final security gates (AI sirf *assistant* hai, SAST/DAST ka replacement nahi).
* **Product Manager (PM) / Eng Manager:** Success KPIs (PR cycle time reduction, developer satisfaction), noise budget (kitne comments/PR allowed hain), rollout phases (Pilot team -> Org-wide), aur stakeholder buy-in.

**Step 2: Ek Clean Integration Contract banao**
DevOps ke saath agree karo ki trigger kaise hoga (GitHub Webhook ya CI step). Ek clear payload contract define karo:
* *Input:* PR diff, changed file paths, repo metadata, commit history.
* *Output:* Structured JSON (`file_path`, `line_number`, `severity`, `comment`, `confidence_score`). DevOps ko tumhare internal agent prompts ki tension nahi leni chahiye.

**Step 3: Pre-LLM Security Middleware lagao**
Code diff kisi bhi LLM endpoint par bhejne se pehle ek scrubber layer build karo jo API keys, passwords, aur PII redact kare. Logic tum build karte ho, rules aur sign-off InfoSec deta hai.

**Step 4: "Shadow Mode" aur Non-Blocking Delivery build karo**
Pehle din se PR par direct spam mat karo. Ek feature flag (`DRY_RUN=true`) rakho jisme agent logs ya ek dedicated Slack channel mein review daale. Jab PM aur Pilot team review quality verify kar lein, tab live PR comments on karo—aur **Advisory (non-blocking)** mode mein.

**Step 5: Feedback Loop & Observability handover karo**
Har AI comment par `👍 / 👎` feedback capture karo aur cost/latency dashboards banao. DevOps monitors infra health (CPU, 5xx errors, webhook retries); tum monitor karte ho AI health (cost per PR, false positive rate, acceptance rate).

---

### 3. Recommended Tools / Libraries / APIs

* **Agent & Backend (Your Stack):** `LangGraph` (stateful multi-agent routing), `FastAPI` (webhook receiver), `Pydantic` (strict JSON outputs), `Tree-sitter` (AST parsing taaki sirf relevant code context jaye).
* **VCS & Infra (Joint with DevOps):** `GitHub Apps` (not personal tokens!), GitHub/GitLab REST APIs, `GitHub Actions`, `Terraform`, `Redis / Celery` (async queue taaki webhook timeout na ho).
* **Security & Enterprise LLMs (Joint with InfoSec):** `AWS Bedrock` ya `Azure OpenAI` (enterprise ZDR & private VPC support ke liye), `Gitleaks` / `TruffleHog` / `Microsoft Presidio` (secrets aur PII scrubbing).
* **Observability & Governance (You + DevOps + PM):** `Langfuse` ya `LangSmith` (agent tracing, token cost, dev feedback), `OpenTelemetry` + `Datadog` / `Grafana` (infra alerts), aur Confluence/Notion mein ek 1-page **RACI + Incident Runbook**.

---

### 4. 2 Real Production Gotchas (Jo Beginners Karte Hain)

1. **Personal Access Token (PAT) + Public LLM API Shortcut:**
   Beginners apne personal GitHub token se bot chala dete hain aur private company code seedha public OpenAI API par bhej dete hain. Production mein InfoSec review block kar deta hai, aur jab woh developer team chhodta hai toh token expire hote hi poora system dead. *Fix:* Hamesha short-lived **GitHub App Installation Tokens** aur InfoSec-approved enterprise LLM endpoints (ZDR) use karo.

2. **Day 1 par "Blocking CI Gate" bana dena (No PM/DevOps Alignment):**
   Bina confidence threshold ya timeout fallback ke AI agent ko *required merge check* bana dena. Jab LLM hallucinate karta hai ya API rate-limit hoti hai, poori engineering team ke deployments ruk jaate hain. Developers frustrate hokar bot disable kar dete hain. *Fix:* Hamesha non-blocking (advisory) mode se start karo, dead-letter queue/timeout fallback rakho, aur sirf high-confidence bugs hi PR par post karo.

---

### 5. Crisp Interview Takeaway

> *"Enterprise multi-agent PR review delivery mein AI/Backend engineer agent quality, context engineering, aur evaluation metrics own karta hai—infra aur CI stability DevOps own karta hai, data privacy/ZDR guardrails InfoSec own karta hai, aur adoption/ROI metrics PM own karta hai; jab ye boundaries clean API contracts aur non-blocking phased rollouts ke through enforce hoti hain, tabhi AI bot production mein survive karta hai."*