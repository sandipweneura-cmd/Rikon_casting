# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingAvgPurchaseRate(models.Model):
    _name = 'casting.avg.purchase.rate'
    _description = 'Average Purchase Rate'
    _auto = False
    _order = 'sr_no'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    product_tmpl_id = fields.Many2one('product.template', string='Item Name', readonly=True)
    item_code = fields.Char(string='Item Code', readonly=True)
    item_type_id = fields.Many2one('casting.supplier.type', string='Item Type', readonly=True)
    qty = fields.Float(string='Qty', readonly=True)
    casting_uom_id = fields.Many2one('uom.uom', string='UOM', readonly=True)
    rate = fields.Float(string='Rate', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_avg_purchase_rate;
            CREATE OR REPLACE VIEW casting_avg_purchase_rate AS (
                SELECT
                    pt.id AS id,
                    ROW_NUMBER() OVER (ORDER BY pt.name) AS sr_no,
                    pt.id AS product_tmpl_id,
                    COALESCE(pt.code, pt.default_code) AS item_code,
                    pt.item_type_id AS item_type_id,
                    COALESCE(purchased.qty, 0.0) AS qty,
                    COALESCE(pt.casting_uom_id, pt.uom_id) AS casting_uom_id,
                    COALESCE(purchased.avg_rate, 0.0) AS rate
                FROM product_template pt
                LEFT JOIN (
                    SELECT 
                        pp.product_tmpl_id,
                        SUM(pol.product_qty) AS qty,
                        CASE 
                            WHEN SUM(pol.product_qty) > 0 THEN SUM(pol.price_subtotal) / SUM(pol.product_qty)
                            ELSE 0.0
                        END AS avg_rate
                    FROM purchase_order_line pol
                    JOIN purchase_order po ON pol.order_id = po.id
                    JOIN product_product pp ON pol.product_id = pp.id
                    WHERE po.state IN ('purchase', 'done')
                    GROUP BY pp.product_tmpl_id
                ) purchased ON purchased.product_tmpl_id = pt.id
            );
        """)
