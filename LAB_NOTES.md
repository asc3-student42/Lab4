## LabFiles/data-extraction-agent-with-validated-output
## Data Extraction Agent with Validated Output
## Lab 4


-----------
### 4.6. Getting Started
Set Up Your Environment
Navigate to the lab files directory:

cd LabFiles/data-extraction-agent-with-validated-output
Install Dependencies with UV
Sync the project dependencies:

## uv sync
Validation Checkpoint: You should see messages indicating successful installation of all packages with no errors.

Configure API Credentials
Create a .env file from the example:

cp .env.example .env
Edit .env and add your OpenAI API key:

OPENAI_API_KEY=your_api_key_here
AI_MODEL=openai:gpt-5.4-mini

---------------
## Review the Starter Files
Your lab directory contains several starter files. Open and read each one so you know what’s already available:

models.py — Pydantic schemas for invoice data (LineItem, InvoiceData, InvoiceDataWithConfidence, PartialInvoiceData). All four classes are defined for you.

sample_invoices.py — Five test invoice strings (INVOICE_1, INVOICE_2, INVOICE_3, NOISY_INVOICE, PROBLEMATIC_INVOICE).

invoice_extractor.py — Core Lab scaffolding: an agent configured with a confidence-scoring system prompt, an extract_invoice() helper, and an empty main block marked # YOUR CODE HERE.

challenge1.py — Challenge 1 scaffolding: an agent configured to handle noisy input, an extract_invoice() helper, and an empty main.

challenge2.py — Challenge 2 scaffolding: a main_agent, a robust_extract() function whose body is marked # YOUR CODE HERE, and an empty main.



-------------------
## 4.7. Core Lab: Exercise the Extraction Agent
All of your Core Lab work happens inside the if name == 'main': block of invoice_extractor.py. The schemas and the agent are already provided; your job is to exercise them against the sample invoices. The Core Lab agent uses the InvoiceDataWithConfidence schema from models.py — it extends InvoiceData with vendor_confidence and amount_confidence floats (0.0–1.0) and a needs_review() method that flags extractions with either confidence below 0.7 or a missing invoice number. Use the provided extract_invoice(invoice_text) helper rather than calling the agent directly.

## Build the Invoice List
In the if name == 'main': block, build a list of (label, invoice_text) pairs covering INVOICE_1, INVOICE_2, and INVOICE_3. Use short, human-readable labels (for example, "ABC Office Supplies", "ACME Catering", "Informal Email").

## Loop and Print Headers
Iterate the list. For each pair, print a header line with the label so the output sections are clearly separated.

Call extract_invoice() Safely
Inside the loop, call extract_invoice(invoice_text) inside a try/except block so a single bad extraction doesn’t abort the whole run. On failure, print the exception.

## Print the Extracted Fields
On success, print each of the following on its own line:

vendor_name together with vendor_confidence (formatted to two decimal places)

total_amount together with amount_confidence (format the amount as currency)

invoice_number (fall back to 'N/A' when missing)

invoice_date (fall back to 'N/A' when missing)

The boolean result of extracted.needs_review()

## Run and Verify
Run the extractor:

## uv run invoice_extractor.py

## Validation Checkpoint:

All three invoices extract without raising an exception.

INVOICE_1 (ABC Office Supplies) and INVOICE_2 (ACME Catering) extract with high confidence scores and report Needs Review: False.

INVOICE_3 (the informal email) has lower confidence scores — vendor is inferred and there is no invoice number — and reports Needs Review: True.

------------

API key Loaded: sk-p...cOsA
Using model: openai:gpt-5.4-mini
c:\Users\labadmin\Downloads\LabFiles\GAI-2109\LabFiles\data-extraction-agent-with-validated-output\.venv\Lib\site-packages\pydantic_ai\agent\__init__.py:415: PydanticAIDeprecationWarning: In v2.0, 'openai:' will resolve to the OpenAI Responses API by default. Use 'openai-chat:' to keep current Chat Completions behavior, or 'openai-responses:' to opt in early.
  self._model = models.infer_model(model)

