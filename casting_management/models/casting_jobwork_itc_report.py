# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingJobworkItcReport(models.Model):
    _name = 'casting.jobwork.itc.report'
    _description = 'ITC Report'
    _auto = False
    _order = 'challan_date desc, id desc'

    gstin = fields.Char(string='GSTIN of Job Worker (JW)*', readonly=True)
    state = fields.Char(string='State (in case of unregistered JW)*', readonly=True)
    jw_type = fields.Char(string="Job Worker's Type", readonly=True)
    challan_no = fields.Char(string='Challan No', readonly=True)
    challan_date = fields.Date(string='Challan Date', readonly=True)
    goods_type = fields.Char(string='Type of goods', readonly=True)
    description = fields.Char(string='Description of Goods', readonly=True)
    uqc = fields.Char(string='Unique Quantity Code (UQC)*', readonly=True)
    qty = fields.Float(string='Quantity', readonly=True, digits=(16, 2))
    taxable_value = fields.Float(string='Taxable (in Rupees)', readonly=True, digits=(16, 2))
    igst = fields.Float(string='IGST', readonly=True, digits=(16, 2))
    cgst = fields.Float(string='CGST', readonly=True, digits=(16, 2))
    sgst = fields.Float(string='SGST', readonly=True, digits=(16, 2))
    cess = fields.Float(string='Cess', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_jobwork_itc_report;
            CREATE OR REPLACE VIEW casting_jobwork_itc_report AS (
                SELECT
                    sm.id AS id,
                    rp.vat AS gstin,
                    rcs.name AS state,
                    CASE 
                        WHEN rp.vat IS NOT NULL AND LENGTH(TRIM(rp.vat)) >= 15 THEN 'Registered'
                        ELSE 'Unregistered'
                    END AS jw_type,
                    sp.name AS challan_no,
                    CAST(sp.date_done AS DATE) AS challan_date,
                    'Inputs' AS goods_type,
                    pt.name->>'en_US' AS description,
                    CASE 
                        WHEN uom.name->>'en_US' ILIKE '%kg%' THEN 'KGS'
                        WHEN uom.name->>'en_US' ILIKE '%kilogram%' THEN 'KGS'
                        WHEN uom.name->>'en_US' ILIKE '%box%' THEN 'BOX'
                        WHEN uom.name->>'en_US' ILIKE '%pcs%' THEN 'NOS'
                        WHEN uom.name->>'en_US' ILIKE '%pc%' THEN 'NOS'
                        WHEN uom.name->>'en_US' ILIKE '%unit%' THEN 'UNT'
                        ELSE 'NOS'
                    END AS uqc,
                    COALESCE(sm.quantity, 0.0) AS qty,
                    COALESCE(sm.quantity, 0.0) * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS taxable_value,
                    0.0 AS igst,
                    0.0 AS cgst,
                    0.0 AS sgst,
                    0.0 AS cess
                FROM stock_move sm
                JOIN product_product pp ON sm.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                JOIN stock_location sl_src ON sm.location_id = sl_src.id
                JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                LEFT JOIN stock_picking sp ON sm.picking_id = sp.id
                LEFT JOIN res_partner rp ON sp.partner_id = rp.id
                LEFT JOIN res_country_state rcs ON rp.state_id = rcs.id
                LEFT JOIN uom_uom uom ON pt.uom_id = uom.id
                WHERE sm.state = 'done'
                  AND sl_src.usage = 'internal'
                  AND sl_dest.usage = 'production'
            );
        """)
