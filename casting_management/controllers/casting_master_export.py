# -*- coding: utf-8 -*-
import base64
import io
import json
from datetime import date

import xlsxwriter
from PIL import Image

from odoo import http
from odoo.http import content_disposition, request
from odoo.tools import osutil
from odoo.addons.web.controllers.export import ExcelExport


COLUMNS = [
    ('sr_no', 'Sr. No.', 8, 'int'),
    ('customer_names', 'Customer', 22, 'text'),
    ('pattern_code', 'Pattern Code', 20, 'text'),
    ('item_name', 'Item Name', 24, 'text'),
    ('casting_code', 'Casting Code', 16, 'text'),
    ('material_grade', 'Material Grade', 18, 'text'),
    ('cond_of_supply', 'Supply Condition', 16, 'selection'),
    ('bunch_weight', 'Bunch Weight', 14, 'float'),
    ('before_fettling_weight', 'Before Fettling Weight', 16, 'float'),
    ('after_fettling_weight', 'After Fettling Weight', 16, 'float'),
    ('yield_pct', 'Yield %', 12, 'float'),
    ('paint_color', 'Paint Colour', 16, 'text'),
    ('paint_supplier_id', 'Paint Supplier', 18, 'm2o'),
    ('dft_requirement', 'DFT Requirement', 16, 'text'),
    ('other_test_requirement', 'Other Test Requirements', 20, 'text'),
    ('rough_machining_drawing', 'Rough Machining Drawing No.', 20, 'text'),
    ('full_machining_drawing', 'Fully Machining Drawing No.', 20, 'text'),
    ('rough_machining_weight', 'Rough Machining Weight', 16, 'float'),
    ('fully_machining_weight', 'Fully Machining Weight', 16, 'float'),
    ('casting_hsn_code', 'Casting HSN Code', 16, 'text'),
    ('mc_hsn_code', 'M/C HSN Code', 14, 'text'),
    ('remarks', 'Remarks', 22, 'text'),
]

SUPPLY_LABELS = {
    'rough': 'As cast',
    'proof': 'Proof Machined',
    'machined': 'Fully Machined',
}


