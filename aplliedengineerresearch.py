import os
from operator import add
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send
from pydantic import BaseModel, Field

load_dotenv()


# ---------------------------------------------------------------------------
# LLM Chain with Fallback Order: Gemini Helium -> OpenAI -> Sarvam (Last)
# ---------------------------------------------------------------------------
def build_llm_chain():
    """Creates ordered provider fallback list: Gemini Helium -> OpenAI -> Sarvam."""
    providers = []

    if os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"):
        providers.append(
            (
                "gemini-helium",
                ChatGoogleGenerativeAI(
                    model="gemini-helium",
                    temperature=0.2,
                ),
            )
        )

    if os.getenv("OPENAI_API_KEY"):
        providers.append(
            (
                "openai",
                ChatOpenAI(
                    model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                    api_key=os.environ["OPENAI_API_KEY"],
                    temperature=0.2,
                ),
            )
        )

    if os.getenv("SARVAM_API_KEY"):
        providers.append(
            (
                "sarvam-105b",
                ChatOpenAI(
                    model=os.getenv("SARVAM_MODEL", "sarvam-105b"),
                    api_key=os.environ["SARVAM_API_KEY"],
                    base_url="https://api.sarvam.ai/v2",
                    temperature=0.3,
                    max_tokens=4096,
                ),
            )
        )

    if not providers:
        raise ValueError(
            "Koi API key nahi mili! .env mein GOOGLE_API_KEY/GEMINI_API_KEY, OPENAI_API_KEY, ya SARVAM_API_KEY set karo."
        )

    print(f"[LLM CHAIN] Active order: {' -> '.join(name for name, _ in providers)}")
    return providers


LLM_PROVIDERS = build_llm_chain()

base_llm = LLM_PROVIDERS[0][1]
fallback_llms = [model for _, model in LLM_PROVIDERS[1:]]
llm = base_llm.with_fallbacks(fallback_llms) if fallback_llms else base_llm


def extract_text(content) -> str:
    """Safely extract plain text from Gemini Helium content (handles list/thinking blocks)."""
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(block.get("text", ""))
        return "\n".join(parts).strip()
    return str(content).strip()


def invoke_text(prompt: str) -> str:
    """Calls Gemini Helium -> OpenAI -> Sarvam with automatic fallback."""
    response = llm.invoke(prompt)
    return extract_text(response.content)


def invoke_structured(schema, prompt: str):
    """Structured output (Pydantic) with provider-by-provider fallback."""
    last_error = None
    for name, model in LLM_PROVIDERS:
        try:
            structured = model.with_structured_output(schema)
            result = structured.invoke(prompt)
            print(f"[LLM OK] Structured ({schema.__name__}) via {name}")
            return result
        except Exception as exc:
            print(f"[LLM FALLBACK] {name} failed for {schema.__name__}: {exc}")
            last_error = exc
    raise last_error


# ---------------------------------------------------------------------------
# Verified Official Documentation URLs
# ---------------------------------------------------------------------------
VERIFIED_DOCS = [
    "https://aistudio.google.com/docs/whats-new-gemini-helium",
    "https://tree-sitter.github.io/py-tree-sitter/",
    "https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries",
    "https://docs.github.com/rest/overview/rate-limits-for-the-rest-api",
    "https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/choosing-permissions-for-a-github-app",
    "https://docs.github.com/en/rest/authentication/permissions-required-for-github-apps",
    "https://docs.github.com/en/rest/pulls/comments",
    "https://docs.github.com/rest/pulls/reviews",
    "https://docs.langchain.com/oss/javascript/langgraph/graph-api-send-command",
    "https://docs.langchain.com/langsmith/evaluation",
    "https://docs.langchain.com/langsmith/evaluation-quickstart",
    "https://docs.sarvam.ai/api/token-factory/chat-completions",
]


# ---------------------------------------------------------------------------
# Structured Output Schemas (Applied AI + Backend Integration)
# ---------------------------------------------------------------------------
class EngTask(BaseModel):
    owner_role: Literal["Applied AI Engineer", "Backend Integration Engineer"] = Field(
        description="Must be either 'Applied AI Engineer' or 'Backend Integration Engineer'"
    )
    section_title: str = Field(description="Clear technical section title")
    build_objective: str = Field(description="Exact module/service/pipeline this engineer builds today")
    metric_owned: str = Field(description="Technical metric this task is accountable for")


