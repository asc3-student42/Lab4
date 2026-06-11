import os
import re
import time
from datetime import date
from typing import Any, Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field, EmailStr, ValidationError
from pydantic_ai import Agent


DocumentType = Literal["receipt", "contract", "resume"]


class ReceiptDataWithConfidence(BaseModel):
    merchant_name: str = Field(..., min_length=1)
    receipt_number: str | None = None
    transaction_date: date | None = None
    total_amount: float = Field(..., gt=0)
    tax_amount: float | None = Field(default=None, ge=0)
    merchant_confidence: float = Field(..., ge=0.0, le=1.0)
    total_confidence: float = Field(..., ge=0.0, le=1.0)

    def needs_review(self) -> bool:
        return (
            self.merchant_confidence < 0.7
            or self.total_confidence < 0.7
            or self.receipt_number is None
        )


class ContractDataWithConfidence(BaseModel):
    party_a: str = Field(..., min_length=1)
    party_b: str = Field(..., min_length=1)
    effective_date: date | None = None
    termination_date: date | None = None
    governing_law: str | None = None
    auto_renewal: bool | None = None
    parties_confidence: float = Field(..., ge=0.0, le=1.0)
    dates_confidence: float = Field(..., ge=0.0, le=1.0)

    def needs_review(self) -> bool:
        return (
            self.parties_confidence < 0.7
            or self.dates_confidence < 0.7
            or self.effective_date is None
        )


class ResumeDataWithConfidence(BaseModel):
    candidate_name: str = Field(..., min_length=1)
    email: EmailStr | None = None
    phone: str | None = None
    years_experience: float | None = Field(default=None, ge=0)
    skills: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    identity_confidence: float = Field(..., ge=0.0, le=1.0)
    skills_confidence: float = Field(..., ge=0.0, le=1.0)

    def needs_review(self) -> bool:
        return (
            self.identity_confidence < 0.7
            or self.skills_confidence < 0.7
            or self.email is None
        )


class PartialDocumentData(BaseModel):
    document_type: DocumentType
    key_fields: dict[str, str | float | None] = Field(default_factory=dict)
    raw_text_snippet: str = Field(..., min_length=1)
    extraction_errors: list[str] = Field(default_factory=list)


class BatchItem(BaseModel):
    document_id: str
    document_type: DocumentType
    document_text: str


class BatchResult(BaseModel):
    document_id: str
    document_type: DocumentType
    status: Literal["full", "partial"]
    needs_review: bool
    confidence_score: float | None = None
    business_rule_flags: list[str] = Field(default_factory=list)
    extraction_errors: list[str] = Field(default_factory=list)
    processing_ms: int
    payload: dict[str, Any]


load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError(
        "OPENAI_API_KEY not found in environment variables. "
        "Make sure .env file exists in the same directory as this script."
    )

model = os.getenv("AI_MODEL", "openai:gpt-5.4-mini")
print(f"Using model: {model}")


receipt_agent = Agent(
    model,
    output_type=ReceiptDataWithConfidence,
    system_prompt=(
        "You extract receipt data into a validated schema. "
        "Normalize OCR noise, parse money values, and dates into YYYY-MM-DD. "
        "Return confidence scores for merchant and total fields."
    ),
)

contract_agent = Agent(
    model,
    output_type=ContractDataWithConfidence,
    system_prompt=(
        "You extract contract metadata into a validated schema. "
        "Identify party names, effective/termination dates, governing law, and auto-renewal. "
        "Return confidence scores for parties and dates."
    ),
)

resume_agent = Agent(
    model,
    output_type=ResumeDataWithConfidence,
    system_prompt=(
        "You extract resume data into a validated schema. "
        "Capture identity and skills information with confidence scores. "
        "Use null for uncertain optional fields."
    ),
)


