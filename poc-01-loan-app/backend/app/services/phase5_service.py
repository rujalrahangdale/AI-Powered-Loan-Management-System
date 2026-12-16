from __future__ import annotations

from datetime import datetime, timezone
from threading import Lock
from typing import Any, Callable, Literal, TypedDict

import structlog
from fastapi import HTTPException
from langgraph.graph import END, START, StateGraph
from opentelemetry import trace
from sqlalchemy.orm import Session, joinedload

from app.models.application import ApplicationStatus, LoanApplication, LoanType
from app.services.application_service import (
    LOAN_INTEREST_RATES,
    REPAYMENT_CAPACITY_RATIO,
)
from app.utils.finance import calculate_emi

logger = structlog.get_logger()
tracer = trace.get_tracer("phase5-langgraph")


class LoanEvalState(TypedDict, total=False):
    application_id: int
    route: str
    route_trace: list[str]
    app_snapshot: dict[str, Any]
    risk_assessment: dict[str, Any]
    compliance_assessment: dict[str, Any]
    decision: dict[str, Any]
    generated_at: str


RouteName = Literal[
    "data_collector",
    "risk_assessor",
    "compliance_checker",
    "decision_maker",
    "END",
]


_REPORT_CACHE: dict[int, dict[str, Any]] = {}
_REPORT_CACHE_LOCK = Lock()


def _round2(value: float) -> float:
    return float(f"{value:.2f}")


def _parse_created_by_email(app: LoanApplication) -> str | None:
    initial_events = [item for item in app.status_history if item.old_status is None]
    if not initial_events:
        return None
    initial_events.sort(key=lambda item: item.changed_at)
    return initial_events[0].changed_by


def _build_data_collector_node(db: Session) -> Callable[[LoanEvalState], LoanEvalState]:
    def data_collector_node(state: LoanEvalState) -> LoanEvalState:
        with tracer.start_as_current_span("agent.data_collector.activate"):
            app_id = int(state["application_id"])
            app = (
                db.query(LoanApplication)
                .options(
                    joinedload(LoanApplication.applicant),
                    joinedload(LoanApplication.documents),
                    joinedload(LoanApplication.status_history),
                )
                .filter(LoanApplication.id == app_id)
                .first()
            )
            if not app:
                return {
                    **state,
                    "app_snapshot": {"error": f"Application {app_id} not found."},
                    "route_trace": [*state.get("route_trace", []), "data_collector"],
                }

            monthly_income = app.applicant.annual_income / 12 if app.applicant.annual_income else 0.0
            capacity_ratio = REPAYMENT_CAPACITY_RATIO.get(app.applicant.employment_status.value, 0.40)
            max_affordable_emi = monthly_income * capacity_ratio
            estimated_emi = calculate_emi(
                app.amount_requested,
                LOAN_INTEREST_RATES.get(app.loan_type, 12.0),
                app.tenure_months,
            )
            repayment_risk_acknowledged = any(
                "Repayment risk acknowledged" in (item.remarks or "")
                for item in app.status_history
            )

            snapshot = {
                "application_id": app.id,
                "applicant_id": app.applicant_id,
                "applicant_name": app.applicant.name,
                "created_by": _parse_created_by_email(app),
                "loan_type": app.loan_type.value,
                "amount_requested": app.amount_requested,
                "tenure_months": app.tenure_months,
                "status": app.status.value,
                "credit_score": app.applicant.credit_score,
                "annual_income": app.applicant.annual_income,
                "employment_status": app.applicant.employment_status.value,
                "monthly_income": _round2(monthly_income),
                "estimated_emi": _round2(estimated_emi),
                "max_affordable_emi": _round2(max_affordable_emi),
                "repayment_capacity_ratio": capacity_ratio,
                "repayment_risk_acknowledged": repayment_risk_acknowledged,
                "documents": [doc.doc_type.value for doc in app.documents],
                "document_count": len(app.documents),
                "verified_documents": sum(1 for doc in app.documents if doc.verified),
                "status_events": len(app.status_history),
            }
            return {
                **state,
                "app_snapshot": snapshot,
                "route_trace": [*state.get("route_trace", []), "data_collector"],
            }

    return data_collector_node


