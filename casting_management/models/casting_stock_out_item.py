# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingStockOutItem(models.Model):
    _name = 'casting.stock.out.item'
    _description = 'Stock Out Items Report'
    _auto = False
    _order = 'item_name'

    product_tmpl_id = fields.Many2one('product.template', string='Item Name', readonly=True)
    item_name = fields.Char(string='Item Name', readonly=True)
    item_code = fields.Char(string='Item Code', readonly=True)
    uom_id = fields.Many2one('uom.uom', string='UOM', readonly=True)
    stock = fields.Float(string='Stock', readonly=True, digits=(16, 3))
    safety_stock = fields.Float(string='Safety Stock', readonly=True, digits=(16, 3))
    pending_po_qty = fields.Float(string='Pending PO Qty', readonly=True, digits=(16, 3))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_stock_out_item;
            CREATE OR REPLACE VIEW casting_stock_out_item AS (
                WITH
                -- Calculate current stock from internal locations
                stock_stats AS (
                    SELECT
                        pp.product_tmpl_id AS pt_id,
                        SUM(COALESCE(sq.quantity, 0.0)) AS qty
                    FROM stock_quant sq
                    JOIN product_product pp ON sq.product_id = pp.id
                    JOIN stock_location sl ON sq.location_id = sl.id
                    WHERE sl.usage = 'internal'
                    GROUP BY pp.product_tmpl_id
                ),
                -- Calculate pending PO qty (qty ordered but not yet received)
                po_stats AS (
                    SELECT
                        pp.product_tmpl_id AS pt_id,
                        SUM(GREATEST(0.0, pol.product_qty - pol.qty_received)) AS pending_qty
                    FROM purchase_order_line pol
                    JOIN purchase_order po ON pol.order_id = po.id
                    JOIN product_product pp ON pol.product_id = pp.id
                    WHERE po.state IN ('draft', 'sent', 'to approve', 'purchase')
                    GROUP BY pp.product_tmpl_id
                )
                SELECT
                    pt.id AS id,
                    pt.id AS product_tmpl_id,
                    pt.name->>'en_US' AS item_name,
                    pt.default_code AS item_code,
                    pt.uom_id AS uom_id,
                    COALESCE(ss.qty, 0.0) AS stock,
                    COALESCE(NULLIF(pt.min_stock_level, 0.0), pt.spec_safety_stock, 0.0) AS safety_stock,
                    COALESCE(pos.pending_qty, 0.0) AS pending_po_qty
                FROM product_template pt
                LEFT JOIN stock_stats ss ON ss.pt_id = pt.id
                LEFT JOIN po_stats pos ON pos.pt_id = pt.id
                WHERE pt.active = true
                  AND COALESCE(ss.qty, 0.0) < COALESCE(NULLIF(pt.min_stock_level, 0.0), pt.spec_safety_stock, 0.0)
            );
        """)
