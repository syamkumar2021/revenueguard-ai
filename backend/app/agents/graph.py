from langgraph.graph import END, START, StateGraph

from app.agents.nodes.billing_agent import billing_agent
from app.agents.nodes.contract_agent import contract_agent
from app.agents.nodes.erp_agent import erp_agent
from app.agents.nodes.evidence_agent import evidence_agent
from app.agents.nodes.impact_agent import impact_agent
from app.agents.nodes.recovery_agent import recovery_agent
from app.agents.nodes.root_cause_agent import root_cause_agent
from app.agents.state import InvestigationState


def build_investigation_graph():
    graph = StateGraph(InvestigationState)
    graph.add_node("contract_agent", contract_agent)
    graph.add_node("billing_agent", billing_agent)
    graph.add_node("erp_agent", erp_agent)
    graph.add_node("evidence_agent", evidence_agent)
    graph.add_node("root_cause_agent", root_cause_agent)
    graph.add_node("impact_agent", impact_agent)
    graph.add_node("recovery_agent", recovery_agent)

    graph.add_edge(START, "contract_agent")
    graph.add_edge("contract_agent", "billing_agent")
    graph.add_edge("billing_agent", "erp_agent")
    graph.add_edge("erp_agent", "evidence_agent")
    graph.add_edge("evidence_agent", "root_cause_agent")
    graph.add_edge("root_cause_agent", "impact_agent")
    graph.add_edge("impact_agent", "recovery_agent")
    graph.add_edge("recovery_agent", END)
    return graph.compile()


investigation_graph = build_investigation_graph()