def _risk_assessor_node(state: LoanEvalState) -> LoanEvalState:
    with tracer.start_as_current_span("agent.risk_assessor.activate"):
        snapshot = state.get("app_snapshot", {})
        if snapshot.get("error"):
            return {
                **state,
                "risk_assessment": {
                    "risk_level": "unknown",
                    "risk_score": 100,
                    "reasoning": [snapshot["error"]],
                },
                "route_trace": [*state.get("route_trace", []), "risk_assessor"],
            }

        credit_score = snapshot.get("credit_score") or 0
        monthly_income = float(snapshot.get("monthly_income") or 0)
        estimated_emi = float(snapshot.get("estimated_emi") or 0)
        max_affordable_emi = float(snapshot.get("max_affordable_emi") or 0)
        dti_ratio = estimated_emi / monthly_income if monthly_income > 0 else 1.0

        risk_score = 100
        reasoning: list[str] = []

        if credit_score >= 750:
            risk_score -= 35
            reasoning.append("Credit score is strong (>=750).")
        elif credit_score >= 680:
            risk_score -= 20
            reasoning.append("Credit score is acceptable (680-749).")
        else:
            reasoning.append("Credit score is weak (<680).")

        if dti_ratio <= 0.35:
            risk_score -= 25
            reasoning.append("Estimated DTI is healthy (<=35%).")
        elif dti_ratio <= 0.50:
            risk_score -= 10
            reasoning.append("Estimated DTI is moderate (36%-50%).")
        else:
            reasoning.append("Estimated DTI is high (>50%).")

        if snapshot.get("employment_status") == "salaried":
            risk_score -= 10
            reasoning.append("Employment profile is salaried.")

        if estimated_emi > max_affordable_emi:
            risk_score += 25
            reasoning.append("Selected EMI exceeds the recommended affordable EMI.")
            if snapshot.get("repayment_risk_acknowledged"):
                reasoning.append("Applicant acknowledged the repayment-risk warning.")

        loan_type = snapshot.get("loan_type")
        if loan_type == LoanType.personal.value:
            risk_score += 5
            reasoning.append("Personal loans carry slightly higher baseline risk.")

        risk_score = max(0, min(100, risk_score))
        if risk_score <= 25:
            risk_level = "low"
        elif risk_score <= 55:
            risk_level = "medium"
        else:
            risk_level = "high"

        return {
            **state,
            "risk_assessment": {
                "risk_level": risk_level,
                "risk_score": risk_score,
                "dti_ratio": _round2(dti_ratio),
                "reasoning": reasoning,
            },
            "route_trace": [*state.get("route_trace", []), "risk_assessor"],
        }


def _compliance_checker_node(state: LoanEvalState) -> LoanEvalState:
    with tracer.start_as_current_span("agent.compliance_checker.activate"):
        snapshot = state.get("app_snapshot", {})
        loan_type = snapshot.get("loan_type")
        uploaded = set(snapshot.get("documents", []))

        required_docs = {"pan_card", "aadhaar_card", "salary_slip", "bank_statement"}
        if loan_type == LoanType.home.value:
            required_docs.add("property_docs")
        if loan_type == LoanType.auto.value:
            required_docs.add("employment_letter")

        if "id_proof" in uploaded:
            uploaded.update({"pan_card", "aadhaar_card"})
        if "income_proof" in uploaded:
            uploaded.add("salary_slip")

        missing_docs = sorted(required_docs - uploaded)
        verified_count = int(snapshot.get("verified_documents") or 0)
        status_ok = snapshot.get("status") in {
            ApplicationStatus.submitted.value,
            ApplicationStatus.under_review.value,
            ApplicationStatus.approved.value,
        }

        compliance_flags: list[str] = []
        if missing_docs:
            compliance_flags.append("missing_required_documents")
        if verified_count == 0:
            compliance_flags.append("no_verified_documents")
        if not status_ok:
            compliance_flags.append("status_not_eligible_for_underwriting")

        compliant = len(compliance_flags) == 0

        return {
            **state,
            "compliance_assessment": {
                "compliant": compliant,
                "required_documents": sorted(required_docs),
                "missing_documents": missing_docs,
                "verified_documents": verified_count,
                "flags": compliance_flags,
            },
            "route_trace": [*state.get("route_trace", []), "compliance_checker"],
        }


