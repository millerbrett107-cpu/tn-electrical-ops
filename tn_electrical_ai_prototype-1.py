#!/usr/bin/env python3
"""
Tennessee Electrical Contracting AI Tools - Streamlit App
Supervisor AI + Bidding Tool + Compliance Tool

Designed for use by a licensed electrician who will review all outputs.
Default code: 2017 NEC with Tennessee state amendments.
Local AHJ override supported.
"""

import streamlit as st
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime
import json

# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass
class Job:
    job_id: str
    description: str
    location: str  # e.g., "Nashville", "Knoxville", "Rural TN"
    occupancy: str  # residential, commercial, etc.
    estimated_value: float
    scope_items: List[str]
    ahj_code_override: Optional[str] = None  # e.g., "2023" if local AHJ uses newer

@dataclass
class MaterialItem:
    description: str
    quantity: float
    unit: str
    unit_cost: float
    code_reference: str
    notes: str = ""

@dataclass
class ComplianceResult:
    item: str
    status: str  # PASS, FAIL, REVIEW
    reference: str
    message: str

@dataclass
class BidPackage:
    job: Job
    materials: List[MaterialItem]
    compliance: List[ComplianceResult]
    labor_hours: float
    material_total: float
    labor_total: float
    overhead: float
    profit: float
    grand_total: float
    generated_at: str
    review_required: bool = True

# ---------------------------------------------------------------------------
# Compliance Tool (Tennessee-aware)
# ---------------------------------------------------------------------------

class ComplianceTool:
    """Validates proposed materials/methods against 2017 NEC + TN amendments.
    Does not reproduce full copyrighted code text — only references and summaries.
    """

    def __init__(self):
        # Simplified rule knowledge base (extend with more rules as needed)
        self.rules = {
            "service_upgrade_200A": {
                "reference": "NEC 2017 Art. 230, Table 310.15(B)(16); TN amendments",
                "checks": [
                    "Conductor size appropriate for 200A",
                    "Grounding electrode system present",
                    "Main breaker properly sized"
                ]
            },
            "gfci_required": {
                "reference": "NEC 2017 210.8",
                "checks": ["GFCI protection in required locations"]
            },
            "afci_optional_tn": {
                "reference": "TN amendment to 2017 NEC — certain AFCI locations optional",
                "checks": ["AFCI optional in bathrooms, laundry, garages, unfinished basements, refrigeration circuits"]
            }
        }

    def check_materials(self, materials: List[MaterialItem], job: Job) -> List[ComplianceResult]:
        results = []
        code_edition = job.ahj_code_override or "2017 NEC (TN statewide)"

        results.append(ComplianceResult(
            item="Code Edition",
            status="INFO",
            reference="Tenn. Comp. R. & Regs. 0780-02-01-.02",
            message=f"Applicable code set to: {code_edition}. Local AHJ has final authority."
        ))

        for mat in materials:
            # Example checks
            if "copper conductor" in mat.description.lower() or "wire" in mat.description.lower():
                results.append(ComplianceResult(
                    item=mat.description,
                    status="REVIEW",
                    reference="NEC 2017 Table 310.15(B)(16)",
                    message="Verify ampacity and temperature rating match load and installation method."
                ))
            elif "gfci" in mat.description.lower():
                results.append(ComplianceResult(
                    item=mat.description,
                    status="PASS",
                    reference="NEC 2017 210.8",
                    message="GFCI protection selected for required locations."
                ))
            elif "breaker" in mat.description.lower() or "panel" in mat.description.lower():
                results.append(ComplianceResult(
                    item=mat.description,
                    status="REVIEW",
                    reference="NEC 2017 Art. 230 / 408",
                    message="Confirm service equipment rating, fault current, and working clearances."
                ))
            else:
                results.append(ComplianceResult(
                    item=mat.description,
                    status="REVIEW",
                    reference="General NEC 2017",
                    message="Standard review recommended for this item."
                ))

        # TN-specific note
        results.append(ComplianceResult(
            item="Tennessee Amendments",
            status="INFO",
            reference="Tenn. Comp. R. & Regs. 0780-02-01-.02",
            message="110.24 Available Fault Current is optional. Certain AFCI locations are optional."
        ))

        return results

# ---------------------------------------------------------------------------
# Bidding Tool
# ---------------------------------------------------------------------------

