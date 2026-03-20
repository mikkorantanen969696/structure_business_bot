from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import qrcode
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


@dataclass(frozen=True)
class InvoiceData:
    order_id: int
    amount_rub: int
    payer: str
    purpose: str
    requisites_text: str


def build_invoice_pdf(out_dir: str, data: InvoiceData) -> Path:
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    pdf_path = Path(out_dir) / f"invoice_order_{data.order_id}.pdf"
    qr_path = Path(out_dir) / f"invoice_order_{data.order_id}_qr.png"

    qr_payload = f"ORDER:{data.order_id}\nAMOUNT:{data.amount_rub}\nPAYER:{data.payer}\n{data.requisites_text}"
    img = qrcode.make(qr_payload)
    img.save(qr_path)

    c = canvas.Canvas(str(pdf_path), pagesize=A4)
    w, h = A4
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, h - 60, "Счет на оплату")
    c.setFont("Helvetica", 12)
    c.drawString(40, h - 90, f"Заказ №{data.order_id}")
    c.drawString(40, h - 110, f"Сумма: {data.amount_rub} ₽")
    c.drawString(40, h - 130, f"Плательщик: {data.payer}")
    c.drawString(40, h - 150, f"Назначение: {data.purpose}")

    c.setFont("Helvetica", 10)
    y = h - 190
    for line in data.requisites_text.splitlines():
        c.drawString(40, y, line[:120])
        y -= 14

    c.drawImage(str(qr_path), w - 220, h - 280, width=160, height=160, preserveAspectRatio=True, mask="auto")
    c.showPage()
    c.save()

    try:
        qr_path.unlink(missing_ok=True)
    except OSError:
        pass

    return pdf_path