def _build_partial_agent() -> Agent[None, PartialDocumentData]:
    return Agent(
        model,
        output_type=PartialDocumentData,
        system_prompt=(
            "Extract whatever fields can be trusted from the document. "
            "Populate extraction_errors with missing or ambiguous values. "
            "Keep raw_text_snippet concise and relevant."
        ),
    )


def _agent_for_document_type(document_type: DocumentType) -> Agent[Any, Any]:
    if document_type == "receipt":
        return receipt_agent
    if document_type == "contract":
        return contract_agent
    return resume_agent


def _confidence_for_output(output: Any) -> float | None:
    if isinstance(output, ReceiptDataWithConfidence):
        return (output.merchant_confidence + output.total_confidence) / 2
    if isinstance(output, ContractDataWithConfidence):
        return (output.parties_confidence + output.dates_confidence) / 2
    if isinstance(output, ResumeDataWithConfidence):
        return (output.identity_confidence + output.skills_confidence) / 2
    return None


def _needs_review_for_output(output: Any) -> bool:
    if isinstance(output, (ReceiptDataWithConfidence, ContractDataWithConfidence, ResumeDataWithConfidence)):
        return output.needs_review()
    return True


def apply_business_rules(document_type: DocumentType, output: Any, document_text: str) -> list[str]:
    flags: list[str] = []

    if document_type == "receipt" and isinstance(output, ReceiptDataWithConfidence):
        if output.tax_amount is not None and output.tax_amount > output.total_amount:
            flags.append("tax_amount cannot exceed total_amount")

        if "-$" in document_text and output.total_amount > 0:
            flags.append("source text includes negative amount but extracted total is positive")

    if document_type == "contract" and isinstance(output, ContractDataWithConfidence):
        if (
            output.effective_date is not None
            and output.termination_date is not None
            and output.termination_date < output.effective_date
        ):
            flags.append("termination_date is before effective_date")

        if output.governing_law is None:
            flags.append("governing_law missing")

    if document_type == "resume" and isinstance(output, ResumeDataWithConfidence):
        if output.phone is None:
            flags.append("candidate phone missing")

        if output.years_experience is not None and output.years_experience > 60:
            flags.append("years_experience appears unrealistic")

        if output.email is None and re.search(r"@", document_text):
            flags.append("email appears in source but was not extracted")

    return flags


def robust_extract(item: BatchItem) -> BatchResult:
    start = time.perf_counter()
    agent = _agent_for_document_type(item.document_type)

    try:
        full_result = agent.run_sync(
            f"Extract structured {item.document_type} data from this text:\n\n{item.document_text}"
        )
        output = full_result.output

        business_flags = apply_business_rules(item.document_type, output, item.document_text)
        confidence = _confidence_for_output(output)
        needs_review = _needs_review_for_output(output) or bool(business_flags)

        return BatchResult(
            document_id=item.document_id,
            document_type=item.document_type,
            status="full",
            needs_review=needs_review,
            confidence_score=confidence,
            business_rule_flags=business_flags,
            extraction_errors=[],
            processing_ms=int((time.perf_counter() - start) * 1000),
            payload=output.model_dump(mode="json"),
        )

    except Exception as exc:
        print(f"Full extraction failed for {item.document_id}: {exc}")

        partial_agent = _build_partial_agent()
        fallback = partial_agent.run_sync(
            "Extract partial document data with errors from this text:\n\n"
            f"Document type: {item.document_type}\n\n{item.document_text}"
        )
        partial_output = fallback.output

        extraction_errors = list(partial_output.extraction_errors)
        extraction_errors.insert(0, str(exc))

        return BatchResult(
            document_id=item.document_id,
            document_type=item.document_type,
            status="partial",
            needs_review=True,
            confidence_score=None,
            business_rule_flags=[],
            extraction_errors=extraction_errors,
            processing_ms=int((time.perf_counter() - start) * 1000),
            payload=partial_output.model_dump(mode="json"),
        )


def process_batch(items: list[BatchItem]) -> list[BatchResult]:
    return [robust_extract(item) for item in items]


