# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingTransaction(models.Model):
    _name = 'casting.transaction'
    _description = 'Casting Transaction'
    _auto = False
    _order = 'date desc, id desc'

    sr_no = fields.Integer(string='Sr. No.', readonly=True)
    product_id = fields.Many2one('product.product', string='Product', readonly=True)
    product_tmpl_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    date = fields.Date(string='Date', readonly=True)
    action = fields.Char(string='Action', readonly=True)
    ref_no = fields.Char(string='Ref. No.', readonly=True)
    partner_id = fields.Many2one('res.partner', string='Party Name', readonly=True)
    stock_qty = fields.Float(string='Stock Qty', readonly=True)
    inward_qty = fields.Float(string='Inward Qty', readonly=True)
    outward_qty = fields.Float(string='Outward Qty', readonly=True)
    balance_qty = fields.Float(string='Balance Qty', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_transaction;
            CREATE OR REPLACE VIEW casting_transaction AS (
                SELECT
                    sm.id AS id,
                    ROW_NUMBER() OVER (ORDER BY sm.date DESC, sm.id DESC) AS sr_no,
                    sm.product_id AS product_id,
                    pp.product_tmpl_id AS product_tmpl_id,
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
                    ) AS balance_qty
                FROM stock_move sm
                JOIN product_product pp ON sm.product_id = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                JOIN stock_location sl_src ON sm.location_id = sl_src.id
                JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                LEFT JOIN stock_picking sp ON sm.picking_id = sp.id
                LEFT JOIN stock_picking_type spt ON sp.picking_type_id = spt.id
                WHERE sm.state = 'done'
                  AND pt.casting_ok = true
            );
        """)
