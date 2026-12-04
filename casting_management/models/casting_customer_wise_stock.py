# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingCustomerWiseStock(models.Model):
    _name = 'casting.customer.wise.stock'
    _description = 'Customer Wise Stock Breakup'
    _auto = False
    _order = 'partner_id'

    partner_id = fields.Many2one('res.partner', string='Customer Name', readonly=True)
    opening_kg = fields.Float(string='Opening Stock (KG)', readonly=True)
    prod_kg = fields.Float(string='Production (KG)', readonly=True)
    rej_kg = fields.Float(string='Inhouse Rejection (KG)', readonly=True)
    rej_percent = fields.Float(string='Inhouse Rejection (%)', readonly=True)
    party_rej_kg = fields.Float(string='Party Rejection (KG)', readonly=True)
    party_rej_percent = fields.Float(string='Party Rejection (%)', readonly=True)
    transfer_kg = fields.Float(string='Stock Transfer (KG)', readonly=True)
    dispatch_kg = fields.Float(string='Dispatched (KG)', readonly=True)
    balance_kg = fields.Float(string='Balanced Stock (KG)', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_customer_wise_stock;
            CREATE OR REPLACE VIEW casting_customer_wise_stock AS (
                WITH product_customer_map AS (
                    SELECT 
                        pp.id AS product_id,
                        pt.id AS pt_id,
                        COALESCE(
                            (SELECT sol.order_partner_id FROM sale_order_line sol WHERE sol.product_id = pp.id ORDER BY sol.id DESC LIMIT 1),
                            (SELECT sm.partner_id FROM stock_move sm WHERE sm.product_id = pp.id AND sm.partner_id IS NOT NULL ORDER BY sm.id DESC LIMIT 1)
                        ) AS partner_id
                    FROM product_template pt
                    JOIN product_product pp ON pp.product_tmpl_id = pt.id
                    WHERE pt.casting_ok = true
                ),
                prod_stats AS (
                    SELECT sm.product_id, SUM(sm.quantity) AS qty
                    FROM stock_move sm
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage = 'production'
                      AND sl_dest.usage = 'internal'
                    GROUP BY sm.product_id
                ),
                inw_stats AS (
                    SELECT sm.product_id, SUM(sm.quantity) AS qty
                    FROM stock_move sm
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage = 'supplier'
                      AND sl_dest.usage = 'internal'
                    GROUP BY sm.product_id
                ),
                rej_stats AS (
                    SELECT sm.product_id, SUM(sm.quantity) AS qty
                    FROM stock_move sm
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage = 'internal'
                      AND sm.scrap_id IS NOT NULL
                    GROUP BY sm.product_id
                ),
                prej_stats AS (
                    SELECT sm.product_id, SUM(sm.quantity) AS qty
                    FROM stock_move sm
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage = 'customer'
                      AND sl_dest.usage = 'internal'
                    GROUP BY sm.product_id
                ),
                trsf_stats AS (
                    SELECT sm.product_id, SUM(sm.quantity) AS qty
                    FROM stock_move sm
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage = 'internal'
                      AND sl_dest.usage = 'transit'
                    GROUP BY sm.product_id
                ),
                disp_stats AS (
                    SELECT sm.product_id, SUM(sm.quantity) AS qty
                    FROM stock_move sm
                    JOIN stock_location sl_src ON sm.location_id = sl_src.id
                    JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                    WHERE sm.state = 'done'
                      AND sl_src.usage = 'internal'
                      AND sl_dest.usage = 'customer'
                    GROUP BY sm.product_id
                ),
                balance_stats AS (
                    SELECT 
                        pp.product_tmpl_id AS pt_id,
                        SUM(COALESCE(sq.quantity, 0.0)) AS qty
                    FROM stock_quant sq
                    JOIN product_product pp ON sq.product_id = pp.id
                    JOIN stock_location sl ON sq.location_id = sl.id
                    WHERE sl.usage = 'internal'
                    GROUP BY pp.product_tmpl_id
                )
                SELECT
                    pcm.partner_id AS id,
                    pcm.partner_id AS partner_id,
                    
                    SUM(
                        (COALESCE(rej.qty, 0.0) + COALESCE(disp.qty, 0.0) + COALESCE(bal.qty, 0.0) - COALESCE(prod.qty, 0.0))
                        * COALESCE(pt.spec_after_fettling_weight, 0.0)
                    ) AS opening_kg,
                    
                    SUM(COALESCE(prod.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0)) AS prod_kg,
                    SUM(COALESCE(rej.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0)) AS rej_kg,
                    
                    CASE 
                        WHEN SUM(COALESCE(prod.qty, 0.0) + COALESCE(inw.qty, 0.0)) > 0 
                        THEN (SUM(COALESCE(rej.qty, 0.0)) / SUM(COALESCE(prod.qty, 0.0) + COALESCE(inw.qty, 0.0)) * 100.0)
                        ELSE 0.0 
                    END AS rej_percent,
                    
                    SUM(COALESCE(prej.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0)) AS party_rej_kg,
                    
                    CASE 
                        WHEN SUM(COALESCE(prod.qty, 0.0) + COALESCE(inw.qty, 0.0)) > 0 
                        THEN (SUM(COALESCE(prej.qty, 0.0)) / SUM(COALESCE(prod.qty, 0.0) + COALESCE(inw.qty, 0.0)) * 100.0)
                        ELSE 0.0 
                    END AS party_rej_percent,
                    
                    SUM(COALESCE(trsf.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0)) AS transfer_kg,
                    SUM(COALESCE(disp.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0)) AS dispatch_kg,
                    SUM(COALESCE(bal.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0)) AS balance_kg
                    
                FROM product_template pt
                JOIN product_product pp ON pp.product_tmpl_id = pt.id
                JOIN product_customer_map pcm ON pcm.product_id = pp.id
                LEFT JOIN prod_stats prod ON prod.product_id = pp.id
                LEFT JOIN inw_stats inw ON inw.product_id = pp.id
                LEFT JOIN rej_stats rej ON rej.product_id = pp.id
                LEFT JOIN prej_stats prej ON prej.product_id = pp.id
                LEFT JOIN trsf_stats trsf ON trsf.product_id = pp.id
                LEFT JOIN disp_stats disp ON disp.product_id = pp.id
                LEFT JOIN balance_stats bal ON bal.pt_id = pt.id
                WHERE pcm.partner_id IS NOT NULL
                GROUP BY pcm.partner_id
            );
        """)