=== ABC Office Supplies ===
Vendor: ABC Office Supplies (confidence: 0.99)
Total Amount: $172.80 (confidence: 1.00)
Invoice Number: INV-2024-0315
Invoice Date: 2024-03-15
Needs Review: False

=== ACME Catering ===
Vendor: ACME Catering Services (confidence: 1.00)
Total Amount: $1,188.50 (confidence: 1.00)
Invoice Number: AC-2024-782
Invoice Date: 2024-03-20
Needs Review: False

=== Informal Email ===
Vendor: IT consultant (confidence: 0.50)
Total Amount: $3,500.00 (confidence: 1.00)
Invoice Number: N/A
Invoice Date: N/A
Needs Review: True

---------------------------------------------------

## 4.8. Challenge 1: Handle Input Variations
This challenge is optional — complete it only if you have time remaining after the Core Lab.

Open the provided challenge1.py file. It contains the starter scaffolding:

Imports (including NOISY_INVOICE from sample_invoices)

API-key validation and model selection

An agent already configured with a system prompt that instructs the model to handle OCR errors (0→O, 1→I), typos, inconsistent formatting, and ambiguous dates, while still returning confidence scores

An extract_invoice() helper wrapping agent.run_sync()

An empty if name == 'main': block marked # YOUR CODE HERE

The sample_invoices.py file defines NOISY_INVOICE, which contains OCR-style substitutions such as "1NV01CE N0", "Vend0r: Qu1ckSupply C0rp", and an informal due date ("March 25th 2024").

Goal: Run the noise-tolerant agent against NOISY_INVOICE and confirm it still produces a clean, validated InvoiceDataWithConfidence.

Your Task in main:

Print a header identifying the test run

Wrap the extraction in try/except so failures don’t crash the run

Call extract_invoice(NOISY_INVOICE) and, on success, print vendor name, total, invoice number, and date — each alongside its confidence score where one is available — plus the result of needs_review()

On failure, print the exception

Validation: The agent should normalize "Qu1ckSupply C0rp" to something like "QuickSupply Corp", parse $3,150.00 as the total, and convert the due date into ISO format (YYYY-MM-DD). Confidence scores should remain reasonable given the noisy source.

## Command run: uv run challenge1.py

-----------
-----Using model: openai:gpt-5.4-mini
c:\Users\labadmin\Downloads\LabFiles\GAI-2109\LabFiles\data-extraction-agent-with-validated-output\.venv\Lib\site-packages\pydantic_ai\agent\__init__.py:415: PydanticAIDeprecationWarning: In v2.0, 'openai:' will resolve to the OpenAI Responses API by default. Use 'openai-chat:' to keep current Chat Completions behavior, or 'openai-responses:' to opt in early.
  self._model = models.infer_model(model)
=== Challenge 1: Noisy Invoice Extraction ===
Vendor: QuickSupply Corp (confidence: 0.98)
Total Amount: $3,150.00 (confidence: 1.00)
Invoice Number: 2024-XYZ-789
Invoice Date: 2024-03-25
Needs Review: False


-------------------------------------------


## 4.9. Challenge 2: Implement Fallback Strategies
This challenge is optional — complete it only if you have time remaining after the Core Lab.

Open the provided challenge2.py file. It contains the starter scaffolding:

Imports (including INVOICE_1 and PROBLEMATIC_INVOICE from sample_invoices, plus InvoiceDataWithConfidence and PartialInvoiceData from models)

API-key validation and model selection

A main_agent configured with output_type=InvoiceDataWithConfidence and a full-extraction system prompt

A robust_extract(invoice_text) function whose signature is complete (→ InvoiceDataWithConfidence | PartialInvoiceData) but whose body is marked # YOUR CODE HERE

An empty if name == 'main': block marked # YOUR CODE HERE

The PartialInvoiceData schema (already in models.py) has optional vendor_name and total_amount fields, a required raw_text_snippet string, and an extraction_errors list.

Goal: When the full extraction fails, fall back to a partial extraction that captures whatever can be read and records the problems encountered — no exception should propagate out of robust_extract().

Hint: Build a second Agent locally inside the except branch with output_type=PartialInvoiceData and a short system prompt telling the model to extract what it can and populate extraction_errors.

Your Task inside robust_extract():

