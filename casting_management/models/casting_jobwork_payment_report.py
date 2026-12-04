# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingJobworkPaymentReport(models.Model):
    _name = 'casting.jobwork.payment.report'
    _description = 'Jobwork Payment Report'
    _auto = False
    _order = 'jo_date desc, id desc'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    supplier_name = fields.Char(string='Supplier Name', readonly=True)
    jo_no = fields.Char(string='JO NO', readonly=True)
    jo_date = fields.Date(string='JO Date', readonly=True)
    casting_code = fields.Char(string='Casting Code', readonly=True)
    casting_name = fields.Char(string='Casting Name', readonly=True)
    outward_qty = fields.Float(string='Outward Qty', readonly=True, digits=(16, 2))
    total_weight = fields.Float(string='Total Weight', readonly=True, digits=(16, 3))
    rate = fields.Float(string='Rate', readonly=True, digits=(16, 2))
    uom = fields.Char(string='UOM', readonly=True)
    payment_amount = fields.Float(string='Payment Amount', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_jobwork_payment_report;
            CREATE OR REPLACE VIEW casting_jobwork_payment_report AS (
                SELECT
                    pol.id AS id,
                    ROW_NUMBER() OVER (ORDER BY po.date_order DESC, pol.id DESC) AS sr_no,
                    rp.name AS supplier_name,
                    po.name AS jo_no,
                    CAST(po.date_order AS DATE) AS jo_date,
                    pt.default_code AS casting_code,
                    pt.name->>'en_US' AS casting_name,
                    COALESCE(pol.product_qty, 0.0) AS outward_qty,
                    COALESCE(pol.product_qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS total_weight,
                    COALESCE(pol.price_unit, 0.0) AS rate,
                    uom.name->>'en_US' AS uom,
                    COALESCE(pol.qty_invoiced, 0.0) * COALESCE(pol.price_unit, 0.0) AS payment_amount
                FROM purchase_order_line pol
                JOIN purchase_order po ON pol.order_id = po.id
                JOIN res_partner rp ON po.partner_id = rp.id
                JOIN product_product pp ON pol.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                LEFT JOIN uom_uom uom ON pol.product_uom_id = uom.id
                WHERE po.state IN ('purchase', 'done')
            );
        """)
