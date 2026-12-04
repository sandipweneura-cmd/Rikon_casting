# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingStockTransferReport(models.Model):
    _name = 'casting.stock.transfer.report'
    _description = 'Stock Transfer Report'
    _auto = False
    _order = 'date desc, id desc'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    invoice_no = fields.Char(string='Challan No.', readonly=True)
    date = fields.Date(string='Challan Date', readonly=True)
    customer_name = fields.Char(string='Customer Name', readonly=True)
    gstin_recipient = fields.Char(string='GSTIN of Recipient', readonly=True)
    item_name = fields.Char(string='Item Name', readonly=True)
    item_code = fields.Char(string='Item Code', readonly=True)
    metal_name = fields.Char(string='Metal Name', readonly=True)
    metal_group = fields.Char(string='Metal Group', readonly=True)
    component = fields.Char(string='Component', readonly=True)
    cond_of_supply = fields.Selection([
        ('rough', 'Rough'),
        ('proof', 'Proof Machined'),
        ('machined', 'Fully Machined')
    ], string='Cond Of Supply', readonly=True)
    hsn_code = fields.Char(string='HSN Code', readonly=True)
    order_no = fields.Char(string='Order No', readonly=True)
    order_date = fields.Date(string='Order Date', readonly=True)
    item_description = fields.Char(string='Item Description', readonly=True)
    quantity = fields.Float(string='Quantity', readonly=True, digits=(16, 2))
    rate = fields.Float(string='Rate', readonly=True, digits=(16, 2))
    amount = fields.Float(string='Amount', readonly=True, digits=(16, 2))
    special_req_charges = fields.Float(string='Special Requi. Charges', readonly=True, digits=(16, 2))
    sub_total = fields.Float(string='Sub Total', readonly=True, digits=(16, 2))
    wt_pc = fields.Float(string='Wt./Pc.', readonly=True, digits=(16, 3))
    total_wt = fields.Float(string='Total Wt.', readonly=True, digits=(16, 3))
    gst_rate = fields.Float(string='GST Rate', readonly=True, digits=(16, 2))
    cgst = fields.Float(string='CGST', readonly=True, digits=(16, 2))
    sgst = fields.Float(string='SGST', readonly=True, digits=(16, 2))
    igst = fields.Float(string='IGST', readonly=True, digits=(16, 2))
    other_charges = fields.Float(string='Other Charges', readonly=True, digits=(16, 2))
    grand_total = fields.Float(string='Grand Total', readonly=True, digits=(16, 2))
    transporter_id = fields.Char(string='Transporter Id', readonly=True)
    transporter_name = fields.Char(string='Transporter Name', readonly=True)
    mode_of_transport = fields.Char(string='Mode Of Transport', readonly=True)
    vehicle_type = fields.Char(string='Vehicle Type', readonly=True)
    vehicle_no = fields.Char(string='Vehicle No', readonly=True)
    distance = fields.Float(string='Distance', readonly=True, digits=(16, 2))
    lr_rr_doc_no = fields.Char(string='LR/RR/Doc No', readonly=True)
    eway_bill_no = fields.Char(string='E-Way Bill No', readonly=True)
    remark = fields.Char(string='Remark', readonly=True)

    def init(self):
        # Check for newly added columns on product_template
        self.env.cr.execute("""
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='product_template' AND column_name='cond_of_supply';
        """)
        has_cond = bool(self.env.cr.fetchone())
        cond_select = "pt.cond_of_supply" if has_cond else "NULL::varchar"

        # Check for newly added columns on account_move
        self.env.cr.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name='account_move' AND column_name IN (
                'special_req_charges', 'other_charges', 'transporter_id_custom', 
                'transporter_name_custom', 'vehicle_type_custom', 'distance_custom', 'eway_bill_no_custom'
            );
        """)
        existing_cols = {row[0] for row in self.env.cr.fetchall()}
        
        special_select = "am.special_req_charges" if "special_req_charges" in existing_cols else "0.0"
        other_select = "am.other_charges" if "other_charges" in existing_cols else "0.0"
        trans_id_select = "am.transporter_id_custom" if "transporter_id_custom" in existing_cols else "NULL::varchar"
        trans_name_select = "am.transporter_name_custom" if "transporter_name_custom" in existing_cols else "NULL::varchar"
        veh_type_select = "am.vehicle_type_custom" if "vehicle_type_custom" in existing_cols else "NULL::varchar"
        dist_select = "am.distance_custom" if "distance_custom" in existing_cols else "0.0"
        eway_select = "am.eway_bill_no_custom" if "eway_bill_no_custom" in existing_cols else "NULL::varchar"

        self.env.cr.execute(f"""
            DROP VIEW IF EXISTS casting_stock_transfer_report;
            CREATE OR REPLACE VIEW casting_stock_transfer_report AS (
                SELECT
                    aml.id AS id,
                    ROW_NUMBER() OVER (ORDER BY am.invoice_date DESC, am.id, aml.id) AS sr_no,
                    am.name AS invoice_no,
                    am.invoice_date AS date,
                    rp.name AS customer_name,
                    COALESCE(am.l10n_in_gstin, rp.gst_no, rp.vat) AS gstin_recipient,
                    pt.name->>'en_US' AS item_name,
                    pt.default_code AS item_code,
                    cmg.name AS metal_name,
                    COALESCE(cmg_grp.name, cmg_grp_old.name) AS metal_group,
                    cc.name AS component,
                    {cond_select} AS cond_of_supply,
                    COALESCE(aml.l10n_in_hsn_code, pt.l10n_in_hsn_code) AS hsn_code,
                    so.name AS order_no,
                    COALESCE(so.date_order::date, so.customer_order_date) AS order_date,
                    aml.name AS item_description,
                    COALESCE(aml.quantity, 0.0) AS quantity,
                    COALESCE(aml.price_unit, 0.0) AS rate,
                    COALESCE(aml.price_subtotal, 0.0) AS amount,
                    ROUND((COALESCE(aml.price_subtotal, 0.0) / COALESCE(NULLIF(am.amount_untaxed, 0.0), 1.0) * COALESCE({special_select}, 0.0))::numeric, 2)::double precision AS special_req_charges,
                    COALESCE(aml.price_subtotal, 0.0) AS sub_total,
                    COALESCE(pt.spec_invoice_weight, 0.0) AS wt_pc,
                    COALESCE(aml.quantity, 0.0) * COALESCE(pt.spec_invoice_weight, 0.0) AS total_wt,
                    COALESCE(rates.igst_rate, 0.0) + COALESCE(rates.cgst_rate, 0.0) + COALESCE(rates.sgst_rate, 0.0) AS gst_rate,
                    COALESCE(aml.price_subtotal, 0.0) * (COALESCE(rates.cgst_rate, 0.0) / 100.0) AS cgst,
                    COALESCE(aml.price_subtotal, 0.0) * (COALESCE(rates.sgst_rate, 0.0) / 100.0) AS sgst,
                    COALESCE(aml.price_subtotal, 0.0) * (COALESCE(rates.igst_rate, 0.0) / 100.0) AS igst,
                    ROUND((COALESCE(aml.price_subtotal, 0.0) / COALESCE(NULLIF(am.amount_untaxed, 0.0), 1.0) * COALESCE({other_select}, 0.0))::numeric, 2)::double precision AS other_charges,
                    COALESCE(aml.price_subtotal, 0.0) 
                      + (COALESCE(aml.price_subtotal, 0.0) * (COALESCE(rates.cgst_rate, 0.0) + COALESCE(rates.sgst_rate, 0.0) + COALESCE(rates.igst_rate, 0.0)) / 100.0)
                      + ROUND((COALESCE(aml.price_subtotal, 0.0) / COALESCE(NULLIF(am.amount_untaxed, 0.0), 1.0) * COALESCE({special_select}, 0.0))::numeric, 2)::double precision
                      + ROUND((COALESCE(aml.price_subtotal, 0.0) / COALESCE(NULLIF(am.amount_untaxed, 0.0), 1.0) * COALESCE({other_select}, 0.0))::numeric, 2)::double precision AS grand_total,
                    {trans_id_select} AS transporter_id,
                    {trans_name_select} AS transporter_name,
                    sp_ship.mode_of_transport AS mode_of_transport,
                    {veh_type_select} AS vehicle_type,
                    sp_ship.motor_registration_no AS vehicle_no,
                    {dist_select} AS distance,
                    sp_ship.lr_no_rr_no AS lr_rr_doc_no,
                    {eway_select} AS eway_bill_no,
                    COALESCE(am.ref, am.narration) AS remark
                FROM account_move_line aml
                JOIN account_move am ON aml.move_id = am.id
                LEFT JOIN res_partner rp ON am.partner_id = rp.id
                LEFT JOIN product_product pp ON aml.product_id = pp.id
                LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
                LEFT JOIN casting_metal_grade cmg ON pt.spec_metal_name_id = cmg.id
                LEFT JOIN casting_metal_group cmg_grp ON pt.spec_metal_group = cmg_grp.id
                LEFT JOIN casting_metal_group cmg_grp_old ON pt.metal_group = cmg_grp_old.id
                LEFT JOIN casting_component cc ON pt.component_id = cc.id
                LEFT JOIN (
                    SELECT DISTINCT aml_lnk.move_id, sol_lnk.order_id
                    FROM sale_order_line_invoice_rel rel
                    JOIN sale_order_line sol_lnk ON rel.order_line_id = sol_lnk.id
                    JOIN account_move_line aml_lnk ON rel.invoice_line_id = aml_lnk.id
                ) so_link ON am.id = so_link.move_id
                LEFT JOIN sale_order so ON so_link.order_id = so.id
                LEFT JOIN (
                    SELECT DISTINCT ON (sp.sale_id) sp.sale_id, sp.mode_of_transport, sp.motor_registration_no, sp.lr_no_rr_no
                    FROM stock_picking sp
                    JOIN stock_picking_type spt ON sp.picking_type_id = spt.id
                    WHERE sp.state = 'done' AND spt.code IN ('internal', 'outgoing')
                    ORDER BY sp.sale_id, sp.date_done DESC
                ) sp_ship ON so.id = sp_ship.sale_id
                LEFT JOIN (
                    SELECT
                        rel_t.account_move_line_id AS aml_id,
                        SUM(CASE WHEN t.name->>'en_US' ILIKE '%IGST%' THEN t.amount ELSE 0.0 END) AS igst_rate,
                        SUM(CASE WHEN t.name->>'en_US' ILIKE '%CGST%' THEN t.amount ELSE 0.0 END) AS cgst_rate,
                        SUM(CASE WHEN t.name->>'en_US' ILIKE '%SGST%' THEN t.amount ELSE 0.0 END) AS sgst_rate
                    FROM account_move_line_account_tax_rel rel_t
                    JOIN account_tax t ON rel_t.account_tax_id = t.id
                    GROUP BY rel_t.account_move_line_id
                ) rates ON aml.id = rates.aml_id
                WHERE am.move_type = 'out_invoice'
                  AND aml.display_type = 'product'
                  AND (
                      -- Linked to an internal picking or transfer
                      EXISTS (
                          SELECT 1 FROM stock_picking sp
                          JOIN stock_picking_type spt ON sp.picking_type_id = spt.id
                          WHERE sp.sale_id = so.id AND spt.code = 'internal'
                      )
                      OR
                      -- Or is in a Stock Transfer / Delivery Challan Journal
                      am.journal_id IN (
                          SELECT id FROM account_journal 
                          WHERE code IN ('ST', 'DC', 'CHALLAN', 'STOCK') 
                             OR name->>'en_US' ILIKE '%transfer%' 
                             OR name->>'en_US' ILIKE '%challan%'
                      )
                  )
            );
        """)
