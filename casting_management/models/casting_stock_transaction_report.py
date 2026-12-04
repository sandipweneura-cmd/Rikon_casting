# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingStockTransactionReport(models.Model):
    _name = 'casting.stock.transaction.report'
    _description = 'Stock Transaction Report'
    _auto = False
    _order = 'date desc, id desc'

    sr_no = fields.Char(string='Sr. No.', readonly=True)
    date = fields.Date(string='Date', readonly=True)
    action = fields.Char(string='Action', readonly=True)
    ref_no = fields.Char(string='Ref. No.', readonly=True)
    partner_id = fields.Many2one('res.partner', string='Party Name', readonly=True)
    stock_qty = fields.Float(string='Stock Qty', readonly=True, digits=(16, 3))
    inward_qty = fields.Float(string='Inward Qty', readonly=True, digits=(16, 3))
    outward_qty = fields.Float(string='Outward', readonly=True, digits=(16, 3))
    balance_qty = fields.Float(string='Balance', readonly=True, digits=(16, 3))
    product_tmpl_id = fields.Many2one('product.template', string='Item Name', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_stock_transaction_report;
            CREATE OR REPLACE VIEW casting_stock_transaction_report AS (
                SELECT
                    sm.id AS id,
                    ROW_NUMBER() OVER (ORDER BY sm.date DESC, sm.id DESC)::TEXT AS sr_no,
                    CAST(sm.date AS DATE) AS date,
                    COALESCE(spt.name->>'en_US', 'Internal Transfer') AS action,
                    sm.reference AS ref_no,
                    sp.partner_id AS partner_id,
                    -- Stock Qty (balance before this transaction)
                    (
                        SUM(
                            (CASE WHEN sl_dest.usage = 'internal' THEN sm.quantity ELSE 0.0 END) - 
                            (CASE WHEN sl_src.usage = 'internal' THEN sm.quantity ELSE 0.0 END)
                        ) OVER (
                            PARTITION BY sm.product_id 
                            ORDER BY sm.date, sm.id
                        ) - (
                            (CASE WHEN sl_dest.usage = 'internal' THEN sm.quantity ELSE 0.0 END) - 
                            (CASE WHEN sl_src.usage = 'internal' THEN sm.quantity ELSE 0.0 END)
                        )
                    ) AS stock_qty,
                    CASE WHEN sl_dest.usage = 'internal' THEN sm.quantity ELSE 0.0 END AS inward_qty,
                    CASE WHEN sl_src.usage = 'internal' THEN sm.quantity ELSE 0.0 END AS outward_qty,
                    -- Running Balance Qty
                    SUM(
                        (CASE WHEN sl_dest.usage = 'internal' THEN sm.quantity ELSE 0.0 END) - 
                        (CASE WHEN sl_src.usage = 'internal' THEN sm.quantity ELSE 0.0 END)
                    ) OVER (
                        PARTITION BY sm.product_id 
                        ORDER BY sm.date, sm.id
                    ) AS balance_qty,
                    pp.product_tmpl_id AS product_tmpl_id
                FROM stock_move sm
                JOIN product_product pp ON sm.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                JOIN stock_location sl_src ON sm.location_id = sl_src.id
                JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                LEFT JOIN stock_picking sp ON sm.picking_id = sp.id
                LEFT JOIN stock_picking_type spt ON sp.picking_type_id = spt.id
                WHERE sm.state = 'done'
                  AND pt.active = true
            );
        """)
