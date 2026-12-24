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
# Verified Official Documentation URLs (reference links for manager oversight)
# ---------------------------------------------------------------------------
VERIFIED_DOCS = [
    "https://aistudio.google.com/docs/whats-new-gemini-helium",
    "https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/choosing-permissions-for-a-github-app",
    "https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries",
    "https://docs.github.com/rest/overview/rate-limits-for-the-rest-api",
    "https://docs.langchain.com/langsmith/evaluation",
    "https://docs.langchain.com/langsmith/evaluation-quickstart",
    "https://docs.sarvam.ai/api/token-factory/chat-completions",
]


# ---------------------------------------------------------------------------
# Manager-Specific Structured Output Schemas
# ---------------------------------------------------------------------------
class ManagerWorkstream(BaseModel):
    hat: str = Field(description="Manager responsibility area, e.g., Delivery & Roadmap")
    section_title: str = Field(description="Section title in the Manager Playbook")
    manager_action: str = Field(description="Exact actions & decisions the Manager must execute")
    kpi_owned: str = Field(description="Business/delivery KPI the Manager tracks here")


class ManagerPlan(BaseModel):
    leadership_kpis: list[str] = Field(description="5-6 measurable delivery, budget, adoption, and risk KPIs")
    workstreams: list[ManagerWorkstream] = Field(description="Exactly 6 parallel manager workstreams")


class ExecutiveReview(BaseModel):
    score: int = Field(ge=0, le=100, description="Leadership readiness score from 0 to 100")
    approved: bool = Field(description="True only if score >= 85 and executable by a Manager today")
    gaps: list[str] = Field(description="Missing decisions, unclear ownership, or unmitigated delivery risks")
    feedback: str = Field(description="Direct VP/CTO feedback to the Engineering Manager")


# ---------------------------------------------------------------------------
# Graph State Definitions
# ---------------------------------------------------------------------------
class ManagerState(TypedDict):
    topic: str
    leadership_kpis: list[str]
    workstreams: list[dict]
    playbook_sections: Annotated[list[str], add]
    draft_playbook: str
    critic_score: int
    critic_approved: bool
    critic_gaps: list[str]
    critic_feedback: str
    reflection_notes: str
    retry_count: int
    max_retries: int
    final_result: str


class WorkstreamState(TypedDict):
    topic: str
    hat: str
    section_title: str
    manager_action: str
    kpi_owned: str
    all_kpis: list[str]