def build_review_queue(results: list[BatchResult]) -> list[BatchResult]:
    return [result for result in results if result.needs_review]


def print_batch_summary(results: list[BatchResult]) -> None:
    print("\n=== Batch Summary ===")
    for result in results:
        score = f"{result.confidence_score:.2f}" if result.confidence_score is not None else "N/A"
        print(
            f"- {result.document_id} [{result.document_type}] "
            f"status={result.status}, review={result.needs_review}, score={score}, "
            f"time={result.processing_ms}ms"
        )


def run_review_queue_ui(queue: list[BatchResult]) -> None:
    print("\n=== Review Queue UI (Terminal) ===")
    if not queue:
        print("No low-confidence or flagged documents to review.")
        return

    decisions: dict[str, str] = {}

    while True:
        print("\nPending review items:")
        for idx, item in enumerate(queue, start=1):
            score = f"{item.confidence_score:.2f}" if item.confidence_score is not None else "N/A"
            print(
                f"{idx}. {item.document_id} [{item.document_type}] "
                f"status={item.status}, score={score}"
            )
            if item.business_rule_flags:
                print(f"   rules: {item.business_rule_flags}")
            if item.extraction_errors:
                print(f"   errors: {item.extraction_errors[:2]}")

        print("\nCommands: v <n> (view), a <n> (approve), r <n> (reject), q (quit)")
        command = input("> ").strip()

        if command.lower() == "q":
            break

        match = re.match(r"^(v|a|r)\s+(\d+)$", command, re.IGNORECASE)
        if not match:
            print("Invalid command.")
            continue

        action = match.group(1).lower()
        index = int(match.group(2)) - 1

        if index < 0 or index >= len(queue):
            print("Index out of range.")
            continue

        item = queue[index]

        if action == "v":
            print(f"\nDocument: {item.document_id}")
            print(f"Type: {item.document_type}")
            print(f"Status: {item.status}")
            print(f"Payload: {item.payload}")
            print(f"Rule flags: {item.business_rule_flags}")
            print(f"Errors: {item.extraction_errors}")

        if action == "a":
            decisions[item.document_id] = "approved"
            print(f"Approved {item.document_id}")

        if action == "r":
            decisions[item.document_id] = "rejected"
            print(f"Rejected {item.document_id}")

    print("\nReview decisions:")
    if not decisions:
        print("No decisions recorded.")
        return

    for doc_id, decision in decisions.items():
        print(f"- {doc_id}: {decision}")


RECEIPT_SAMPLE = """
Merchant: Corner Coffee
Receipt No: RCPT-8842
Date: 2026-05-29
Subtotal: $14.50
Tax: $1.31
Total: $15.81
Paid with Visa ending in 4477
"""

CONTRACT_SAMPLE = """
Service Agreement
Party A: Northwind Analytics LLC
Party B: Fabrikam Industries Inc.
Effective Date: 2026-01-01
Termination Date: 2026-12-31
Governing Law: New York
Auto Renewal: No
"""

RESUME_SAMPLE = """
Alex Morgan
Email: alex.morgan@example.com
Phone: +1 (555) 999-1020
Experience: 7 years in data engineering and ML operations.
Skills: Python, SQL, Airflow, Azure, Docker
Education: B.S. Computer Science
"""


if __name__ == "__main__":
    batch_items = [
        BatchItem(document_id="receipt-001", document_type="receipt", document_text=RECEIPT_SAMPLE),
        BatchItem(document_id="contract-001", document_type="contract", document_text=CONTRACT_SAMPLE),
        BatchItem(document_id="resume-001", document_type="resume", document_text=RESUME_SAMPLE),
    ]

    try:
        batch_results = process_batch(batch_items)
    except ValidationError as exc:
        print(f"Validation error in batch processing: {exc}")
        raise

    print_batch_summary(batch_results)

    review_queue = build_review_queue(batch_results)
    run_review_queue_ui(review_queue)
