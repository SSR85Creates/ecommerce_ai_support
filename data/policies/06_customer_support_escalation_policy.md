
# ShopEase – Customer Support and Escalation Policy

**Document ID:** SE-POL-006  
**Version:** 1.0  
**Classification:** Fictional Test Policy  
**Status:** Active for Prototype Testing

## 1. Purpose

This policy defines how the ShopEase AI Customer Support System identifies, records and escalates customer complaints that require human intervention.

## 2. Issues Eligible for Escalation

The following issues may require escalation:

- Delayed or missing deliveries.
- Product damage or defects.
- Refund disputes.
- Failed cancellation requests.
- Warranty disputes.
- Incorrect products delivered.
- Payment-related complaints.
- Repeated unresolved customer complaints.
- Issues involving unclear or conflicting policy information.

## 3. Information Required

Where applicable, an escalation record should include:

- Customer ID.
- Customer email.
- Order ID.
- Issue category.
- Customer complaint.
- Support ticket ID.
- Timestamp.
- Relevant conversation summary.

The assistant must not invent missing customer or order information.

## 4. Support Ticket Creation

A support ticket should be recorded for cases requiring investigation or follow-up.

The ticket should include a clear issue description and the available order information.

## 5. Duplicate Escalation Prevention

Before triggering an escalation email, the system must check whether a similar escalation already exists for the same customer and issue.

For this prototype:

- Duplicate checking uses a 24-hour window.
- An existing matching escalation within that window should prevent another escalation email.
- The system should retain the existing ticket reference.
- A genuinely new or materially different issue may require a separate escalation.

## 6. Email Escalation

Approved escalation requests are sent through the configured n8n workflow using Gmail.

The escalation payload should include:

- Customer ID.
- Customer email.
- Order ID.
- Issue category.
- Complaint description.
- Ticket ID.
- Timestamp.

The system must log the result of the workflow trigger.

## 7. Communication with Customers

The assistant should:

- Explain why human support is required.
- Provide the ticket reference when available.
- Avoid promising a resolution time unless one is confirmed.
- Avoid claiming that an escalation email was sent unless the workflow confirms success.

## 8. Escalation Failure

If the n8n workflow fails:

- Record the failure in the application logs.
- Retain the support ticket.
- Do not tell the customer that the email was successfully sent.
- Make the case available for retry or manual review.

## 9. AI Assistant Instructions

- Escalate when the issue requires human judgment or approval.
- Check for duplicate escalation before triggering n8n.
- Preserve the customer complaint accurately.
- Never fabricate ticket IDs or escalation confirmations.
- Use available system records to provide status updates.

**Prototype Notice:** This is a fictional policy created exclusively for testing the ShopEase E-Commerce AI Support System.
