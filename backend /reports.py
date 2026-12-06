"""Daily Reports & Real OOXML (.xlsx) + CSV Export Engine (zero external dependencies)."""
from __future__ import annotations

import csv
import io
import zipfile
from datetime import date
from typing import Any
from xml.sax.saxutils import escape

from .database import read_db


def _col_letter(idx: int) -> str:
    """1-based column index to Excel column letters (A, B, ..., Z, AA)."""
    out = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        out = chr(65 + rem) + out
    return out


def build_xlsx_bytes(sheets: list[tuple[str, list[list[Any]]]]) -> bytes:
    """Build a valid multi-sheet Excel .xlsx OOXML workbook entirely in memory."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        content_types = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
            '<Default Extension="xml" ContentType="application/xml"/>',
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
        ]
        wb_sheets = []
        wb_rels = []

        for s_idx, (title, rows) in enumerate(sheets, start=1):
            safe_title = escape(title[:31])
            content_types.append(
                f'<Override PartName="/xl/worksheets/sheet{s_idx}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            )
            wb_sheets.append(f'<sheet name="{safe_title}" sheetId="{s_idx}" r:id="rId{s_idx}"/>')
            wb_rels.append(
                f'<Relationship Id="rId{s_idx}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{s_idx}.xml"/>'
            )

            row_xmls = []
            for r_idx, row in enumerate(rows, start=1):
                cells_xml = []
                style_attr = ' s="1"' if r_idx == 1 else ""
                for c_idx, val in enumerate(row, start=1):
                    ref = f"{_col_letter(c_idx)}{r_idx}"
                    if isinstance(val, (int, float)) and not isinstance(val, bool):
                        cells_xml.append(f'<c r="{ref}"{style_attr}><v>{val}</v></c>')
                    else:
                        txt = escape(str(val if val is not None else ""))
                        cells_xml.append(f'<c r="{ref}" t="inlineStr"{style_attr}><is><t>{txt}</t></is></c>')
                row_xmls.append(f'<row r="{r_idx}">{"".join(cells_xml)}</row>')

            sheet_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                f'<sheetData>{"".join(row_xmls)}</sheetData>'
                '</worksheet>'
            )
            zf.writestr(f"xl/worksheets/sheet{s_idx}.xml", sheet_xml)

        content_types.append("</Types>")
        zf.writestr("[Content_Types].xml", "".join(content_types))

        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>',
        )

        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<sheets>{"".join(wb_sheets)}</sheets>'
            '</workbook>',
        )

        style_rel_id = f"rId{len(sheets) + 1}"
        wb_rels.append(
            f'<Relationship Id="{style_rel_id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'{"".join(wb_rels)}'
            '</Relationships>',
        )

        zf.writestr(
            "xl/styles.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<fonts count="2">'
            '<font><sz val="11"/><name val="Calibri"/></font>'
            '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
            '</fonts>'
            '<fills count="3">'
            '<fill><patternFill patternType="none"/></fill>'
            '<fill><patternFill patternType="gray125"/></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FF174D35"/></patternFill></fill>'
            '</fills>'
            '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="2">'
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
            '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
            '</cellXfs>'
            '</styleSheet>',
        )

    return buf.getvalue()


def build_csv_bytes(rows: list[list[Any]]) -> bytes:
    sio = io.StringIO()
    writer = csv.writer(sio)
    writer.writerows(rows)
    return sio.getvalue().encode("utf-8-sig")


def get_daily_report_data(report_date: str | None = None, farmer_id: str | None = None) -> dict[str, Any]:
    """Generate live daily operational & financial metrics from SQLite."""
    target_date = report_date or date.today().isoformat()
    with read_db() as conn:
        if farmer_id:
            orders = conn.execute(
                """
                SELECT o.order_code, o.suborder_code, po.parent_order_code, o.status,
                       o.subtotal_inr, o.commission_inr, o.farmer_settlement_inr, o.settlement_status,
                       o.delivery_area, o.created_at, u.full_name AS customer_name,
                       GROUP_CONCAT(p.name_en || ' (' || oi.quantity_kg || ' ' || pl.unit || ')', ', ') AS items
                FROM orders o
                LEFT JOIN parent_orders po ON po.id = o.parent_order_id
                JOIN consumer_profiles cp ON cp.id = o.consumer_id
                JOIN users u ON u.id = cp.user_id
                JOIN order_items oi ON oi.order_id = o.id
                JOIN product_listings pl ON pl.id = oi.listing_id
                JOIN products p ON p.id = oi.product_id
                WHERE o.farmer_id = ?
                GROUP BY o.id
                ORDER BY o.created_at DESC
                """,
                (farmer_id,),
            ).fetchall()
            day_orders = [dict(o) for o in orders if o["created_at"][:10] == target_date]
            all_orders = [dict(o) for o in orders]
            daily_gross = round(sum(float(o["subtotal_inr"]) for o in day_orders if o["status"] not in ("cancelled", "refunded", "rejected")), 2)
            daily_comm = round(sum(float(o["commission_inr"]) for o in day_orders if o["status"] not in ("cancelled", "refunded", "rejected")), 2)
            daily_net = round(sum(float(o["farmer_settlement_inr"]) for o in day_orders if o["status"] not in ("cancelled", "refunded", "rejected")), 2)
            return {
                "report_date": target_date,
                "scope": "farmer",
                "summary": {
                    "daily_orders_count": len(day_orders),
                    "daily_gross_inr": daily_gross,
                    "daily_commission_inr": daily_comm,
                    "daily_net_settlement_inr": daily_net,
                    "total_orders_count": len(all_orders),
                },
                "daily_orders": day_orders,
                "all_orders": all_orders,
            }

        # Admin full marketplace daily report
        orders = conn.execute(
            """
            SELECT o.order_code, o.suborder_code, po.parent_order_code, po.delivery_mode,
                   o.status, o.subtotal_inr, o.delivery_fee_inr, o.commission_inr,
                   o.farmer_settlement_inr, o.settlement_status, o.delivery_area, o.created_at,
                   uc.full_name AS customer_name, fp.farm_name
            FROM orders o
            LEFT JOIN parent_orders po ON po.id = o.parent_order_id
            JOIN consumer_profiles cp ON cp.id = o.consumer_id
            JOIN users uc ON uc.id = cp.user_id
            JOIN farmer_profiles fp ON fp.id = o.farmer_id
            ORDER BY o.created_at DESC
            """
        ).fetchall()

        settlements = conn.execute(
            """
            SELECT fs.*, o.order_code, fp.farm_name
            FROM farmer_settlements fs
            JOIN orders o ON o.id = fs.suborder_id
            JOIN farmer_profiles fp ON fp.id = fs.farmer_id
            ORDER BY fs.created_at DESC
            """
        ).fetchall()

        deliveries = conn.execute(
            """
            SELECT da.assignment_code, da.delivery_mode, da.status, da.total_weight_kg,
                   da.total_distance_km, da.partner_earning_inr, da.created_at,
                   u.full_name AS partner_name
            FROM delivery_assignments da
            LEFT JOIN delivery_partner_profiles dpp ON dpp.id = da.partner_id
            LEFT JOIN users u ON u.id = dpp.user_id
            ORDER BY da.created_at DESC
            """
        ).fetchall()

        daily_txns = conn.execute(
            """
            SELECT pt.id, pt.purpose, pt.amount_inr, pt.gateway_provider, pt.status, pt.created_at, u.full_name
            FROM payment_transactions pt
            JOIN users u ON u.id = pt.user_id
            ORDER BY pt.created_at DESC
            """
        ).fetchall()

    all_orders = [dict(o) for o in orders]
    day_orders = [o for o in all_orders if o["created_at"][:10] == target_date]
    all_stls = [dict(s) for s in settlements]
    all_dlvs = [dict(d) for d in deliveries]
    all_txns = [dict(t) for t in daily_txns]

    active_day_orders = [o for o in day_orders if o["status"] not in ("cancelled", "refunded", "rejected")]
    return {
        "report_date": target_date,
        "scope": "admin",
        "summary": {
            "orders_on_date": len(day_orders),
            "total_orders": len(all_orders),
            "gmv_on_date_inr": round(sum(float(o["subtotal_inr"]) for o in active_day_orders), 2),
            "commission_on_date_inr": round(sum(float(o["commission_inr"]) for o in active_day_orders), 2),
            "total_gmv_inr": round(sum(float(o["subtotal_inr"]) for o in all_orders if o["status"] not in ("cancelled", "refunded", "rejected")), 2),
            "total_commission_inr": round(sum(float(s["commission_inr"]) for s in all_stls if s["status"] != "cancelled"), 2),
            "deliveries_count": len(all_dlvs),
            "transactions_count": len(all_txns),
        },
        "daily_orders": day_orders,
        "all_orders": all_orders,
        "settlements": all_stls,
        "deliveries": all_dlvs,
        "transactions": all_txns,
    }