Try running main_agent.run_sync() against the invoice text and return its .output

On any exception, log that the full extraction failed (include the error message), then build a fallback Agent with output_type=PartialInvoiceData, run it against the same text, and return its .output

Your Task in main:

Call robust_extract(INVOICE_1) first; you should get an InvoiceDataWithConfidence back. Confirm with isinstance() and print a couple of fields from the result

Then call robust_extract(PROBLEMATIC_INVOICE); you should get a PartialInvoiceData back. Confirm with isinstance() and print whatever fields are available, including extraction_errors and a short raw_text_snippet preview

Validation: The good invoice should return a fully validated InvoiceDataWithConfidence. The problematic invoice should degrade gracefully to PartialInvoiceData with populated extraction_errors — no exception should propagate out of robust_extract().

-------

Using model: openai:gpt-5.4-mini
c:\Users\labadmin\Downloads\LabFiles\GAI-2109\LabFiles\data-extraction-agent-with-validated-output\.venv\Lib\site-packages\pydantic_ai\agent\__init__.py:415: PydanticAIDeprecationWarning: In v2.0, 'openai:' will resolve to the OpenAI Responses API by default. Use 'openai-chat:' to keep current Chat Completions behavior, or 'openai-responses:' to opt in early.
  self._model = models.infer_model(model)
=== Challenge 2: Robust Extraction with Fallback ===

-- Test 1: Valid Invoice --
Returned InvoiceDataWithConfidence: True
Vendor: ABC Office Supplies
Total: $172.80

-- Test 2: Problematic Invoice --
Returned PartialInvoiceData: False
(data-extraction-agent) PS C:\Users\labadmin\Downloads\LabFiles\GAI-2109\LabFiles\data-extraction-agent-with-validated-output> uv run challenge2.py
Using model: openai:gpt-5.4-mini
c:\Users\labadmin\Downloads\LabFiles\GAI-2109\LabFiles\data-extraction-agent-with-validated-output\.venv\Lib\site-packages\pydantic_ai\agent\__init__.py:415: PydanticAIDeprecationWarning: In v2.0, 'openai:' will resolve to the OpenAI Responses API by default. Use 'openai-chat:' to keep current Chat Completions behavior, or 'openai-responses:' to opt in early.
  self._model = models.infer_model(model)
=== Challenge 2: Robust Extraction with Fallback ===

-- Test 1: Valid Invoice --
Returned InvoiceDataWithConfidence: True
Vendor: ABC Office Supplies
Total: $172.80

-- Test 2: Problematic Invoice --
Full extraction failed: Extracted total_amount contradicts explicit negative amount in source
Returned PartialInvoiceData: True
Vendor: N/A
Total: $-500.00
Errors: ['vendor_name missing: issuing party not present in the excerpt', 'invoice number missing/unspecified', 'date missing or invalid: placeholder ??/??/????', 'line items not available in excerpt', 'header fields not recoverable from excerpt']
Raw Snippet Preview: Subject: returned-shipment credit memo

This document references a credit/refund of -$500 against an
unspecified invoice...



-----------------

### 4.10. Next Steps
Explore Further:

Build extraction agents for other document types (receipts, contracts, resumes)

Implement batch processing for multiple documents

Add post-processing rules for business-specific logic

Create a review queue UI for low-confidence extractions

## uv run challenge3.py
---------------

Using model: openai:gpt-5.4-mini
c:\Users\labadmin\Downloads\LabFiles\GAI-2109\LabFiles\data-extraction-agent-with-validated-output\.venv\Lib\site-packages\pydantic_ai\agent\__init__.py:415: PydanticAIDeprecationWarning: In v2.0, 'openai:' will resolve to the OpenAI Responses API by default. Use 'openai-chat:' to keep current Chat Completions behavior, or 'openai-responses:' to opt in early.
  self._model = models.infer_model(model)

=== Batch Summary ===
- receipt-001 [receipt] status=full, review=False, score=0.99, time=1242ms
- contract-001 [contract] status=full, review=False, score=1.00, time=715ms
- resume-001 [resume] status=full, review=False, score=0.98, time=841ms

=== Review Queue UI (Terminal) ===
No low-confidence or flagged documents to review.



