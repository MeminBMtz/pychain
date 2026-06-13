from __future__ import annotations
import json
import os
from datetime import datetime
from pathlib import Path
from typing import List

from core.blockchain import Blockchain
from core.wallet import Wallet
from core.difficulty_adjuster import DifficultyAdjuster


class ReportExporter:
    """
    Genera reportes exportables del estado completo de la blockchain.
    Formatos soportados: JSON estructurado y PDF legible.
    """

    def __init__(self, output_dir: str = "data"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

    def _build_report_data(
        self,
        blockchain: Blockchain,
        wallets: List[Wallet],
    ) -> dict:
        """Construye el diccionario de datos del reporte."""
        all_wallets = wallets
        mw_addresses = set()

        balances = []
        for w in all_wallets:
            balance = blockchain.get_balance(w.address)
            balances.append({
                "label": w.label,
                "address": w.address,
                "balance": balance,
            })

        blocks_summary = []
        total_fees = 0.0
        block_times = []

        for i, block in enumerate(blockchain.chain):
            fees_in_block = sum(
                tx.fee for tx in block.transactions if not tx.is_coinbase
            )
            total_fees += fees_in_block

            if i > 0:
                prev = blockchain.chain[i - 1]
                elapsed = block.header.timestamp - prev.header.timestamp
                block_times.append(elapsed)

            blocks_summary.append({
                "index": block.header.index,
                "hash": block.hash,
                "previous_hash": block.header.previous_hash,
                "nonce": block.header.nonce,
                "difficulty": block.header.difficulty,
                "transactions": len(block.transactions),
                "fees": fees_in_block,
                "timestamp": datetime.fromtimestamp(
                    block.header.timestamp
                ).strftime("%Y-%m-%d %H:%M:%S"),
            })

        adj_info = DifficultyAdjuster.get_adjustment_info(blockchain)

        return {
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "summary": {
                "chain_height": blockchain.height,
                "difficulty": blockchain.difficulty,
                "mining_reward": blockchain.mining_reward,
                "active_utxos": len(blockchain.utxo_set),
                "total_wallets": len(all_wallets),
                "total_fees_collected": total_fees,
                "avg_block_time_seconds": (
                    sum(block_times) / len(block_times) if block_times else 0.0
                ),
                "chain_valid": blockchain.is_chain_valid(),
            },
            "difficulty_info": adj_info,
            "wallets": balances,
            "blocks": blocks_summary,
        }

    def export_json(
        self,
        blockchain: Blockchain,
        wallets: List[Wallet],
    ) -> str:
        """
        Exporta el reporte completo como JSON estructurado.
        Retorna la ruta del archivo generado.
        """
        data = self._build_report_data(blockchain, wallets)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"reporte_blockchain_{timestamp}.json"
        path = self.output_dir / filename

        with open(path, "w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        return str(path)

    def export_pdf(
        self,
        blockchain: Blockchain,
        wallets: List[Wallet],
    ) -> str:
        """
        Exporta el reporte como PDF legible.
        Retorna la ruta del archivo generado.
        """
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import cm
            from reportlab.lib import colors
            from reportlab.platypus import (
                SimpleDocTemplate, Paragraph, Spacer,
                Table, TableStyle, HRFlowable,
            )
        except ImportError:
            raise ImportError("Instala reportlab: pip install reportlab==4.2.0")

        data = self._build_report_data(blockchain, wallets)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"reporte_blockchain_{timestamp}.pdf"
        path = self.output_dir / filename

        doc = SimpleDocTemplate(
            str(path),
            pagesize=A4,
            leftMargin=2*cm,
            rightMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm,
        )

        styles = getSampleStyleSheet()
        style_title = ParagraphStyle(
            "titulo",
            parent=styles["Title"],
            fontSize=20,
            spaceAfter=6,
        )
        style_h2 = ParagraphStyle(
            "h2",
            parent=styles["Heading2"],
            fontSize=13,
            spaceBefore=14,
            spaceAfter=4,
            textColor=colors.HexColor("#185FA5"),
        )
        style_normal = styles["Normal"]
        style_mono = ParagraphStyle(
            "mono",
            parent=styles["Normal"],
            fontName="Courier",
            fontSize=7,
            leading=10,
        )

        story = []

        story.append(Paragraph("PyChain — Reporte de Blockchain", style_title))
        story.append(Paragraph(
            f"Generado: {data['generated_at']}", style_normal
        ))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.lightgrey))
        story.append(Spacer(1, 0.3*cm))

        s = data["summary"]
        story.append(Paragraph("Resumen general", style_h2))
        summary_rows = [
            ["Parámetro", "Valor"],
            ["Altura de la cadena", str(s["chain_height"])],
            ["Dificultad actual", str(s["difficulty"])],
            ["Recompensa por bloque", f"{s['mining_reward']} coins"],
            ["UTXOs activos", str(s["active_utxos"])],
            ["Wallets registradas", str(s["total_wallets"])],
            ["Fees totales recolectados", f"{s['total_fees_collected']:.2f} coins"],
            ["Tiempo promedio por bloque", f"{s['avg_block_time_seconds']:.2f} s"],
            ["Integridad de cadena", "✓ Válida" if s["chain_valid"] else "✗ Inválida"],
        ]
        story.append(_make_table(summary_rows, col_widths=[9*cm, 7*cm]))
        story.append(Spacer(1, 0.3*cm))

        story.append(Paragraph("Balances por wallet", style_h2))
        wallet_rows = [["Wallet", "Dirección", "Balance"]]
        for w in data["wallets"]:
            wallet_rows.append([
                w["label"],
                Paragraph(w["address"], style_mono),
                f"{w['balance']:.2f}",
            ])
        story.append(_make_table(wallet_rows, col_widths=[3*cm, 10*cm, 3*cm]))
        story.append(Spacer(1, 0.3*cm))

        story.append(Paragraph("Historial de bloques", style_h2))
        block_rows = [["#", "Hash (primeros 20)", "Nonce", "Txs", "Fees", "Timestamp"]]
        for b in data["blocks"]:
            block_rows.append([
                str(b["index"]),
                Paragraph(b["hash"][:20] + "...", style_mono),
                str(b["nonce"]),
                str(b["transactions"]),
                f"{b['fees']:.2f}",
                b["timestamp"],
            ])
        story.append(_make_table(
            block_rows,
            col_widths=[1*cm, 4.5*cm, 2*cm, 1.5*cm, 2*cm, 5*cm],
        ))

        story.append(Spacer(1, 0.5*cm))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
        story.append(Paragraph(
            "Generado por PyChain — Proyecto universitario de blockchain educativa",
            ParagraphStyle("footer", parent=style_normal, fontSize=8,
                           textColor=colors.grey),
        ))

        doc.build(story)
        return str(path)


def _make_table(rows, col_widths=None):
    from reportlab.platypus import Table, TableStyle
    from reportlab.lib import colors

    table = Table(rows, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#185FA5")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F1EFE8")]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#B4B2A9")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return table