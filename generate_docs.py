"""
Script to generate sample DOCX and plain-text files for the knowledge base.
Run once: python generate_docs.py
"""
import os
from pathlib import Path

DOCS_DIR = Path("docs")
DOCS_DIR.mkdir(exist_ok=True)

# ── billing_faq.docx ─────────────────────────────────────────────────────────
try:
    from docx import Document
    from docx.shared import Pt
    from docx.enum.style import WD_STYLE_TYPE

    doc = Document()
    doc.add_heading("Billing FAQ", 0)

    faqs = [
        ("When will I be charged?",
         "You are charged at the start of each billing cycle. For monthly plans, "
         "this is the same date each month as your subscription start date. "
         "For annual plans, you are charged once per year on the anniversary of signup."),
        ("How do I update my payment method?",
         "Go to Settings → Billing → Payment Methods. Click 'Add Payment Method', "
         "enter your new card details, and set it as the default. "
         "Old payment methods can be removed after a new default is set."),
        ("What happens if my payment fails?",
         "We will retry your payment automatically at 3, 7, and 14 days after the initial failure. "
         "You will receive email notifications at each retry. After three failed retries, "
         "your account is placed in read-only mode. After 30 days, the account is suspended."),
        ("Can I get a refund?",
         "Monthly plans: Refunds available within 7 days of the initial charge for new subscriptions. "
         "Annual plans: Pro-rated refunds available within 30 days of the annual renewal date. "
         "Contact billing@example.com with your account email and reason for refund."),
        ("How do I download my invoices?",
         "All invoices are available in Settings → Billing → Invoices. "
         "You can download individual invoices as PDF or export all invoices for a date range as a CSV."),
        ("Do you offer discounts for nonprofits or educational institutions?",
         "Yes. We offer 30% discount for registered nonprofits and 50% discount for "
         "educational institutions. Apply via our nonprofit/education verification form "
         "at example.com/discounts. Proof of status required."),
        ("What currencies do you accept?",
         "We accept payments in USD, EUR, GBP, CAD, AUD, and JPY. "
         "Currency is selected at signup. Contact billing to change currency — "
         "note that changing currency requires re-entering payment information."),
        ("Is my payment information secure?",
         "Yes. We use Stripe as our payment processor, which is PCI-DSS Level 1 compliant. "
         "We never store full card numbers on our servers. "
         "All transactions are encrypted using TLS 1.3."),
    ]

    for question, answer in faqs:
        doc.add_heading(question, level=2)
        doc.add_paragraph(answer)

    doc.save(str(DOCS_DIR / "billing_faq.docx"))
    print("[OK] billing_faq.docx created")
except ImportError:
    print("[WARN] python-docx not installed -- skipping billing_faq.docx")

# ── refund_policy.docx ───────────────────────────────────────────────────────
try:
    from docx import Document
    doc2 = Document()
    doc2.add_heading("Refund Policy", 0)
    doc2.add_paragraph(
        "Effective Date: January 1, 2025\n"
        "This Refund Policy describes the conditions under which refunds are issued "
        "for subscriptions and services purchased from Example Inc."
    )

    sections = [
        ("Monthly Subscriptions",
         "Refunds for monthly subscriptions are available within 7 days of the initial charge "
         "for new subscriptions only. Subsequent monthly renewals are non-refundable. "
         "To request a refund, contact billing@example.com within the 7-day window."),
        ("Annual Subscriptions",
         "Annual subscription refunds are available on a pro-rated basis within 30 days "
         "of the annual renewal date. The pro-rated amount is calculated based on the "
         "remaining unused months. No refunds after 30 days from the annual charge."),
        ("Add-Ons and Overages",
         "Add-on charges and overage charges (e.g., excess API calls, additional storage) "
         "are non-refundable once the resource has been consumed."),
        ("Free Trial Charges",
         "If you were charged unexpectedly at the end of a free trial, contact us within "
         "3 days of the charge for a full refund. We will review your case and process "
         "eligible refunds within 5-7 business days."),
        ("Refund Processing Time",
         "Approved refunds are processed within 5-10 business days. "
         "The time for the refund to appear depends on your bank or card issuer."),
        ("How to Request a Refund",
         "Email: billing@example.com\n"
         "Subject: Refund Request - [Your Account Email]\n"
         "Include: Reason for refund, invoice number, and account email. "
         "Our billing team will respond within 2 business days."),
    ]

    for heading, body in sections:
        doc2.add_heading(heading, level=2)
        doc2.add_paragraph(body)

    doc2.save(str(DOCS_DIR / "refund_policy.docx"))
    print("[OK] refund_policy.docx created")
except ImportError:
    print("[WARN] python-docx not installed -- skipping refund_policy.docx")

