import os
import re
from pydantic_ai import Agent
from dotenv import load_dotenv
from models import InvoiceDataWithConfidence, PartialInvoiceData
from sample_invoices import INVOICE_1, PROBLEMATIC_INVOICE

load_dotenv()

# Verify API key is loaded
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError(
        "OPENAI_API_KEY not found in environment variables. "
        "Make sure .env file exists in the same directory as this script."
    )

# Get model from environment variable
model = os.getenv("AI_MODEL", "openai:gpt-5.4-mini")
print(f"Using model: {model}")

# Main extraction agent
main_agent = Agent(
    model,
    output_type=InvoiceDataWithConfidence,
    system_prompt="""You are an expert invoice data extraction system.
    
    Extract structured information from invoice text, including:
    - Vendor name and invoice number
    - Invoice date in YYYY-MM-DD format
    - Totals and tax information
    - Payment terms
    
    Additionally, provide confidence scores (0.0-1.0) for your extractions.
    If information is unclear or missing, use null for optional fields.""",
)


def robust_extract(invoice_text: str) -> InvoiceDataWithConfidence | PartialInvoiceData:
    """Extract with fallback to partial data."""
    try:
        result = main_agent.run_sync(f"Extract invoice data from this text:\n\n{invoice_text}")
        extracted = result.output

        # If the source explicitly shows a negative amount, a positive total is likely
        # an overcorrection/inference and should be treated as a failed full extraction.
        if re.search(r"-\s*\$\s*\d", invoice_text) and extracted.total_amount > 0:
            raise ValueError(
                "Extracted total_amount contradicts explicit negative amount in source"
            )

        return extracted
    except Exception as exc:
        print(f"Full extraction failed: {exc}")

        fallback_agent = Agent(
            model,
            output_type=PartialInvoiceData,
            system_prompt=(
                "Extract whatever invoice data is available. "
                "Populate extraction_errors with missing, ambiguous, or invalid fields."
            ),
        )
        fallback_result = fallback_agent.run_sync(
            f"Extract partial invoice data from this text:\n\n{invoice_text}"
        )
        return fallback_result.output


if __name__ == "__main__":
    print("=== Challenge 2: Robust Extraction with Fallback ===")

    print("\n-- Test 1: Valid Invoice --")
    good_result = robust_extract(INVOICE_1)
    print(
        f"Returned InvoiceDataWithConfidence: "
        f"{isinstance(good_result, InvoiceDataWithConfidence)}"
    )
    if isinstance(good_result, InvoiceDataWithConfidence):
        print(f"Vendor: {good_result.vendor_name}")
        print(f"Total: ${good_result.total_amount:,.2f}")

    print("\n-- Test 2: Problematic Invoice --")
    fallback_result = robust_extract(PROBLEMATIC_INVOICE)
    print(
        f"Returned PartialInvoiceData: "
        f"{isinstance(fallback_result, PartialInvoiceData)}"
    )
    if isinstance(fallback_result, PartialInvoiceData):
        print(f"Vendor: {fallback_result.vendor_name or 'N/A'}")
        amount_display = (
            f"${fallback_result.total_amount:,.2f}"
            if fallback_result.total_amount is not None
            else "N/A"
        )
        print(f"Total: {amount_display}")
        print(f"Errors: {fallback_result.extraction_errors}")
        print(f"Raw Snippet Preview: {fallback_result.raw_text_snippet[:120]}...")
