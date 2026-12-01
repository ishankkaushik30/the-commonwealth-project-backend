"""
Test helper generating realistic in-memory CIBIL CIR PDFs (unencrypted and password-protected).
Volatile memory generation ensures zero disk writes during test execution.
"""

import io
from typing import Optional
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import pypdf


def generate_mock_cibil_pdf(
    credit_score: int = 785,
    pan: str = "ABCDE1234F",
    dob: str = "15/05/1990",
    password: Optional[str] = None
) -> bytes:
    """
    Generates a realistic CIBIL CIR PDF stream in volatile memory.
    Contains identity details, official CIBIL score, card tradelines, loan tradelines, and inquiries.
    """
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)

    # Header
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, 750, "TRANSUNION CIBIL CREDIT INFORMATION REPORT")
    c.setFont("Helvetica", 10)
    c.drawString(50, 735, "Report Date: 23-11-2026 | Control Number: 9876543210")

    # Score Section
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, 700, f"CIBIL TRANSUNION SCORE: {credit_score}")
    c.setFont("Helvetica", 9)
    c.drawString(50, 685, "Score Value out of 900. Factors: High repayment track record.")

    # Consumer Details
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, 660, "CONSUMER INFORMATION")
    c.setFont("Helvetica", 9)
    c.drawString(50, 645, f"Name: Rajesh Kumar Sharma  |  PAN: {pan}  |  Date of Birth: {dob}")
    c.drawString(50, 630, "Gender: Male  |  Mobile: +91 9876543210  |  Email: user@example.in")

    # Inquiries Summary
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, 605, "ENQUIRIES SUMMARY")
    c.setFont("Helvetica", 9)
    c.drawString(50, 590, "Enquiries in last 6 months: 2")
    c.drawString(50, 575, "Enquiry Date: 12-09-2026 | Purpose: Credit Card | Bank: HDFC Bank")
    c.drawString(50, 560, "Enquiry Date: 05-10-2026 | Purpose: Personal Loan | Bank: Axis Bank")

    # Account 1: Anchor Oldest Credit Card
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, 530, "ACCOUNT DETAILS # 1: CREDIT CARD")
    c.setFont("Helvetica", 9)
    c.drawString(50, 515, "Member Name: HDFC Bank Ltd | Account Number: 4532015112830366")
    c.drawString(50, 500, "Date Opened: 15/01/2019 | Ownership: Individual | Status: Open / Active")
    c.drawString(50, 485, "Credit Limit: Rs. 3,00,000 | Current Balance: Rs. 45,000 | Payment Status: 000 (Current)")

    # Account 2: Secondary Credit Card
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, 455, "ACCOUNT DETAILS # 2: CREDIT CARD")
    c.setFont("Helvetica", 9)
    c.drawString(50, 440, "Member Name: ICICI Bank Ltd | Account Number: 4012889922331144")
    c.drawString(50, 425, "Date Opened: 10/06/2021 | Ownership: Individual | Status: Open / Active")
    c.drawString(50, 410, "Credit Limit: Rs. 2,00,000 | Current Balance: Rs. 15,000 | Payment Status: 000 (Current)")

    # Account 3: Home Loan (Tab 4A)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, 380, "ACCOUNT DETAILS # 3: HOUSING LOAN")
    c.setFont("Helvetica", 9)
    c.drawString(50, 365, "Member Name: State Bank of India | Account Number: 1029384756")
    c.drawString(50, 350, "Date Opened: 01/03/2020 | Ownership: Individual | Status: Open / Active")
    c.drawString(50, 335, "Sanctioned Amount: Rs. 50,00,000 | Current Balance: Rs. 42,00,000 | EMI Amount: Rs. 42,500")

    # Account 4: Personal Loan (Tab 4A)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, 305, "ACCOUNT DETAILS # 4: PERSONAL LOAN")
    c.setFont("Helvetica", 9)
    c.drawString(50, 290, "Member Name: Axis Bank Ltd | Account Number: 9988776655")
    c.drawString(50, 275, "Date Opened: 12/11/2022 | Ownership: Individual | Status: Open / Active")
    c.drawString(50, 260, "Sanctioned Amount: Rs. 5,00,000 | Current Balance: Rs. 1,80,000 | EMI Amount: Rs. 14,200")

    c.showPage()
    c.save()

    raw_pdf_bytes = buffer.getvalue()

    if password:
        # Encrypt the in-memory PDF using pypdf
        in_reader = pypdf.PdfReader(io.BytesIO(raw_pdf_bytes))
        out_writer = pypdf.PdfWriter()
        for p in in_reader.pages:
            out_writer.add_page(p)
        out_writer.encrypt(password)
        enc_buffer = io.BytesIO()
        out_writer.write(enc_buffer)
        return enc_buffer.getvalue()

    return raw_pdf_bytes