# ---------------------------------------------------------------------------
# Default Manager Playbook Plan (Fallback)
# ---------------------------------------------------------------------------
def default_manager_plan() -> tuple[list[str], list[dict]]:
    kpis = [
        "MVP shadow-mode pilot delivered within 4 weeks (on-time milestone rate >= 90%)",
        "Developer PR review wait time reduced by >= 40% during pilot",
        "AI comment acceptance rate >= 75% (low noise / low developer frustration)",
        "Monthly LLM & infra spend capped within approved budget (<= $0.18/PR avg)",
        "100% RACI ownership clarity (zero unassigned tasks across teams)",
        "Zero P0 security/secret-leak incidents with working 1-click kill-switch",
    ]
    workstreams = [
        {
            "hat": "Product & Scope Ownership",
            "section_title": "1. Scope Alignment, MVP vs Phase-2 & Stakeholder Sign-off",
            "manager_action": "Define exact business problem, what is IN scope for MVP, what is OUT of scope (don't build yet), and get Product/CTO alignment.",
            "kpi_owned": "Zero mid-sprint scope creep & clear MVP sign-off",
        },
        {
            "hat": "People, Team & RACI",
            "section_title": "2. Team Allocation, RACI Matrix & Daily Cadence",
            "manager_action": "Map responsibilities across Architect, Backend, AI, GitHub, QA, and Security; set standups, code-review norms, and escalation owners.",
            "kpi_owned": "100% RACI clarity & zero blocked engineers > 24h",
        },
        {
            "hat": "Delivery & Roadmap",
            "section_title": "3. Week-by-Week Sprint Roadmap & Milestones",
            "manager_action": "Break delivery into 4 weekly sprints (Foundation -> Agents -> GitHub Pilot -> Hardening), track critical path dependencies, and set demo dates.",
            "kpi_owned": "MVP shadow-mode pilot delivered in 4 weeks",
        },
        {
            "hat": "Budget & ROI Governance",
            "section_title": "4. Cost Cap, Budget Approval & ROI Tracking",
            "manager_action": "Set monthly LLM/infra spending alerts, approve model routing budget, and define how to prove engineering hours saved to leadership.",
            "kpi_owned": "Spend within cap (<= $0.18/PR) & measurable ROI",
        },
        {
            "hat": "Risk & Go/No-Go Gates",
            "section_title": "5. Risk Register, Escalation Path & Go/No-Go Checklist",
            "manager_action": "Identify top delivery/security/adoption risks (false positives, secret leak, API outage), assign mitigation owners, and define rollback/kill-switch triggers.",
            "kpi_owned": "Zero P0 security incidents & instant rollback readiness",
        },
        {
            "hat": "Rollout & Change Management",
            "section_title": "6. Pilot Rollout, Developer Adoption & Executive Reporting",
            "manager_action": "Pick 2 pilot repos, gather weekly developer feedback surveys, handle pushback/training, and send concise weekly RAG (Red/Amber/Green) updates to VP.",
            "kpi_owned": "Comment acceptance >= 75% & high team adoption",
        },
    ]
    return kpis, workstreams


# ---------------------------------------------------------------------------
# Node 1: Manager Strategist (Planner)
# ---------------------------------------------------------------------------
def planner(state: ManagerState):
    topic = state["topic"]
    prompt = f"""
Tum ek senior Engineering Manager ho jo is project ki delivery aur team leadership own karta hai:
"{topic}"

SIRF Manager ke perspective se 6 parallel leadership workstreams plan karo — ki MANAGER khud kya decide karega, team se kya karwayega, aur risks/budget/timeline kaise control karega.
Deep coding ya low-level implementation instructions mat do; focus on decisions, ownership, cadence, KPIs, aur governance.
Language: Roman Hinglish (management aur technical terms English mein).
"""
    try:
        plan: ManagerPlan = invoke_structured(ManagerPlan, prompt)
        kpis = plan.leadership_kpis[:6]
        workstreams = [w.model_dump() for w in plan.workstreams[:6]]
        if not kpis or len(workstreams) < 4:
            kpis, workstreams = default_manager_plan()
    except Exception:
        kpis, workstreams = default_manager_plan()

    print(f"[MANAGER PLANNER] Locked {len(kpis)} KPIs | {len(workstreams)} parallel workstreams.")
    return {
        "leadership_kpis": kpis,
        "workstreams": workstreams,
        "retry_count": state.get("retry_count", 0),
        "max_retries": state.get("max_retries", 2),
    }


def dispatch_workstreams(state: ManagerState):
    return [
        Send(
            "execute_manager_workstream",
            {
                "topic": state["topic"],
                "hat": w["hat"],
                "section_title": w["section_title"],
                "manager_action": w["manager_action"],
                "kpi_owned": w["kpi_owned"],
                "all_kpis": state["leadership_kpis"],
            },
        )
        for w in state["workstreams"]
    ]