def _decision_maker_node(state: LoanEvalState) -> LoanEvalState:
    with tracer.start_as_current_span("agent.decision_maker.activate"):
        risk = state.get("risk_assessment", {})
        compliance = state.get("compliance_assessment", {})

        risk_level = str(risk.get("risk_level", "high"))
        compliant = bool(compliance.get("compliant", False))
        flags = compliance.get("flags", [])

        if "status_not_eligible_for_underwriting" in flags:
            recommendation = "reject"
        elif compliant and risk_level == "low":
            recommendation = "approve"
        elif compliant and risk_level == "medium":
            recommendation = "manual_review"
        elif (not compliant) and risk_level == "low":
            recommendation = "manual_review"
        else:
            recommendation = "reject"

        reasoning = []
        reasoning.extend(risk.get("reasoning", []))
        if flags:
            reasoning.append(f"Compliance flags: {', '.join(flags)}")

        return {
            **state,
            "decision": {
                "recommendation": recommendation,
                "confidence": "high" if recommendation in {"approve", "reject"} else "medium",
                "reasoning": reasoning,
            },
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "route_trace": [*state.get("route_trace", []), "decision_maker"],
        }


def _supervisor_node(state: LoanEvalState) -> LoanEvalState:
    with tracer.start_as_current_span("supervisor.route"):
        route: RouteName
        if not state.get("app_snapshot"):
            route = "data_collector"
        elif not state.get("risk_assessment"):
            route = "risk_assessor"
        elif not state.get("compliance_assessment"):
            route = "compliance_checker"
        elif not state.get("decision"):
            route = "decision_maker"
        else:
            route = "END"

        return {**state, "route": route}


def _route_selector(state: LoanEvalState) -> RouteName:
    return state.get("route", "END")  # type: ignore[return-value]


def build_phase5_graph(db: Session):
    graph = StateGraph(LoanEvalState)
    graph.add_node("supervisor", _supervisor_node)
    graph.add_node("data_collector", _build_data_collector_node(db))
    graph.add_node("risk_assessor", _risk_assessor_node)
    graph.add_node("compliance_checker", _compliance_checker_node)
    graph.add_node("decision_maker", _decision_maker_node)

    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges(
        "supervisor",
        _route_selector,
        {
            "data_collector": "data_collector",
            "risk_assessor": "risk_assessor",
            "compliance_checker": "compliance_checker",
            "decision_maker": "decision_maker",
            "END": END,
        },
    )
    graph.add_edge("data_collector", "supervisor")
    graph.add_edge("risk_assessor", "supervisor")
    graph.add_edge("compliance_checker", "supervisor")
    graph.add_edge("decision_maker", "supervisor")

    return graph.compile()


def _to_report_payload(state: LoanEvalState) -> dict[str, Any]:
    snapshot = dict(state.get("app_snapshot", {}))
    if snapshot.get("error"):
        raise HTTPException(status_code=404, detail=snapshot["error"])

    return {
        "application_id": state["application_id"],
        "generated_at": state.get("generated_at", datetime.now(timezone.utc).isoformat()),
        "app_snapshot": snapshot,
        "risk_assessment": state.get("risk_assessment", {}),
        "compliance_assessment": state.get("compliance_assessment", {}),
        "decision": state.get("decision", {}),
        "route_trace": state.get("route_trace", []),
    }


def run_phase5_evaluation(application_id: int, db: Session) -> dict[str, Any]:
    with tracer.start_as_current_span("graph.execute"):
        app_exists = db.query(LoanApplication.id).filter(LoanApplication.id == application_id).first()
        if not app_exists:
            raise HTTPException(status_code=404, detail=f"Application {application_id} not found")

        graph = build_phase5_graph(db)
        final_state: LoanEvalState = graph.invoke({
            "application_id": application_id,
            "route_trace": [],
        })
        payload = _to_report_payload(final_state)

    with _REPORT_CACHE_LOCK:
        _REPORT_CACHE[application_id] = payload

    logger.info(
        "phase5_evaluation_completed",
        application_id=application_id,
        recommendation=payload.get("decision", {}).get("recommendation"),
        risk_level=payload.get("risk_assessment", {}).get("risk_level"),
        poc_id="POC-01",
        phase=5,
    )
    return payload


def get_phase5_report(application_id: int, db: Session) -> dict[str, Any]:
    with _REPORT_CACHE_LOCK:
        cached = _REPORT_CACHE.get(application_id)

    if cached:
        return cached
    return run_phase5_evaluation(application_id, db)