class EngExecutionPlan(BaseModel):
    engineering_metrics: list[str] = Field(description="5-6 measurable AI quality, latency, reliability, and cost metrics")
    tasks: list[EngTask] = Field(description="Exactly 6 tasks: 3 for Applied AI Engineer, 3 for Backend Integration Engineer")


class TechLeadReview(BaseModel):
    score: int = Field(ge=0, le=100, description="Engineering execution readiness score (0-100)")
    approved: bool = Field(description="True only if score >= 85 and ready to code today")
    gaps: list[str] = Field(description="Missing contracts, edge cases, failure handling, or weak specs")
    feedback: str = Field(description="Direct Staff/Tech Lead review feedback")


# ---------------------------------------------------------------------------
# Graph State Definitions
# ---------------------------------------------------------------------------
class EngState(TypedDict):
    topic: str
    engineering_metrics: list[str]
    eng_tasks: list[dict]
    build_sections: Annotated[list[str], add]
    draft_spec: str
    critic_score: int
    critic_approved: bool
    critic_gaps: list[str]
    critic_feedback: str
    reflection_notes: str
    retry_count: int
    max_retries: int
    final_result: str


class WorkerState(TypedDict):
    topic: str
    owner_role: str
    section_title: str
    build_objective: str
    metric_owned: str
    all_metrics: list[str]


# ---------------------------------------------------------------------------
# Default Execution Plan (3 Applied AI + 3 Backend Integration)
# ---------------------------------------------------------------------------
def default_eng_plan() -> tuple[list[str], list[dict]]:
    metrics = [
        "End-to-end review latency P95 <= 90s for diffs up to 1,000 LOC",
        "Review precision >= 85% and false-positive rate <= 12%",
        "Critical bug & security recall >= 90% on golden evaluation dataset",
        "Webhook-to-review reliability >= 99.9% with zero duplicate inline comments",
        "Average LLM cost <= $0.18/PR via diff chunking, caching, and tiered routing",
        "Zero secret leakage in LLM prompts or backend logs (pre-LLM redaction)",
    ]
    tasks = [
        # --- Applied AI Engineer (3 Workstreams) ---
        {
            "owner_role": "Applied AI Engineer",
            "section_title": "1. Multi-Agent LangGraph Review Pipeline (Orchestrator + Send)",
            "build_objective": "Build StateGraph with Orchestrator, parallel specialist nodes (Security, Logic, Perf, Architecture) via Send(), synthesizer dedupe, and false-positive Critic loop with max_retries.",
            "metric_owned": "Precision >= 85% & false-positive rate <= 12%",
        },
        {
            "owner_role": "Applied AI Engineer",
            "section_title": "2. Context Builder (AST/Diff Chunking), Prompts & Secret Redaction",
            "build_objective": "Implement smart diff-plus-context chunking with Tree-sitter, strict Pydantic output schemas (file, line, severity, issue, fix), pre-LLM regex secret redaction, and tiered LLM routing + fallback.",
            "metric_owned": "Cost <= $0.18/PR & zero secret leakage in prompts",
        },
        {
            "owner_role": "Applied AI Engineer",
            "section_title": "3. Golden Eval Dataset, LangSmith Tracing & Regression Checks",
            "build_objective": "Create golden PR eval dataset with known bugs, LLM-as-a-Judge grading rubric, precision/recall scripts, token-cost tracking per run, and CI regression gate.",
            "metric_owned": "Critical bug recall >= 90% verified before release",
        },
        # --- Backend Integration Engineer (3 Workstreams) ---
        {
            "owner_role": "Backend Integration Engineer",
            "section_title": "4. GitHub App Webhook Server, HMAC Security & Idempotency",
            "build_objective": "Build FastAPI/Express webhook endpoint with X-Hub-Signature-256 verification, least-privilege GitHub App manifest, and commit-SHA/event-ID idempotency keys in Postgres/Mongo/Redis.",
            "metric_owned": "Reliability >= 99.9% & zero duplicate PR comments",
        },
        {
            "owner_role": "Backend Integration Engineer",
            "section_title": "5. Async Job Queue, Worker Pool, State Persistence & Retries",
            "build_objective": "Enqueue PR review jobs (SQS/Redis/Celery/BullMQ), run LangGraph workers with max_concurrency cap, persist job state & token metrics in Postgres, and handle retries with exponential backoff.",
            "metric_owned": "P95 latency <= 90s & zero dropped webhook jobs",
        },
        {
            "owner_role": "Backend Integration Engineer",
            "section_title": "6. Unified Diff-Hunk Line Mapping, Inline Comments & Checks API",
            "build_objective": "Consume Applied AI JSON findings, map exact diff hunk line positions, post inline comments/reviews via GitHub REST API, update Checks API status, and handle primary/secondary rate limits.",
            "metric_owned": "Accurate inline comment placement & safe API rate-limit handling",
        },
    ]
    return metrics, tasks