# ---------------------------------------------------------------------------
# Node 2: Parallel Manager Workstream Writers
# ---------------------------------------------------------------------------
def execute_manager_workstream(state: WorkstreamState):
    docs_list = "\n".join(f"- {url}" for url in VERIFIED_DOCS)
    prompt = f"""
Tum ek Engineering Manager ho jo **{state['topic']}** project lead kar raha hai.
Is section ko SIRF **Manager ke execution angle** se likho (code mat likho; batao Manager kya decision lega, kis se baat karega, kya track karega, aur blocker aane par kya karega).
Language: Clear Roman Hinglish (management aur tech terms English mein).

Manager Hat: {state['hat']}
Section: {state['section_title']}
Core Responsibility: {state['manager_action']}
KPI You Track: {state['kpi_owned']}

Optional Reference Links (sirf zaroorat ho toh inhi mein se use karo, koi fake link mat banao):
{docs_list}

Structure (crisp, executive, actionable today):
- **Manager Ownership & Why It Matters** (2 lines)
- **Manager's Step-by-Step Action Checklist** (kya karna hai, kis role ko assign karna hai, kab review karna hai)
- **Key Decisions & Trade-offs** (2 clear calls the Manager must make)
- **Red Flags / Escalation Triggers & Contingency** (2 realistic risks aur turant lene wala action)
- **Sign-off Criteria** (2 testable `- [ ]` checkboxes)
"""
    text = invoke_text(prompt)
    section = f"## {state['section_title']}\n*Manager Hat: {state['hat']} | KPI: {state['kpi_owned']}*\n\n{text}"
    print(f"[WORKSTREAM DONE] {state['hat']} -> {state['section_title']}")
    return {"playbook_sections": [section]}


# ---------------------------------------------------------------------------
# Node 3: Playbook Compiler / Refiner
# ---------------------------------------------------------------------------
def compile_playbook(state: ManagerState):
    attempt = state.get("retry_count", 0) + 1
    kpis_md = "\n".join(f"- {k}" for k in state["leadership_kpis"])
    reflection_notes = state.get("reflection_notes", "")

    if not reflection_notes:
        body = "\n\n---\n\n".join(state["playbook_sections"])
        draft = (
            f"# Engineering Manager Playbook: {state['topic']}\n\n"
            f"**Perspective:** Engineering Manager Execution Only | **Engine:** `gemini-helium` -> `openai` -> `sarvam-105b` | **Draft:** v{attempt}\n\n"
            "## Locked Leadership & Delivery KPIs\n\n"
            f"{kpis_md}\n\n"
            "---\n\n"
            f"{body}\n"
        )
    else:
        prompt = f"""
Tum ek Senior Engineering Manager ho. VP/CTO Review Board ke feedback ke basis par is Manager Playbook ko upgrade karo.
Language: Roman Hinglish (management/tech terms English mein).
CRITICAL: Strictly Manager ke perspective mein raho (code/low-level architecture dump mat add karna). Saare 6 sections aur existing URLs intact rakho.

Locked KPIs:
{kpis_md}

Improvement Plan:
{reflection_notes}

Current Playbook:
{state['draft_playbook']}

Return the complete improved Markdown playbook directly.
"""
        draft = invoke_text(prompt)

    print(f"[PLAYBOOK] Compiled Draft v{attempt} ({len(draft)} chars)")
    return {"draft_playbook": draft}


# ---------------------------------------------------------------------------
# Node 4: VP / CTO Review Board (Critic)
# ---------------------------------------------------------------------------
def critic(state: ManagerState):
    kpis_md = "\n".join(f"- {k}" for k in state["leadership_kpis"])
    prompt = f"""
Tum ek strict VP of Engineering / CTO ho jo apne Engineering Manager ka Playbook review kar raha hai.

Scoring Checklist (0-100):
1. Kya yeh document strictly Manager ke perspective mein hai (decisions, ownership, timeline, budget, risk, adoption — not raw coding)?
2. Kya saare 6 workstreams clear aur actionable hain?
3. Kya clear Go/No-Go gates, escalation triggers, aur rollback/kill-switch decision rules hain?
4. Kya testable Manager Sign-off criteria (`- [ ]`) diye gaye hain?

Leadership KPIs:
{kpis_md}

Playbook (first 24,000 chars):
{state['draft_playbook'][:24000]}
"""
    try:
        review: ExecutiveReview = invoke_structured(ExecutiveReview, prompt)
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
        f"[VP REVIEW] Score: {score}/100 | Approved: {approved} | "
        f"Retry: {state['retry_count']}/{state['max_retries']}"
    )
    return {
        "critic_score": score,
        "critic_approved": approved,
        "critic_gaps": gaps,
        "critic_feedback": feedback,
    }


