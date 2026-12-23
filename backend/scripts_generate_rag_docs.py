"""
Generate realistic Contract-to-Cash documents for RevenueGuard RAG.

Usage:
    python scripts_generate_rag_docs.py
"""

from pathlib import Path

OUTPUT = Path(__file__).resolve().parent / "sample_docs"
OUTPUT.mkdir(exist_ok=True)


ACME_CONTRACT = """MASTER SERVICES AGREEMENT
Contract Number: CNT-2026-0012
Customer: Acme Corp
Effective Date: 1 July 2025
Term: Three (3) years ending 30 June 2028

1. SERVICES
Provider shall supply the Enterprise Control Platform as a subscription service.

2. FEES
The Base Annual Subscription Fee is One Million United States Dollars (USD 1,000,000),
invoiced annually in advance.

3. PRICE ESCALATION
The annual subscription fee shall increase by five percent (5%) beginning 1 July 2026
and on each anniversary thereafter during the Term. The escalated fee for the period
1 July 2026 through 30 June 2027 is therefore USD 1,050,000.

4. DISCOUNTS
No discount greater than zero percent (0%) is authorized unless documented in a
signed amendment. Temporary promotional discounts expire automatically.

5. USAGE
If usage-based add-ons are consumed, they shall be billed in the same period they
are delivered. Unbilled usage is a billing defect, not a waiver.

6. INVOICING
Invoices must apply the then-current contracted rate, including any escalation then
in effect. Billing configuration must be updated on the escalation effective date.

7. GOVERNING COMMERCIAL INTENT
Failure by the billing system to apply an escalation does not amend this Agreement.
"""

ACME_AMENDMENT = """AMENDMENT 01 TO MASTER SERVICES AGREEMENT CNT-2026-0012
Customer: Acme Corp
Amendment Date: 15 June 2026

The parties confirm that the five percent (5%) annual escalation in Section 3 remains
in full force. Billing operations must update the rate card from USD 1,000,000 to
USD 1,050,000 effective 1 July 2026.

No other commercial terms are changed by this Amendment.
"""

GLOBEX_CONTRACT = """ENTERPRISE SUPPLY AND USAGE AGREEMENT
Contract Number: CNT-2026-0045
Customer: Globex Industries
Effective Date: 1 January 2026

1. UNIT PRICE
Each delivered unit shall be billed at USD 10.00.

2. MEASUREMENT
Usage recorded in the ERP is the system of record for delivered quantity.

3. BILLING RULE
All delivered units in a calendar quarter must be invoiced in that quarter.
Partial billing of delivered quantity is not permitted without a written credit memo.

Example: 10,000 units delivered in Q1 2026 creates an expected invoice of USD 100,000.
If only 8,000 units are invoiced, 2,000 units remain unbilled leakage.
"""

INITECH_CONTRACT = """SOFTWARE SUBSCRIPTION AGREEMENT
Contract Number: CNT-2026-0078
Customer: Initech Solutions
Effective Date: 1 February 2026

1. LIST PRICE
The authorized monthly subscription value after approved commercial terms is USD 90,000.

2. AUTHORIZED DISCOUNT
Customer is entitled to a maximum discount of ten percent (10%) from list.
No representative may apply a discount greater than ten percent (10%).

3. UNAUTHORIZED DISCOUNT
A twenty percent (20%) discount is not authorized. If billing applies 20%,
the difference versus the authorized 10% net price is recoverable leakage.
"""

BILLING_POLICY = """REVENUEGUARD INTERNAL BILLING CONTROL POLICY
Owner: Finance Operations
Effective: 1 January 2026

1. Rate cards must match the signed contract and all effective amendments.
2. Escalations are applied on the effective date, not on the next renewal conversation.
3. Discount ceilings in the contract are hard stops in the billing system.
4. Usage from ERP must be reconciled to invoices before period close.
5. Any variance greater than USD 5,000 requires investigation and human approval
   before an adjustment is posted.
"""

USAGE_CSV = """contract_number,customer,period,units_delivered,units_billed,unit_price,expected_amount,actual_amount,notes
CNT-2026-0012,Acme Corp,2026-07 to 2027-06,1,1,1050000,1050000,1000000,Escalation not applied
CNT-2026-0045,Globex Industries,2026-Q1,10000,8000,10,100000,80000,2000 units unbilled
CNT-2026-0078,Initech Solutions,2026-02,1,1,90000,90000,80000,Unauthorized extra discount
"""

CLAUSE_JSON = """
{
  "contracts": [
    {
      "contract_number": "CNT-2026-0012",
      "customer": "Acme Corp",
      "clauses": [
        {"type": "base_price", "value": "1000000", "effective_from": "2025-07-01"},
        {"type": "escalation", "value": "5", "effective_from": "2026-07-01"}
      ]
    }
  ]
}
""".strip()


def write_txt(name: str, content: str) -> None:
    path = OUTPUT / name
    path.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def write_docx(name: str, content: str) -> None:
    try:
        from docx import Document
    except ImportError:
        write_txt(name.replace(".docx", ".txt"), content)
        return
    document = Document()
    for line in content.strip().splitlines():
        document.add_paragraph(line)
    path = OUTPUT / name
    document.save(path)
    print(f"Wrote {path}")


def write_xlsx(name: str) -> None:
    try:
        from openpyxl import Workbook
    except ImportError:
        write_txt(name.replace(".xlsx", ".csv"), USAGE_CSV)
        return
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "usage_reconciliation"
    for row in USAGE_CSV.strip().splitlines():
        sheet.append(row.split(","))
    path = OUTPUT / name
    workbook.save(path)
    print(f"Wrote {path}")


def main() -> None:
    write_txt("CNT-2026-0012-acme-msa.txt", ACME_CONTRACT)
    write_txt("CNT-2026-0012-acme-amendment-01.txt", ACME_AMENDMENT)
    write_txt("CNT-2026-0045-globex-usage-agreement.txt", GLOBEX_CONTRACT)
    write_txt("CNT-2026-0078-initech-subscription.txt", INITECH_CONTRACT)
    write_txt("billing-control-policy.txt", BILLING_POLICY)
    write_txt("usage-reconciliation.csv", USAGE_CSV)
    write_txt("clause-register.json", CLAUSE_JSON)
    write_docx("CNT-2026-0012-acme-msa.docx", ACME_CONTRACT)
    write_xlsx("usage-reconciliation.xlsx")
    print(f"Documents ready in {OUTPUT}")


if __name__ == "__main__":
    main()