# ---------------------------------------------------------------------------
# Node 1: Staff Engineer Planner
# ---------------------------------------------------------------------------
def planner(state: EngState):
    topic = state["topic"]
    prompt = f"""
Tum ek Staff Engineer ho jo is project ko 2 core roles mein tod raha hai:
1. Applied AI Engineer (3 workstreams: LangGraph orchestration, context/prompts/redaction/routing, evals/tracing)
2. Backend Integration Engineer (3 workstreams: GitHub webhooks/HMAC/idempotency, async queue/workers/DB/retries, diff-hunk mapping/REST comments/rate-limits)

Project: "{topic}"
Focus SIRF hands-on engineering tasks aur exact AI <-> Backend API contracts par rakho (no PM/HR/roadmap fluff).
Language: Roman Hinglish (role names, code, schemas, APIs English mein).
"""
    try:
        plan: EngExecutionPlan = invoke_structured(EngExecutionPlan, prompt)
        metrics = plan.engineering_metrics[:6]
        tasks = [t.model_dump() for t in plan.tasks[:6]]
        if not metrics or len(tasks) < 4:
            metrics, tasks = default_eng_plan()
    except Exception:
        metrics, tasks = default_eng_plan()

    print(f"[TECH PLANNER] Assigned {len(tasks)} build tasks (Applied AI + Backend Integration) | {len(metrics)} metrics.")
    return {
        "engineering_metrics": metrics,
        "eng_tasks": tasks,
        "retry_count": state.get("retry_count", 0),
        "max_retries": state.get("max_retries", 2),
    }


def dispatch_tasks(state: EngState):
    return [
        Send(
            "execute_eng_task",
            {
                "topic": state["topic"],
                "owner_role": t["owner_role"],
                "section_title": t["section_title"],
                "build_objective": t["build_objective"],
                "metric_owned": t["metric_owned"],
                "all_metrics": state["engineering_metrics"],
            },
        )
        for t in state["eng_tasks"]
    ]


# ---------------------------------------------------------------------------
# Node 2: Parallel Hands-On Builders (Applied AI & Backend Integration)
# ---------------------------------------------------------------------------
def execute_eng_task(state: WorkerState):
    docs_list = "\n".join(f"- {url}" for url in VERIFIED_DOCS)
    prompt = f"""
Tum ek senior **{state['owner_role']}** ho jo **{state['topic']}** aaj code kar raha hai.
Language: Clear Roman Hinglish (technical terms, JSON keys, code snippets, aur APIs English mein).

Section: {state['section_title']}
Build Objective: {state['build_objective']}
Metric You Own: {state['metric_owned']}

Verified Official Docs (sirf inhi URLs ko markdown links [Title](URL) mein use karo; fake URL mat banao):
{docs_list}

Deliverable Structure (hands-on, build-today ready):
- **Role Scope & Metric Impact** (2 lines)
- **Step-by-Step Implementation Tasks** (exact files/modules/logic to build)
- **AI <-> Backend Interface Contract** (exact input/output JSON fields ya endpoint signature)
- **2 Real Production Failure Modes & Fix**
- **Exact Tech Stack & Official Citations**
- **Acceptance Criteria** (2 testable `- [ ]` checkboxes)
"""
    text = invoke_text(prompt)
    section = f"## {state['section_title']}\n*Owner: **{state['owner_role']}** | Metric: {state['metric_owned']}*\n\n{text}"
    print(f"[TASK DONE] {state['owner_role']} -> {state['section_title']}")
    return {"build_sections": [section]}


