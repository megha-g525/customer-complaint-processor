from typing import Literal
from pydantic import BaseModel, Field


class ExtractedComplaintData(BaseModel):
    customer_name: str = Field(description="Full name of the customer, or 'Not provided'")
    email: str = Field(description="Customer email address, or 'Not provided'")
    phone_number: str = Field(description="Customer phone number, or 'Not provided'")
    complaint_category: Literal[
        "Billing & Payments",
        "Product Defect",
        "Service Delivery",
        "Technical Support",
        "Account & Access",
        "General Inquiry / Other",
    ] = Field(description="Primary category of the issue")
    issue_description: str = Field(description="Factual summary of the issue described")
    resolution_provided: str = Field(description="Resolution already given, or 'None'")
    complaint: Literal["Yes", "No"] = Field(description="'Yes' if complaint, else 'No'")
    escalation_required: Literal["Yes", "No"] = Field(description="'Yes' if escalation needed, else 'No'")
    supporting_document_available: Literal["Yes", "No"] = Field(description="'Yes' if attachments/proofs mentioned, else 'No'")
    overall_case_status: Literal[
        "Open - Pending Action",
        "Escalated",
        "In Progress",
        "Resolved",
    ] = Field(description="Current lifecycle status of the case")