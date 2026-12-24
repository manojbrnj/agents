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
# Verified Official Documentation URLs (no hallucinated links)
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
# Structured Output Schemas
# ---------------------------------------------------------------------------
class TeamTask(BaseModel):
    role: str = Field(description="Enterprise role name, e.g., Principal Architect")
    section_title: str = Field(description="Section title for the final blueprint")
    objective: str = Field(description="Exact deliverable this role must produce today")
    metric_owned: str = Field(description="Primary success metric this role is accountable for")


class ResearchPlan(BaseModel):
    success_metrics: list[str] = Field(description="5-6 measurable enterprise success metrics")
    tasks: list[TeamTask] = Field(description="Exactly 6 parallel team tasks")


class CriticReview(BaseModel):
    score: int = Field(ge=0, le=100, description="Enterprise readiness score from 0 to 100")
    approved: bool = Field(description="True only if score >= 85 and blueprint is build-today ready")
    gaps: list[str] = Field(description="Specific missing details, risks, or weak sections")
    feedback: str = Field(description="Direct review board feedback for the RFC author")


# ---------------------------------------------------------------------------
# Graph State Definitions
# ---------------------------------------------------------------------------
class TeamState(TypedDict):
    topic: str
    success_metrics: list[str]
    team_tasks: list[dict]
    research_results: Annotated[list[str], add]
    draft_report: str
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
    role: str
    section_title: str
    objective: str
    metric_owned: str
    all_metrics: list[str]


# ---------------------------------------------------------------------------
# Default Fallback Plan (guarantees Planner never crashes)
# ---------------------------------------------------------------------------
def default_plan() -> tuple[list[str], list[dict]]:
    metrics = [
        "Review latency P95 < 90 seconds per PR",
        "False-positive (noise) rate < 15% on curated test PRs",
        "High-severity bug & security recall >= 80%",
        "Zero duplicate comments on webhook redelivery (commit SHA idempotency)",
        "Least-privilege GitHub App permissions (no merge/admin write)",
        "Controlled cost per PR via deterministic pre-filter + thinking_level routing",
    ]
    tasks = [
        {
            "role": "Principal Architect",
            "section_title": "1. End-to-End Architecture & MVP Folder Structure",
            "objective": "Design full system flow, AST/diff context builder, tradeoffs, and exact folder structure to code today.",
            "metric_owned": "Review latency P95 < 90s & modular maintainability",
        },
        {
            "role": "Backend & Platform Engineer",
            "section_title": "2. Webhook Server, Queues & Idempotency",
            "objective": "FastAPI/Node webhook handler, X-Hub-Signature-256 verification, async worker queue, and retry/dedupe logic.",
            "metric_owned": "Zero duplicate comments on webhook redelivery",
        },
        {
            "role": "AI / LangGraph Engineer",
            "section_title": "3. Multi-Agent Review Pipeline (Gemini Helium)",
            "objective": "Orchestrator + parallel specialists (Security, Perf, Bug, Style) via Send + noise-filtering Critic + thinking_level routing.",
            "metric_owned": "False-positive rate < 15% & controlled token cost",
        },
        {
            "role": "GitHub Integration Engineer",
            "section_title": "4. GitHub App, Permissions & Inline PR Comments",
            "objective": "Least-privilege app setup, diff hunk position mapping, REST review API calls, and primary/secondary rate-limit handling.",
            "metric_owned": "Least-privilege access & reliable inline comment delivery",
        },
        {
            "role": "QA & Evals Lead",
            "section_title": "5. Golden Dataset, Evals & Acceptance Testing",
            "objective": "Design a 10-PR golden test set with known bugs, precision/recall measurement, and LangSmith offline/online eval checks.",
            "metric_owned": "High-severity recall >= 80%",
        },
        {
            "role": "Security & Delivery Lead",
            "section_title": "6. RACI Ownership, Security & Day-1 Build Order",
            "objective": "Clear role ownership (AI/Backend vs DevOps vs Security vs PM), rollout stages, kill-switch, and step-by-step TODAY build checklist.",
            "metric_owned": "Safe enterprise rollout & clear ownership",
        },
    ]
    return metrics, tasks


# ---------------------------------------------------------------------------
# Node 1: Engineering Manager (Dynamic Planner)
# ---------------------------------------------------------------------------
def planner(state: TeamState):
    topic = state["topic"]
    prompt = f"""
Tum ek Enterprise Engineering Manager ho jo is client project ko deliver kar rahe ho:
"{topic}"

Ek real 6-person team plan banao jinka kaam sirf research karke aisa build-today blueprint dena hai jo saare enterprise success metrics pass kare.
Roles include karo: Principal Architect, Backend & Platform Engineer, AI / LangGraph Engineer, GitHub Integration Engineer, QA & Evals Lead, Security & Delivery Lead.
Language: Roman Hinglish (role names aur technical terms English mein).
"""
    try:
        plan: ResearchPlan = invoke_structured(ResearchPlan, prompt)
        metrics = plan.success_metrics[:6]
        tasks = [t.model_dump() for t in plan.tasks[:6]]
        if not metrics or len(tasks) < 4:
            metrics, tasks = default_plan()
    except Exception:
        metrics, tasks = default_plan()

    print(f"[EM / PLANNER] Assigned {len(tasks)} parallel team roles | {len(metrics)} success metrics locked.")
    return {
        "success_metrics": metrics,
        "team_tasks": tasks,
        "retry_count": state.get("retry_count", 0),
        "max_retries": state.get("max_retries", 2),
    }