# ---------------------------------------------------------------------------
# Node 3: Spec Compiler / Refiner
# ---------------------------------------------------------------------------
def compile_spec(state: EngState):
    attempt = state.get("retry_count", 0) + 1
    metrics_md = "\n".join(f"- {m}" for m in state["engineering_metrics"])
    reflection_notes = state.get("reflection_notes", "")

    if not reflection_notes:
        body = "\n\n---\n\n".join(state["build_sections"])
        citations_md = "\n".join(f"- {url}" for url in VERIFIED_DOCS)
        draft = (
            f"# Applied AI + Backend Integration Build Spec: {state['topic']}\n\n"
            f"**Roles:** Applied AI Engineer & Backend Integration Engineer | **Engine:** `gemini-helium` -> `openai` -> `sarvam-105b` | **Draft:** v{attempt}\n\n"
            "## Locked Engineering Metrics\n\n"
            f"{metrics_md}\n\n"
            "---\n\n"
            f"{body}\n\n"
            "---\n\n"
            "## Verified Reference Documentation\n\n"
            f"{citations_md}\n"
        )
    else:
        prompt = f"""
Tum ek Staff Engineer ho. Tech Lead review feedback aur fix plan ke basis par is Applied AI + Backend Integration spec ko upgrade karo.
Language: Roman Hinglish (technical terms, schemas, APIs English mein).
CRITICAL: Saare 6 sections (3 Applied AI + 3 Backend Integration) aur saare verified URLs intact rakho.

Locked Metrics:
{metrics_md}

Fix Plan:
{reflection_notes}

Current Draft:
{state['draft_spec']}

Return the complete improved Markdown spec directly.
"""
        draft = invoke_text(prompt)

    print(f"[SPEC COMPILER] Compiled Draft v{attempt} ({len(draft)} chars)")
    return {"draft_spec": draft}


# ---------------------------------------------------------------------------
# Node 4: Tech Lead Review Gate (Critic)
# ---------------------------------------------------------------------------
def critic(state: EngState):
    metrics_md = "\n".join(f"- {m}" for m in state["engineering_metrics"])
    prompt = f"""
Tum ek strict Tech Lead ho jo Applied AI Engineer aur Backend Integration Engineer ke combined execution spec ko review kar raha hai.

Scoring Checklist (0-100):
1. Kya 3 Applied AI Engineer tasks (LangGraph pipeline, context/prompts/redaction/routing, evals/tracing) concrete hain?
2. Kya 3 Backend Integration Engineer tasks (webhooks/HMAC/idempotency, async queue/retries/state, diff-hunk mapping/GitHub REST/rate-limits) concrete hain?
3. Kya AI <-> Backend JSON/API handoff contract clear hai?
4. Kya testable Acceptance Criteria (`- [ ]`) aur real official citations included hain?

Metrics:
{metrics_md}

Draft (first 24,000 chars):
{state['draft_spec'][:24000]}
"""
    try:
        review: TechLeadReview = invoke_structured(TechLeadReview, prompt)
        score = review.score
        approved = review.approved or score >= 85
        gaps = review.gaps
        feedback = review.feedback
    except Exception as exc:
        fallback_text = invoke_text(
            prompt + "\n\nGive a short review: estimated score /100 and top 3 gaps."
        )
        score = 80
        approved = False
        gaps = [f"Fallback review mode: {exc}"]
        feedback = fallback_text[:600]

    print(
        f"[TECH LEAD REVIEW] Score: {score}/100 | Approved: {approved} | "
        f"Retry: {state['retry_count']}/{state['max_retries']}"
    )
    return {
        "critic_score": score,
        "critic_approved": approved,
        "critic_gaps": gaps,
        "critic_feedback": feedback,
    }