# ── security_policy.txt (used as placeholder for PDF) ────────────────────────
security_policy = """SECURITY POLICY
===============

Version: 3.0
Last Reviewed: January 2025

1. DATA ENCRYPTION
------------------
All data at rest is encrypted using AES-256. Data in transit uses TLS 1.3 minimum.
Database backups are encrypted with customer-specific keys for Enterprise accounts.
Encryption keys are rotated annually and stored in a hardware security module (HSM).

2. ACCESS CONTROL
-----------------
Role-based access control (RBAC) is enforced across all systems.
Principle of least privilege applied to all service accounts and employee access.
Multi-factor authentication (MFA) mandatory for all employees and administrators.
Zero-trust network architecture implemented — no implicit trust based on network location.

3. VULNERABILITY MANAGEMENT
----------------------------
Security vulnerability scans conducted weekly using automated tooling.
Penetration testing performed quarterly by third-party security firms.
Critical vulnerabilities patched within 24 hours; high severity within 7 days.
Bug bounty program available at security.example.com/bug-bounty.

4. INCIDENT RESPONSE
---------------------
24/7 security operations center (SOC) monitoring all production systems.
Security incidents classified by severity (P1 Critical through P4 Low).
P1 incidents: Response within 15 minutes; customer notification within 1 hour.
Post-incident reviews conducted within 5 business days of resolution.
Incident reports available to Enterprise customers upon request.

5. COMPLIANCE & CERTIFICATIONS
-------------------------------
SOC 2 Type II certified (renewed annually).
ISO 27001 certified.
GDPR compliant; Data Processing Agreements (DPAs) available.
HIPAA compliant (Healthcare plan add-on required).
PCI-DSS Level 1 for payment data handling.

6. EMPLOYEE SECURITY
---------------------
Background checks conducted for all employees with system access.
Annual security awareness training mandatory.
Confidentiality agreements signed at hire and renewed annually.
Privileged access reviewed quarterly; unused access revoked immediately.

7. BUSINESS CONTINUITY
-----------------------
Recovery Time Objective (RTO): 4 hours for critical systems.
Recovery Point Objective (RPO): 1 hour maximum data loss.
Daily backups with 30-day retention; weekly backups with 1-year retention.
Disaster recovery drills conducted semi-annually.

8. THIRD-PARTY SECURITY
------------------------
All third-party vendors undergo annual security assessments.
SOC 2 reports required from all vendors with data access.
Vendor access is time-limited and audited.

CONTACT
-------
Security concerns: security@example.com
PGP Key: Available at security.example.com/pgp
"""

(DOCS_DIR / "security_policy.txt").write_text(security_policy, encoding="utf-8")
print("[OK] security_policy.txt created")

# ── password_reset_guide.txt (placeholder for PDF) ───────────────────────────
password_reset = """PASSWORD RESET GUIDE
=====================

This guide explains how to reset your password using multiple methods available on our platform.

METHOD 1: Email-Based Reset (Standard)
---------------------------------------
1. Navigate to the login page at app.example.com/login.
2. Click "Forgot Password?" below the password field.
3. Enter your registered email address and click "Send Reset Link".
4. Check your inbox (and spam folder) for an email with subject "Reset Your Password".
5. Click the secure link in the email — valid for 60 minutes.
6. Enter and confirm your new password (minimum 8 characters, must include uppercase, 
   lowercase, number, and special character).
7. Click "Set New Password" — you will be automatically logged in.

METHOD 2: SMS Reset (If Phone Number is Registered)
-----------------------------------------------------
1. On the login page, click "Forgot Password?".
2. Switch to the "SMS Verification" tab.
3. Enter your registered phone number.
4. Enter the 6-digit OTP sent to your phone (valid for 10 minutes).
5. Set your new password.

METHOD 3: Admin-Initiated Reset
---------------------------------
Administrators can initiate a password reset for any user in their organization:
1. Go to Settings → Users.
2. Find the user, click "..." → "Reset Password".
3. Choose: Send reset email to user, or Generate a temporary password.
4. If generating a temporary password: Share it securely with the user.
   The user MUST change it on first login.

METHOD 4: SSO Users
--------------------
If your organization uses Single Sign-On (SSO/SAML), password management is 
handled by your identity provider (e.g., Okta, Azure AD, Google Workspace).
Contact your IT administrator to reset your password.

TROUBLESHOOTING RESET ISSUES
------------------------------
- Not receiving reset email: Check spam; verify email address; ensure no typo.
- Reset link expired (60 minutes): Request a new link from the login page.
- "Email not found" error: You may have registered with a different email address.
- Account locked: See the Account Lockout Policy. Resolve lockout before resetting.
- SSO users cannot reset via email: Contact your IT administrator.

SECURITY NOTES
---------------
- Reset links are single-use and expire after 60 minutes.
- After reset, all active sessions are invalidated (you will be logged out everywhere).
- If you did not request a password reset, ignore the email and check account security.
- Immediately contact support if you suspect unauthorized access.

CONTACT
-------
If you cannot reset your password through any method above:
Email: support@example.com
Phone: 1-800-SUPPORT (available 9am-6pm EST, Monday-Friday)
"""

(DOCS_DIR / "password_reset_guide.txt").write_text(password_reset, encoding="utf-8")
print("[OK] password_reset_guide.txt created (PDF placeholder)")

print("\n[DONE] All knowledge base documents generated successfully!")
print(f"[INFO] Location: {DOCS_DIR.resolve()}")