def dispatch_team(state: TeamState):
    return [
        Send(
            "research_subtopic",
            {
                "topic": state["topic"],
                "role": t["role"],
                "section_title": t["section_title"],
                "objective": t["objective"],
                "metric_owned": t["metric_owned"],
                "all_metrics": state["success_metrics"],
            },
        )
        for t in state["team_tasks"]
    ]


# ---------------------------------------------------------------------------
# Node 2: Parallel Specialist Team Workers
# ---------------------------------------------------------------------------
def research_subtopic(state: WorkerState):
    docs_list = "\n".join(f"- {url}" for url in VERIFIED_DOCS)
    prompt = f"""
Tum ek real enterprise team mein **{state['role']}** ho.
Tumhe **{state['topic']}** project ke liye apna section complete karke Review Board ko submit karna hai.
Language: Clear Roman Hinglish (technical terms, APIs, commands, aur code English mein).

Section: {state['section_title']}
Tumhara Objective: {state['objective']}
Metric Tum Own Karte Ho: {state['metric_owned']}

Verified Official Docs (sirf inhi URLs ko markdown citation links [Title](URL) ke roop mein use karo; koi fake URL mat banana):
{docs_list}

Deliverable Structure (tight, actionable, build-today ready):
- **Role Accountability & Metric Impact** (2 lines)
- **Step-by-Step Build Instructions (Aaj Hi Start Karne Ke Liye)**
- **Exact Tech Stack, APIs & Official Citations**
- **2 Real Enterprise Failure Modes & Fix**
- **Acceptance Criteria** (2 testable `- [ ]` checkboxes)
"""
    text = invoke_text(prompt)
    section = f"## {state['section_title']}\n*Owner: {state['role']} | Metric: {state['metric_owned']}*\n\n{text}"
    print(f"[ROLE DONE] {state['role']} -> {state['section_title']}")
    return {"research_results": [section]}


# ---------------------------------------------------------------------------
# Node 3: Staff Engineer (RFC Compiler / Rewriter)
# ---------------------------------------------------------------------------
def compile_report(state: TeamState):
    attempt = state.get("retry_count", 0) + 1
    metrics_md = "\n".join(f"- {m}" for m in state["success_metrics"])
    reflection_notes = state.get("reflection_notes", "")

    if not reflection_notes:
        team_body = "\n\n---\n\n".join(state["research_results"])
        citations_md = "\n".join(f"- {url}" for url in VERIFIED_DOCS)
        draft = (
            f"# Enterprise Team Blueprint: {state['topic']}\n\n"
            f"**Engine:** `gemini-helium` -> `openai` -> `sarvam-105b` | **Draft:** v{attempt}\n\n"
            "## Locked Enterprise Success Metrics\n\n"
            f"{metrics_md}\n\n"
            "---\n\n"
            f"{team_body}\n\n"
            "---\n\n"
            "## Verified Reference Documentation\n\n"
            f"{citations_md}\n"
        )
    else:
        prompt = f"""
Tum ek Staff Engineer (RFC Author) ho. Architecture Review Board ke feedback aur Reflector plan ke basis par is blueprint ko upgrade karo.
Language: Roman Hinglish (technical terms English mein).
CRITICAL: Saare 6 team sections aur existing verified URLs ko intact rakho — koi URL change ya invent mat karna.

Locked Success Metrics:
{metrics_md}

Reflector Fix Plan:
{reflection_notes}

Current Draft:
{state['draft_report']}

Return the complete improved Markdown blueprint directly.
"""
        draft = invoke_text(prompt)

    print(f"[RFC AUTHOR] Compiled Draft v{attempt} ({len(draft)} chars)")
    return {"draft_report": draft}