def _build_casting_master_xlsx(env, domain=None, ids=None):
    """Build branded Casting Master .xlsx workbook with logo, company title, and report headers."""
    Report = env['casting.master.report']
    if ids:
        records = Report.browse(ids).exists()
    else:
        records = Report.search(domain or [])

    company = env.company
    output = io.BytesIO()
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    worksheet = workbook.add_worksheet('Casting Master')

    # Formats
    logo_box_fmt = workbook.add_format({
        'border': 1,
        'align': 'center',
        'valign': 'vcenter',
        'bg_color': '#FFFFFF',
    })
    company_fmt = workbook.add_format({
        'bold': True,
        'font_size': 15,
        'font_name': 'Arial',
        'align': 'center',
        'valign': 'vcenter',
        'border': 1,
        'bg_color': '#FFFFFF',
    })
    title_fmt = workbook.add_format({
        'bold': True,
        'font_size': 13,
        'font_name': 'Arial',
        'align': 'center',
        'valign': 'vcenter',
        'border': 1,
        'bg_color': '#FFFFFF',
    })
    docs_fmt = workbook.add_format({
        'bold': True,
        'font_size': 10,
        'font_name': 'Arial',
        'align': 'center',
        'valign': 'vcenter',
        'border': 1,
        'text_wrap': True,
        'bg_color': '#FFFFFF',
    })
    header_fmt = workbook.add_format({
        'bold': True,
        'font_size': 10,
        'font_name': 'Arial',
        'align': 'center',
        'valign': 'vcenter',
        'border': 1,
        'text_wrap': True,
        'bg_color': '#FFFFFF',
    })
    text_fmt = workbook.add_format({
        'font_size': 9.5,
        'font_name': 'Arial',
        'align': 'left',
        'valign': 'vcenter',
        'border': 1,
        'text_wrap': True,
    })
    center_fmt = workbook.add_format({
        'font_size': 9.5,
        'font_name': 'Arial',
        'align': 'center',
        'valign': 'vcenter',
        'border': 1,
    })
    num_fmt = workbook.add_format({
        'font_size': 9.5,
        'font_name': 'Arial',
        'align': 'right',
        'valign': 'vcenter',
        'border': 1,
        'num_format': '0.00',
    })

    # Set column widths
    for col_idx, (_fname, _label, width, _ftype) in enumerate(COLUMNS):
        worksheet.set_column(col_idx, col_idx, width)

    # Top header rows matching Excel template:
    # A1:B2 -> Logo, C1:(N-2)1 -> Company Name, C2:(N-2)2 -> Casting Master, (N-1)1:N2 -> Docs No.
    last_col = len(COLUMNS) - 1
    worksheet.set_row(0, 30)
    worksheet.set_row(1, 26)
    worksheet.set_row(2, 32)

    worksheet.merge_range(0, 0, 1, 1, '', logo_box_fmt)
    worksheet.merge_range(0, 2, 0, last_col - 2, company.name or 'Raikon metal cast', company_fmt)
    worksheet.merge_range(1, 2, 1, last_col - 2, 'Casting Master', title_fmt)
    worksheet.merge_range(0, last_col - 1, 1, last_col, 'Docs No.', docs_fmt)

    # Embed company logo into A1:B2 if available
    if company.logo:
        try:
            raw_logo = base64.b64decode(company.logo)
            with Image.open(io.BytesIO(raw_logo)) as img:
                if img.mode not in ('RGBA', 'RGB'):
                    img = img.convert('RGBA')
                logo_buf = io.BytesIO()
                img.save(logo_buf, format='PNG')
                logo_buf.seek(0)
                scale = min(150.0 / max(img.width, 1), 62.0 / max(img.height, 1))
                worksheet.insert_image(0, 0, 'company_logo.png', {
                    'image_data': logo_buf,
                    'x_offset': 6,
                    'y_offset': 4,
                    'x_scale': scale,
                    'y_scale': scale,
                    'object_position': 1,
                })
        except Exception:
            pass

    # Row 3 (index 2): Column headers
    for col_idx, (_fname, label, _width, _ftype) in enumerate(COLUMNS):
        worksheet.write(2, col_idx, label, header_fmt)

    # Data rows starting at row 4 (index 3)
    for row_offset, rec in enumerate(records, start=1):
        row_idx = 2 + row_offset
        worksheet.set_row(row_idx, 20)
        for col_idx, (fname, _label, _width, ftype) in enumerate(COLUMNS):
            if fname == 'sr_no':
                worksheet.write_number(row_idx, col_idx, row_offset, center_fmt)
                continue
            val = getattr(rec, fname)
            if ftype == 'float':
                worksheet.write_number(row_idx, col_idx, float(val or 0.0), num_fmt)
            elif ftype == 'm2o':
                worksheet.write_string(row_idx, col_idx, val.name if val else '', text_fmt)
            elif ftype == 'selection':
                worksheet.write_string(row_idx, col_idx, SUPPLY_LABELS.get(val, val or ''), center_fmt)
            else:
                text_val = '' if (val is False or val is None) else str(val)
                if text_val.startswith(('=', '+', '-')):
                    text_val = "'" + text_val
                worksheet.write_string(row_idx, col_idx, text_val, text_fmt)

    workbook.close()
    return output.getvalue()


class CastingMasterExportController(ExcelExport):

    def _make_xlsx_response(self, domain=None, ids=None):
        """Render and return the branded Casting Master .xlsx HTTP response."""
        xlsx_bytes = _build_casting_master_xlsx(request.env, domain=domain, ids=ids)
        filename = f"Casting_Master_{date.today().isoformat()}.xlsx"
        return request.make_response(
            xlsx_bytes,
            headers=[
                ('Content-Disposition', content_disposition(osutil.clean_filename(filename))),
                ('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
            ],
        )

    @http.route('/casting_management/export_casting_master_xlsx', type='http', auth='user')
    def export_casting_master_xlsx(self, data):
        params = json.loads(data or '{}')
        return self._make_xlsx_response(
            domain=params.get('domain') or [],
            ids=params.get('ids') or False,
        )

    @http.route('/web/export/xlsx', type='http', auth='user')
    def web_export_xlsx(self, data):
        try:
            params = json.loads(data or '{}')
        except Exception:
            params = {}
        if params.get('model') == 'casting.master.report' and not params.get('groupby'):
            return self._make_xlsx_response(
                domain=params.get('domain') or [],
                ids=params.get('ids') or False,
            )
        return super().web_export_xlsx(data)
