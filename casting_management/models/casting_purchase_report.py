# -*- coding: utf-8 -*-
from odoo import api, fields, models

class CastingPurchaseReport(models.AbstractModel):
    _name = 'casting.purchase.report'
    _description = 'Casting Purchase Report'

    @api.model
    def get_purchase_report_data(self, date_from, date_to):
        """
        Returns detailed purchase report entries from account.move.line (Vendor Bills)
        between date_from and date_to (format: 'YYYY-MM-DD').
        """
        cr = self.env.cr

        # We query the company state_id to compare with supplier state_id for transaction type
        company = self.env.company
        company_state_id = company.partner_id.state_id.id or 0

        # Execute query
        cr.execute("""
            SELECT
                aml.id                                                          AS aml_id,
                rp.vat                                                          AS party_gstin,
                COALESCE(rp.l10n_in_gst_treatment, 'unregistered')              AS gst_party_type,
                rp.ref                                                          AS party_code,
                rp.name                                                         AS party_name,
                CONCAT_WS(', ', rp.street, rp.street2, rp.city)                 AS address,
                CASE WHEN rp.vat IS NOT NULL AND LENGTH(rp.vat) >= 12 THEN SUBSTRING(rp.vat FROM 3 FOR 10) ELSE '' END AS pan_no,
                rcs.code                                                        AS state_code,
                rcs.name                                                        AS state_name,
                rp.state_id                                                     AS partner_state_id,
                am.name                                                         AS voucher_no,
                am.invoice_date                                                 AS voucher_date,
                am.ref                                                          AS supplier_invoice_no,
                am.invoice_date                                                 AS supplier_invoice_date,
                po.name                                                         AS po_no,
                po.date_order                                                   AS po_date,
                (
                    SELECT sp.name 
                    FROM stock_picking sp
                    JOIN stock_move sm ON sm.picking_id = sp.id
                    WHERE sm.purchase_line_id = aml.purchase_line_id
                    LIMIT 1
                )                                                               AS grn_no,
                (
                    SELECT sp.date_done 
                    FROM stock_picking sp
                    JOIN stock_move sm ON sm.picking_id = sp.id
                    WHERE sm.purchase_line_id = aml.purchase_line_id
                    LIMIT 1
                )                                                               AS grn_date,
                aml.name                                                        AS narration,
                COALESCE(pt.l10n_in_hsn_code, '')                               AS hsn_code,
                COALESCE(pp.default_code, pt.default_code, '')                  AS item_code,
                COALESCE(pt.name->>'en_US', pt.name::text, '')                  AS item_name,
                aml.account_id                                                  AS account_id,
                uom.name                                                        AS uom_name,
                COALESCE(aml.quantity, 0.0)                                     AS qty,
                COALESCE(aml.price_unit, 0.0)                                   AS rate,
                COALESCE(aml.price_subtotal, 0.0)                               AS total_amount,
                COALESCE(aml.price_total, 0.0) - COALESCE(aml.price_subtotal, 0.0) AS total_taxes,
                COALESCE(aml.price_total, 0.0)                                  AS total_item_value,
                rp.phone                                                        AS contact_no
            FROM account_move_line aml
            JOIN account_move am ON aml.move_id = am.id
            JOIN res_partner rp ON am.partner_id = rp.id
            LEFT JOIN product_product pp ON aml.product_id = pp.id
            LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
            LEFT JOIN uom_uom uom ON aml.product_uom_id = uom.id
            LEFT JOIN res_country_state rcs ON rp.state_id = rcs.id
            LEFT JOIN purchase_order_line pol ON aml.purchase_line_id = pol.id
            LEFT JOIN purchase_order po ON pol.order_id = po.id
            WHERE am.move_type = 'in_invoice'
              AND am.state IN ('posted', 'draft')
              AND aml.display_type = 'product'
              AND COALESCE(am.invoice_date, am.date) >= %(date_from)s
              AND COALESCE(am.invoice_date, am.date) <= %(date_to)s
            ORDER BY COALESCE(am.invoice_date, am.date) DESC, am.id DESC, aml.id ASC
        """, {
            'date_from': date_from,
            'date_to': date_to,
        })
        
        db_rows = cr.dictfetchall()
        
        # Prefetch account details via Odoo ORM (handles company_dependent properties like code)
        account_ids = list(set(r['account_id'] for r in db_rows if r.get('account_id')))
        account_map = {}
        if account_ids:
            accounts = self.env['account.account'].browse(account_ids)
            for acc in accounts:
                account_map[acc.id] = {
                    'code': acc.code or '',
                    'name': acc.name or '',
                }
        
        rows = []
        
        # We loop and process additional details like CGST, SGST, IGST, transaction type
        for i, r in enumerate(db_rows):
            partner_state_id = r.get('partner_state_id')
            tx_type = 'Inter State'
            if partner_state_id == company_state_id:
                tx_type = 'Intra State'
                
            qty = r['qty']
            rate = r['rate']
            total_amt = r['total_amount']
            taxes = r['total_taxes']
            
            gst_rate = 0.0
            if total_amt > 0.0:
                gst_rate = round((taxes / total_amt) * 100.0, 2)
                
            # Basic CGST/SGST/IGST breakdown
            cgst_rate = 0.0
            cgst_amount = 0.0
            sgst_rate = 0.0
            sgst_amount = 0.0
            igst_rate = 0.0
            igst_amount = 0.0
            
            if tx_type == 'Intra State':
                cgst_rate = round(gst_rate / 2, 2)
                cgst_amount = round(taxes / 2, 2)
                sgst_rate = round(gst_rate / 2, 2)
                sgst_amount = round(taxes / 2, 2)
            else:
                igst_rate = gst_rate
                igst_amount = taxes
                
            rows.append({
                'aml_id': r['aml_id'],
                'sr_no': i + 1,
                'party_gstin': r['party_gstin'] or '',
                'gst_party_type': (r['gst_party_type'] or '').capitalize(),
                'party_code': r['party_code'] or '',
                'party_name': r['party_name'] or '',
                'address': r['address'] or '',
                'pan_no': r['pan_no'] or '',
                'state_code': r['state_code'] or '',
                'state_name': r['state_name'] or '',
                'reverse_charge': 'No', # Default
                'transaction_type': tx_type,
                'voucher_type': 'SUPPLIER INVOICE',
                'document_type': 'INV',
                'supply_type': 'TAX' if taxes > 0.0 else 'NIL',
                'eligibility': 'IP', # Inputs / Input Goods
                'voucher_no': r['voucher_no'] or '',
                'voucher_date': r['voucher_date'].strftime('%d %b %Y') if r['voucher_date'] else '',
                'item_line_no': 1, # Simplified line index representation
                'supplier_invoice_no': r['supplier_invoice_no'] or '',
                'supplier_invoice_date': r['supplier_invoice_date'].strftime('%d %b %Y') if r['supplier_invoice_date'] else '',
                'po_no': r['po_no'] or '',
                'po_date': r['po_date'].strftime('%d %b %Y') if r['po_date'] else '',
                'grn_no': r['grn_no'] or '',
                'grn_date': r['grn_date'].strftime('%d %b %Y') if r['grn_date'] else '',
                'narration': r['narration'] or '',
                'hsn_code': r['hsn_code'] or '',
                'item_code': r['item_code'] or '',
                'item_name': r['item_name'] or '',
                'purchase_account_code': account_map.get(r.get('account_id'), {}).get('code', ''),
                'purchase_account_desc': account_map.get(r.get('account_id'), {}).get('name', ''),
                'uom_name': r['uom_name'] or '',
                'qty': qty,
                'rate': rate,
                'total_amount': total_amt,
                'gst_rate': gst_rate,
                'total_taxes': taxes,
                'total_item_value': r['total_item_value'],
                'input_credits': 'Yes' if taxes > 0.0 else 'No',
                'charge_amount': 0.00,
                'taxable_value': total_amt,
                'cgst_rate': cgst_rate,
                'cgst_amount': cgst_amount,
                'sgst_rate': sgst_rate,
                'sgst_amount': sgst_amount,
                'igst_rate': igst_rate,
                'igst_amount': igst_amount,
                'rounded_amount': 0.00, # Rounding diff if needed
                'voucher_invoice_amount': r['total_item_value'],
                'exempted_tax_code': '',
                'nil_rated_tax_code': '',
                'compensation_cess': '',
                'tds_amount': 0.00,
                'tds_type': '',
                'contact_no': r['contact_no'] or '',
            })
            
        return rows