# ---------------------------------------------------------------------------
# Node 4: Architecture Review Board (Critic Quality Gate)
# ---------------------------------------------------------------------------
def critic(state: TeamState):
    metrics_md = "\n".join(f"- {m}" for m in state["success_metrics"])
    prompt = f"""
Tum ek strict Enterprise Architecture Review Board ho.
Check karo kya yeh blueprint itna complete aur practical hai ki team AAJ HI implementation start kar sake aur saare success metrics pass hon?

Scoring Checklist (0-100):
1. All 6 role sections complete (Architecture, Webhook, Multi-Agent, GitHub Integration, Evals, Ownership)?
2. Real official doc URLs cited properly?
3. Concrete build-today steps + testable Acceptance Criteria (`- [ ]`)?
4. Enterprise guardrails covered (HMAC signature, idempotency, rate limits, least-privilege, false-positive control, kill-switch)?

Success Metrics:
{metrics_md}

Draft (first 24,000 chars):
{state['draft_report'][:24000]}
"""
    try:
        review: CriticReview = invoke_structured(CriticReview, prompt)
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
        f"[REVIEW BOARD] Score: {score}/100 | Approved: {approved} | "
        f"Retry: {state['retry_count']}/{state['max_retries']}"
    )
    return {
        "critic_score": score,
        "critic_approved": approved,
        "critic_gaps": gaps,
        "critic_feedback": feedback,
    }


# ---------------------------------------------------------------------------
# Node 5: Reflector (Actionable Fix Generator)
# ---------------------------------------------------------------------------
def reflector(state: TeamState):
    next_retry = state.get("retry_count", 0) + 1
    prompt = f"""
Tum ek Principal Engineering Reflector ho.
Review Board ne blueprint ko {state['critic_score']}/100 diya hai.

Gaps: {state['critic_gaps']}
Feedback: {state['critic_feedback']}

Staff Engineer ke liye 3-5 exact, concrete fix instructions likho taaki next draft 90+/100 score kare (Roman Hinglish, bullet points).
Koi naya fake URL add mat karna.
"""
    notes = invoke_text(prompt)
    print(f"[REFLECTOR] Fix plan generated -> triggering Retry {next_retry}/{state['max_retries']}")
    return {
        "retry_count": next_retry,
        "reflection_notes": notes,
    }


def route_after_critic(state: TeamState) -> Literal["reflector", "save_and_finish"]:
    if state.get("critic_approved", False):
        return "save_and_finish"
    if state.get("retry_count", 0) >= state.get("max_retries", 2):
        print("[ROUTER] Retry limit reached -> finalizing best blueprint.")
        return "save_and_finish"
    return "reflector"


# ---------------------------------------------------------------------------
# Node 6: Ship Final Blueprint
# ---------------------------------------------------------------------------
def save_and_finish(state: TeamState):
    summary = (
        "\n\n---\n\n"
        "## Review Board Final Sign-off\n\n"
        f"- **Score:** {state['critic_score']} / 100\n"
        f"- **Approved:** {state['critic_approved']}\n"
        f"- **Refinement Loops Used:** {state['retry_count']} / {state['max_retries']}\n"
        f"- **Final Feedback:** {state['critic_feedback']}\n"
    )
    final_md = state["draft_report"] + summary
    out_file = Path("enterprise_pr_review_blueprint.md")
    out_file.write_text(final_md, encoding="utf-8")
    print(f"[SHIPPED] Blueprint saved -> {out_file.resolve()}")
    return {"final_result": final_md}


# ---------------------------------------------------------------------------
# Graph Assembly
# ---------------------------------------------------------------------------
builder = StateGraph(state_schema=TeamState)
builder.add_node("planner", planner)
builder.add_node("research_subtopic", research_subtopic)
builder.add_node("compile_report", compile_report)
builder.add_node("critic", critic)
builder.add_node("reflector", reflector)
builder.add_node("save_and_finish", save_and_finish)

builder.add_edge(START, "planner")
builder.add_conditional_edges("planner", dispatch_team, ["research_subtopic"])
builder.add_edge("research_subtopic", "compile_report")
builder.add_edge("compile_report", "critic")
builder.add_conditional_edges(
    "critic",
    route_after_critic,
    {
        "reflector": "reflector",
        "save_and_finish": "save_and_finish",
    },
)
builder.add_edge("reflector", "compile_report")
builder.add_edge("save_and_finish", END)

graph = builder.compile()


if __name__ == "__main__":
    initial_state: TeamState = {
        "topic": "chatbot use contractual document achive p95 p99 on vectordb and graphdb, attach citation images from documents Agent (Multi-Agent)",
        "success_metrics": [],
        "team_tasks": [],
        "research_results": [],
        "draft_report": "",
        "critic_score": 0,
        "critic_approved": False,
        "critic_gaps": [],
        "critic_feedback": "",
        "reflection_notes": "",
        "retry_count": 0,
        "max_retries": 2,
        "final_result": "",
    }

    # Hard recursion limit safety rail
    final_state = graph.invoke(initial_state, config={"recursion_limit": 25})
    print("\n=== ENTERPRISE RESEARCH COMPLETE ===")
    print(f"Review Board Score : {final_state['critic_score']}/100")
    print(f"Approved           : {final_state['critic_approved']}")
    print(f"Retries Used       : {final_state['retry_count']}/{final_state['max_retries']}")
    print("Output Saved To    : enterprise_pr_review_blueprint.md")