# ---------------------------------------------------------------------------
# Node 5: Reflector (Fix Plan)
# ---------------------------------------------------------------------------
def reflector(state: EngState):
    next_retry = state.get("retry_count", 0) + 1
    prompt = f"""
Tum ek Principal Engineer Reflector ho. Tech Lead ne spec ko {state['critic_score']}/100 diya hai.

Gaps: {state['critic_gaps']}
Feedback: {state['critic_feedback']}

3-5 exact technical fixes likho taaki next draft 90+/100 score kare (Roman Hinglish, bullet points).
Koi fake URL add mat karna.
"""
    notes = invoke_text(prompt)
    print(f"[REFLECTOR] Fix plan ready -> triggering Retry {next_retry}/{state['max_retries']}")
    return {
        "retry_count": next_retry,
        "reflection_notes": notes,
    }


def route_after_critic(state: EngState) -> Literal["reflector", "save_and_finish"]:
    if state.get("critic_approved", False):
        return "save_and_finish"
    if state.get("retry_count", 0) >= state.get("max_retries", 2):
        print("[ROUTER] Retry limit reached -> finalizing best spec.")
        return "save_and_finish"
    return "reflector"


# ---------------------------------------------------------------------------
# Node 6: Ship Final Spec
# ---------------------------------------------------------------------------
def save_and_finish(state: EngState):
    summary = (
        "\n\n---\n\n"
        "## Tech Lead Final Sign-off\n\n"
        f"- **Score:** {state['critic_score']} / 100\n"
        f"- **Approved:** {state['critic_approved']}\n"
        f"- **Refinement Loops Used:** {state['retry_count']} / {state['max_retries']}\n"
        f"- **Final Feedback:** {state['critic_feedback']}\n"
    )
    final_md = state["draft_spec"] + summary
    out_file = Path("applied_ai_and_backend_spec.md")
    out_file.write_text(final_md, encoding="utf-8")
    print(f"[SHIPPED] Spec saved -> {out_file.resolve()}")
    return {"final_result": final_md}


# ---------------------------------------------------------------------------
# Graph Assembly
# ---------------------------------------------------------------------------
builder = StateGraph(state_schema=EngState)
builder.add_node("planner", planner)
builder.add_node("execute_eng_task", execute_eng_task)
builder.add_node("compile_spec", compile_spec)
builder.add_node("critic", critic)
builder.add_node("reflector", reflector)
builder.add_node("save_and_finish", save_and_finish)

builder.add_edge(START, "planner")
builder.add_conditional_edges("planner", dispatch_tasks, ["execute_eng_task"])
builder.add_edge("execute_eng_task", "compile_spec")
builder.add_edge("compile_spec", "critic")
builder.add_conditional_edges(
    "critic",
    route_after_critic,
    {
        "reflector": "reflector",
        "save_and_finish": "save_and_finish",
    },
)
builder.add_edge("reflector", "compile_spec")
builder.add_edge("save_and_finish", END)

graph = builder.compile()


if __name__ == "__main__":
    initial_state: EngState = {
        "topic": "chatbot use contractual document achive p95 p99 on vectordb and graphdb, attach citation images from documents Agent (Multi-Agent)",
        "engineering_metrics": [],
        "eng_tasks": [],
        "build_sections": [],
        "draft_spec": "",
        "critic_score": 0,
        "critic_approved": False,
        "critic_gaps": [],
        "critic_feedback": "",
        "reflection_notes": "",
        "retry_count": 0,
        "max_retries": 2,
        "final_result": "",
    }

    final_state = graph.invoke(initial_state, config={"recursion_limit": 25})
    print("\n=== APPLIED AI + BACKEND INTEGRATION SPEC COMPLETE ===")
    print(f"Tech Lead Score : {final_state['critic_score']}/100")
    print(f"Approved        : {final_state['critic_approved']}")
    print(f"Retries Used    : {final_state['retry_count']}/{final_state['max_retries']}")
    print("Output Saved To : applied_ai_and_backend_spec.md")