# ---------------------------------------------------------------------------
# Node 5: Reflector (Executive Fix Plan)
# ---------------------------------------------------------------------------
def reflector(state: ManagerState):
    next_retry = state.get("retry_count", 0) + 1
    prompt = f"""
Tum ek Executive Coach ho. VP ne Manager Playbook ko {state['critic_score']}/100 diya hai.

Gaps: {state['critic_gaps']}
Feedback: {state['critic_feedback']}

Manager ke liye 3-5 crisp, actionable fixes likho taaki next draft 90+/100 score kare (Roman Hinglish, bullet points).
Koi naya fake URL ya raw code add mat karna.
"""
    notes = invoke_text(prompt)
    print(f"[REFLECTOR] Fix plan ready -> triggering Retry {next_retry}/{state['max_retries']}")
    return {
        "retry_count": next_retry,
        "reflection_notes": notes,
    }


def route_after_critic(state: ManagerState) -> Literal["reflector", "save_and_finish"]:
    if state.get("critic_approved", False):
        return "save_and_finish"
    if state.get("retry_count", 0) >= state.get("max_retries", 2):
        print("[ROUTER] Retry limit reached -> finalizing best playbook.")
        return "save_and_finish"
    return "reflector"


# ---------------------------------------------------------------------------
# Node 6: Save Final Manager Playbook
# ---------------------------------------------------------------------------
def save_and_finish(state: ManagerState):
    summary = (
        "\n\n---\n\n"
        "## VP / CTO Final Sign-off\n\n"
        f"- **Score:** {state['critic_score']} / 100\n"
        f"- **Approved:** {state['critic_approved']}\n"
        f"- **Refinement Loops Used:** {state['retry_count']} / {state['max_retries']}\n"
        f"- **Final Feedback:** {state['critic_feedback']}\n"
    )
    final_md = state["draft_playbook"] + summary
    out_file = Path("engineering_manager_playbook.md")
    out_file.write_text(final_md, encoding="utf-8")
    print(f"[SHIPPED] Manager Playbook saved -> {out_file.resolve()}")
    return {"final_result": final_md}


# ---------------------------------------------------------------------------
# Graph Assembly
# ---------------------------------------------------------------------------
builder = StateGraph(state_schema=ManagerState)
builder.add_node("planner", planner)
builder.add_node("execute_manager_workstream", execute_manager_workstream)
builder.add_node("compile_playbook", compile_playbook)
builder.add_node("critic", critic)
builder.add_node("reflector", reflector)
builder.add_node("save_and_finish", save_and_finish)

builder.add_edge(START, "planner")
builder.add_conditional_edges("planner", dispatch_workstreams, ["execute_manager_workstream"])
builder.add_edge("execute_manager_workstream", "compile_playbook")
builder.add_edge("compile_playbook", "critic")
builder.add_conditional_edges(
    "critic",
    route_after_critic,
    {
        "reflector": "reflector",
        "save_and_finish": "save_and_finish",
    },
)
builder.add_edge("reflector", "compile_playbook")
builder.add_edge("save_and_finish", END)

graph = builder.compile()


if __name__ == "__main__":
    initial_state: ManagerState = {
        "topic": "chatbot use contractual document achive p95 p99 on vectordb and graphdb, attach citation images from documents Agent (Multi-Agent)",
        "leadership_kpis": [],
        "workstreams": [],
        "playbook_sections": [],
        "draft_playbook": "",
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
    print("\n=== ENGINEERING MANAGER PLAYBOOK COMPLETE ===")
    print(f"VP Review Score : {final_state['critic_score']}/100")
    print(f"Approved        : {final_state['critic_approved']}")
    print(f"Retries Used    : {final_state['retry_count']}/{final_state['max_retries']}")
    print("Output Saved To : engineering_manager_playbook.md")