class BiddingTool:
    """Generates material list and cost estimate. Prices are placeholders — update with real data."""

    def __init__(self):
        # Placeholder unit costs (replace with your supplier pricing)
        self.unit_costs = {
            "200A panel": 450.00,
            "200A main breaker": 85.00,
            "#2/0 copper conductor (ft)": 3.50,
            "ground rod": 25.00,
            "GFCI breaker 20A": 45.00,
            "standard 20A breaker": 12.00,
            "outlet box": 2.50,
            "device (receptacle/switch)": 3.00,
        }
        self.labor_rate = 85.00  # $/hour placeholder

    def generate_materials(self, job: Job) -> List[MaterialItem]:
        materials = []
        # Simple logic based on scope keywords — expand significantly for real use
        scope_text = " ".join(job.scope_items).lower()

        if "service" in scope_text or "panel" in scope_text or "upgrade" in scope_text:
            materials.append(MaterialItem("200A Panel", 1, "ea", self.unit_costs["200A panel"], "NEC 2017 Art. 230"))
            materials.append(MaterialItem("200A Main Breaker", 1, "ea", self.unit_costs["200A main breaker"], "NEC 2017 Art. 230"))
            materials.append(MaterialItem("#2/0 Copper Conductor", 50, "ft", self.unit_costs["#2/0 copper conductor (ft)"], "NEC 2017 Table 310.15(B)(16)"))
            materials.append(MaterialItem("Ground Rod", 2, "ea", self.unit_costs["ground rod"], "NEC 2017 250.50"))

        if "gfci" in scope_text or "kitchen" in scope_text or "bath" in scope_text:
            materials.append(MaterialItem("GFCI Breaker 20A", 2, "ea", self.unit_costs["GFCI breaker 20A"], "NEC 2017 210.8"))

        # Default items
        materials.append(MaterialItem("Standard 20A Breaker", 6, "ea", self.unit_costs["standard 20A breaker"], "NEC 2017 Art. 240"))
        materials.append(MaterialItem("Outlet Box", 10, "ea", self.unit_costs["outlet box"], "NEC 2017 Art. 314"))
        materials.append(MaterialItem("Device (receptacle/switch)", 10, "ea", self.unit_costs["device (receptacle/switch)"], "NEC 2017 Art. 406"))

        return materials

    def estimate_labor(self, materials: List[MaterialItem]) -> float:
        # Very rough placeholder: 1 hour per major item + base
        return max(4.0, len(materials) * 0.75)

# ---------------------------------------------------------------------------
# Supervisor AI
# ---------------------------------------------------------------------------

class SupervisorAI:
    """Orchestrates Bidding and Compliance tools. Produces final package for licensed electrician review."""

    def __init__(self):
        self.bidding = BiddingTool()
        self.compliance = ComplianceTool()

    def process_job(self, job: Job) -> BidPackage:
        # Step 1: Generate materials via Bidding Tool
        materials = self.bidding.generate_materials(job)

        # Step 2: Compliance check
        compliance_results = self.compliance.check_materials(materials, job)

        # Step 3: Calculate costs
        material_total = sum(m.quantity * m.unit_cost for m in materials)
        labor_hours = self.bidding.estimate_labor(materials)
        labor_total = labor_hours * self.bidding.labor_rate
        subtotal = material_total + labor_total
        overhead = subtotal * 0.15
        profit = subtotal * 0.20
        grand_total = subtotal + overhead + profit

        package = BidPackage(
            job=job,
            materials=materials,
            compliance=compliance_results,
            labor_hours=labor_hours,
            material_total=material_total,
            labor_total=labor_total,
            overhead=overhead,
            profit=profit,
            grand_total=grand_total,
            generated_at=datetime.now().isoformat(),
            review_required=True
        )
        return package

# ---------------------------------------------------------------------------
# Streamlit UI
# ---------------------------------------------------------------------------

