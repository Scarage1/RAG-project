import os
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

def create_kb_pdf():
    os.makedirs("data", exist_ok=True)
    pdf_path = "data/knowledge_base.pdf"
    
    c = canvas.Canvas(pdf_path, pagesize=letter)
    width, height = letter
    
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 50, "Acme Corp Customer Support Policy")
    
    c.setFont("Helvetica", 12)
    y_position = height - 100
    
    policies = [
        "1. Returns Policy:",
        "Items can be returned within 30 days of purchase with a valid receipt.",
        "Opened software and clearance items cannot be returned.",
        "",
        "2. Shipping Policy:",
        "Standard shipping takes 5-7 business days.",
        "Express shipping is available for an additional $15 fee and takes 1-2 business days.",
        "Free shipping is provided on all orders over $100.",
        "",
        "3. Warranty Policy:",
        "All electronics come with a 1-year manufacturer warranty.",
        "The warranty covers physical defects but does not cover water damage or accidental drops.",
        "",
        "4. Contact Information:",
        "For urgent support, call 1-800-ACME-CORP.",
        "Email support is available at support@acmecorp.com."
    ]
    
    for line in policies:
        c.drawString(50, y_position, line)
        y_position -= 20
        
    c.save()
    print(f"Sample knowledge base PDF created at: {pdf_path}")

if __name__ == "__main__":
    create_kb_pdf()
