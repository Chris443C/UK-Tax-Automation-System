"""Core Pydantic models for the UK Tax Automation System.

Recommended save path in your repo:
    src/uk_accounting/models/models.py
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, ConfigDict


Direction = Literal["inflow", "outflow", "neutral"]
TransactionStatus = Literal["active", "reversed", "duplicate", "ignored"]
SourceType = Literal["file_import", "email_attachment", "manual_upload", "api_sync"]
DocumentClass = Literal[
    "purchase_invoice",
    "sales_invoice",
    "receipt",
    "statement",
    "hmrc_notice",
    "payroll_record",
    "correspondence",
    "unknown",
]
DocumentStatus = Literal["active", "archived", "ignored"]
MatchType = Literal["one_to_one", "one_to_many", "many_to_one", "suggested_only"]
MatchStatus = Literal["matched", "suggested", "rejected", "unresolved"]
CategorySource = Literal["override", "counterparty_rule", "keyword_rule", "heuristic", "ai_suggestion", "manual_review"]
TaxTreatment = Literal[
    "allowable_business_expense",
    "disallowable",
    "capital",
    "sales_income",
    "director_loan",
    "dividend",
    "payroll",
    "tax_payment",
    "unknown",
]
EvidenceStatus = Literal["sufficient", "partial", "missing", "not_required"]
ReviewStatus = Literal["not_required", "required", "completed"]
VatTreatment = Literal[
    "standard_input",
    "standard_output",
    "zero_rated",
    "exempt",
    "outside_scope",
    "reverse_charge_services",
    "reverse_charge_goods",
    "no_vat_evidence",
    "mixed_review",
]
DividendStatus = Literal["draft", "recorded", "paid", "cancelled"]
ReviewEntityType = Literal["transaction", "document", "match", "vat_entry", "director_loan", "filing", "system"]
Severity = Literal["low", "medium", "high", "critical"]
ReviewCaseStatus = Literal["open", "in_progress", "resolved", "dismissed"]
ObligationType = Literal[
    "vat_return",
    "corporation_tax_payment",
    "corporation_tax_return",
    "companies_house_accounts",
    "fps",
    "eps",
    "confirmation_statement",
]
ObligationStatus = Literal["open", "due_soon", "submitted", "paid", "overdue", "cancelled"]
ExportRunStatus = Literal["started", "completed", "failed"]


class BaseSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class EntityProfile(BaseSchema):
    legal_name: str
    trading_name: Optional[str] = None
    company_number: Optional[str] = None
    utr: Optional[str] = None
    vat_number: Optional[str] = None
    country: str = "UK"
    base_currency: str = "GBP"
    incorporation_date: Optional[str] = None
    accounting_reference_date: Optional[str] = None
    entity_type: str = "private_limited_company"
    vat_registered: bool = False
    payroll_enabled: bool = False
    companies_house_filing_required: bool = True
    corporation_tax_required: bool = True


class Counterparty(BaseSchema):
    counterparty_id: str
    display_name: str
    type: str
    aliases_json: Optional[str] = None
    default_category: Optional[str] = None
    default_vat_treatment: Optional[str] = None
    evidence_required: Optional[str] = None
    auto_match_enabled: bool = True
    notes: Optional[str] = None


class RawTransaction(BaseSchema):
    raw_transaction_id: str
    source_system: str
    source_file: str
    source_hash: Optional[str] = None
    imported_at: Optional[str] = None
    record_index: Optional[int] = None
    raw_payload_json: str


class NormalizedTransaction(BaseSchema):
    transaction_id: str
    raw_transaction_id: Optional[str] = None
    source_account_id: str
    source_account_type: Optional[str] = None
    booking_date: str
    value_date: Optional[str] = None
    amount: float
    currency: str
    direction: Direction
    counterparty_name: Optional[str] = None
    reference: Optional[str] = None
    description: Optional[str] = None
    balance_after: Optional[float] = None
    import_fingerprint: Optional[str] = None
    period_key: Optional[str] = None
    status: TransactionStatus = "active"


class Document(BaseSchema):
    document_id: str
    source_path: str
    source_hash: Optional[str] = None
    source_type: SourceType
    original_filename: Optional[str] = None
    media_type: Optional[str] = None
    imported_at: Optional[str] = None
    document_class: DocumentClass = "unknown"
    language: Optional[str] = None
    page_count: Optional[int] = None
    ocr_required: bool = False
    status: DocumentStatus = "active"


class DocumentExtraction(BaseSchema):
    extraction_id: str
    document_id: str
    extractor_version: Optional[str] = None
    extracted_at: Optional[str] = None
    supplier_name: Optional[str] = None
    customer_name: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    tax_point_date: Optional[str] = None
    due_date: Optional[str] = None
    net_amount: Optional[float] = None
    vat_amount: Optional[float] = None
    gross_amount: Optional[float] = None
    currency: Optional[str] = None
    vat_number: Optional[str] = None
    vat_rate_detected: Optional[float] = None
    confidence_overall: Optional[float] = Field(default=None, ge=0, le=1)
    confidence_fields_json: Optional[str] = None
    extracted_text_path: Optional[str] = None
    review_required: bool = False


class MatchResult(BaseSchema):
    match_id: str
    transaction_id: str
    document_id: str
    match_type: MatchType
    confidence: float = Field(ge=0, le=1)
    status: MatchStatus
    reason_codes_json: Optional[str] = None
    matched_at: Optional[str] = None
    review_required: bool = False
    manual_override: bool = False


class LedgerEntry(BaseSchema):
    ledger_entry_id: str
    transaction_id: str
    document_id: Optional[str] = None
    category: str
    category_source: CategorySource
    tax_treatment: TaxTreatment
    vat_treatment: Optional[str] = None
    evidence_status: EvidenceStatus
    review_status: ReviewStatus
    disallowable_flag: bool = False
    capital_asset_flag: bool = False
    payroll_flag: bool = False
    director_loan_flag: bool = False


class VatEntry(BaseSchema):
    vat_entry_id: str
    ledger_entry_id: str
    vat_period_key: str
    vat_treatment: VatTreatment
    vat_code: Optional[str] = None
    net_amount: Optional[float] = None
    vat_amount: Optional[float] = None
    gross_amount: Optional[float] = None
    recoverable_flag: bool = False
    reverse_charge_flag: bool = False
    box_mapping_json: Optional[str] = None
    review_required: bool = False


class DirectorLoanEntry(BaseSchema):
    director_loan_entry_id: str
    transaction_id: str
    director_name: str
    movement_type: str
    amount: float
    currency: str = "GBP"
    effective_date: str
    notes: Optional[str] = None
    review_required: bool = False


class DividendEntry(BaseSchema):
    dividend_entry_id: str
    declaration_date: str
    payment_date: Optional[str] = None
    shareholder_name: str
    amount: float
    currency: str = "GBP"
    supporting_document_id: Optional[str] = None
    status: DividendStatus


class ReviewCase(BaseSchema):
    review_case_id: str
    entity_type: ReviewEntityType
    entity_id: str
    severity: Severity
    issue_type: str
    title: str
    description: Optional[str] = None
    suggested_action: Optional[str] = None
    created_at: Optional[str] = None
    status: ReviewCaseStatus
    owner: Optional[str] = None
    resolution_notes: Optional[str] = None
    resolved_at: Optional[str] = None


class FilingObligation(BaseSchema):
    obligation_id: str
    obligation_type: ObligationType
    period_key: Optional[str] = None
    due_date: str
    status: ObligationStatus
    source: Optional[str] = None
    submitted_at: Optional[str] = None
    reference: Optional[str] = None


class Signal(BaseSchema):
    signal_id: str
    created_at: Optional[str] = None
    severity: Severity
    signal_type: str
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    message: str
    run_id: Optional[str] = None


class OverrideLog(BaseSchema):
    override_id: str
    entity_type: str
    entity_id: str
    field_name: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    changed_by: str
    reason: Optional[str] = None
    changed_at: Optional[str] = None


class ExportRun(BaseSchema):
    export_run_id: str
    export_type: str
    period_key: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    status: ExportRunStatus
    output_paths_json: Optional[str] = None
    warnings_count: int = 0