def main():
    st.set_page_config(
        page_title="TN Electrical AI Tools",
        page_icon="⚡",
        layout="wide"
    )

    st.title("⚡ Tennessee Electrical Contracting AI Tools")
    st.markdown("""
    **Prototype** — Supervisor AI + Bidding Tool + Compliance Tool  
    Designed for use by a licensed electrician who will review all outputs.  
    Default code: **2017 NEC with Tennessee state amendments**. Local AHJ override supported.
    """)

    st.info("⚠️ All outputs are drafts for licensed electrician review only.")

    with st.form("job_form"):
        st.subheader("Job Details")
        col1, col2 = st.columns(2)

        with col1:
            job_id = st.text_input("Job ID", value="TN-2026-001")
            description = st.text_area("Description", value="Residential 200A service upgrade with kitchen circuit additions")
            location = st.text_input("Location", value="Nashville, TN")

        with col2:
            occupancy = st.selectbox("Occupancy", ["residential", "commercial", "industrial", "other"], index=0)
            estimated_value = st.number_input("Estimated Value ($)", min_value=0.0, value=8500.0, step=100.0)
            ahj_override = st.text_input("AHJ Code Override (optional)", value="", help="e.g. '2023' if local AHJ uses a newer code. Leave blank for 2017 NEC + TN amendments.")

        scope_text = st.text_area(
            "Scope Items (one per line or comma-separated)",
            value="200A service upgrade\npanel replacement\nkitchen GFCI circuits\ngrounding",
            height=100
        )

        submitted = st.form_submit_button("Generate Bid Package", type="primary")

    if submitted:
        # Parse scope items
        scope_items = []
        for line in scope_text.replace(",", "\n").splitlines():
            item = line.strip()
            if item:
                scope_items.append(item)

        if not scope_items:
            scope_items = ["general electrical work"]

        job = Job(
            job_id=job_id or "UNNAMED",
            description=description or "No description provided",
            location=location or "Tennessee",
            occupancy=occupancy,
            estimated_value=float(estimated_value),
            scope_items=scope_items,
            ahj_code_override=ahj_override.strip() or None
        )

        supervisor = SupervisorAI()
        package = supervisor.process_job(job)

        # Display results
        st.success(f"Bid package generated for Job {package.job.job_id}")
        st.caption(f"Generated: {package.generated_at}")

        # Materials table
        st.subheader("Materials")
        materials_data = []
        for m in package.materials:
            line_total = m.quantity * m.unit_cost
            materials_data.append({
                "Qty": m.quantity,
                "Unit": m.unit,
                "Description": m.description,
                "Unit Cost": f"${m.unit_cost:,.2f}",
                "Line Total": f"${line_total:,.2f}",
                "Code Ref": m.code_reference
            })
        st.dataframe(materials_data, use_container_width=True, hide_index=True)

        # Compliance
        st.subheader("Compliance Check")
        for c in package.compliance:
            if c.status == "PASS":
                st.success(f"**{c.item}** — {c.message}  \n*Ref: {c.reference}*")
            elif c.status == "FAIL":
                st.error(f"**{c.item}** — {c.message}  \n*Ref: {c.reference}*")
            elif c.status == "INFO":
                st.info(f"**{c.item}** — {c.message}  \n*Ref: {c.reference}*")
            else:
                st.warning(f"**{c.item}** — {c.message}  \n*Ref: {c.reference}*")

        # Cost summary
        st.subheader("Cost Summary")
        col_a, col_b, col_c, col_d, col_e = st.columns(5)
        col_a.metric("Materials", f"${package.material_total:,.2f}")
        col_b.metric(f"Labor ({package.labor_hours:.1f} hrs)", f"${package.labor_total:,.2f}")
        col_c.metric("Overhead (15%)", f"${package.overhead:,.2f}")
        col_d.metric("Profit (20%)", f"${package.profit:,.2f}")
        col_e.metric("GRAND TOTAL", f"${package.grand_total:,.2f}")

        st.error("*** DRAFT FOR LICENSED ELECTRICIAN REVIEW ***")

        # Optional JSON download
        package_dict = {
            "job": package.job.__dict__,
            "materials": [m.__dict__ for m in package.materials],
            "compliance": [c.__dict__ for c in package.compliance],
            "labor_hours": package.labor_hours,
            "material_total": package.material_total,
            "labor_total": package.labor_total,
            "overhead": package.overhead,
            "profit": package.profit,
            "grand_total": package.grand_total,
            "generated_at": package.generated_at,
            "review_required": package.review_required
        }
        st.download_button(
            label="Download Bid Package (JSON)",
            data=json.dumps(package_dict, indent=2),
            file_name=f"bid_package_{package.job.job_id}.json",
            mime="application/json"
        )

if __name__ == "__main__":
    main()
