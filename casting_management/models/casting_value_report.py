# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingValueReport(models.Model):
    _name = 'casting.value.report'
    _description = 'Casting Value Report'
    _auto = False
    _order = 'id desc'

    product_tmpl_id = fields.Many2one('product.template', string='Casting Name', readonly=True)
    item_code = fields.Char(string='Casting Code', readonly=True)
    pattern_code = fields.Char(string='Pattern Code', readonly=True)
    opening_kg = fields.Float(string='Opening Stock (KG)', readonly=True)
    opening_qty = fields.Float(string='Opening Stock Qty', readonly=True)
    prod_kg = fields.Float(string='Production (KG)', readonly=True)
    rate = fields.Float(string='Rate', readonly=True)
    prod_qty = fields.Float(string='Production Qty', readonly=True)
    prod_value = fields.Float(string='Production Value', readonly=True)
    inward_kg = fields.Float(string='Casting Inward (KG)', readonly=True)
    inward_qty = fields.Float(string='Casting Inward Qty', readonly=True)
    inward_value = fields.Float(string='Casting Inward Value', readonly=True)
    rej_kg = fields.Float(string='Rejection (KG)', readonly=True)
    rej_qty = fields.Float(string='Rejection Qty', readonly=True)
    rej_value = fields.Float(string='Rejection Value', readonly=True)
    rej_percent = fields.Float(string='Rejection (%)', readonly=True)
    party_rej_kg = fields.Float(string='Party Rejection (KG)', readonly=True)
    party_rej_qty = fields.Float(string='Party Rejection Qty', readonly=True)
    party_rej_value = fields.Float(string='Party Rejection Value', readonly=True)
    party_rej_percent = fields.Float(string='Party Rejection (%)', readonly=True)
    transfer_kg = fields.Float(string='Stock Transfer (KG)', readonly=True)
    transfer_qty = fields.Float(string='Stock Transfer Qty', readonly=True)
    transfer_value = fields.Float(string='Stock Transfer Value', readonly=True)
    dispatch_kg = fields.Float(string='Dispatched (KG)', readonly=True)
    dispatch_qty = fields.Float(string='Dispatched Qty', readonly=True)
    dispatch_value = fields.Float(string='Dispatched Value', readonly=True)
    balance_kg = fields.Float(string='Balanced Stock (KG)', readonly=True)
    balance_qty = fields.Float(string='Balanced Stock Qty', readonly=True)
    balance_value = fields.Float(string='Balanced Stock Value', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_value_report;
            CREATE OR REPLACE VIEW casting_value_report AS (
                WITH prod_stats AS (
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
                    pt.id AS id,
                    pt.id AS product_tmpl_id,
                    pt.default_code AS item_code,
                    pat.default_code AS pattern_code,
                    
                    -- Opening Stock calculation
                    (
                        COALESCE(bal.qty, 0.0) - (COALESCE(prod.qty, 0.0) + COALESCE(inw.qty, 0.0) + COALESCE(prej.qty, 0.0) - COALESCE(rej.qty, 0.0) - COALESCE(trsf.qty, 0.0) - COALESCE(disp.qty, 0.0))
                    ) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS opening_kg,
                    
                    (
                        COALESCE(bal.qty, 0.0) - (COALESCE(prod.qty, 0.0) + COALESCE(inw.qty, 0.0) + COALESCE(prej.qty, 0.0) - COALESCE(rej.qty, 0.0) - COALESCE(trsf.qty, 0.0) - COALESCE(disp.qty, 0.0))
                    ) AS opening_qty,
                    
                    COALESCE(prod.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS prod_kg,
                    COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS rate,
                    COALESCE(prod.qty, 0.0) AS prod_qty,
                    COALESCE(prod.qty, 0.0) * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS prod_value,
                    
                    COALESCE(inw.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS inward_kg,
                    COALESCE(inw.qty, 0.0) AS inward_qty,
                    COALESCE(inw.qty, 0.0) * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS inward_value,
                    
                    COALESCE(rej.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS rej_kg,
                    COALESCE(rej.qty, 0.0) AS rej_qty,
                    COALESCE(rej.qty, 0.0) * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS rej_value,
                    
                    CASE 
                        WHEN (COALESCE(prod.qty, 0.0) + COALESCE(inw.qty, 0.0)) > 0 
                        THEN (COALESCE(rej.qty, 0.0) / (COALESCE(prod.qty, 0.0) + COALESCE(inw.qty, 0.0)) * 100.0)
                        ELSE 0.0 
                    END AS rej_percent,
                    
                    COALESCE(prej.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS party_rej_kg,
                    COALESCE(prej.qty, 0.0) AS party_rej_qty,
                    COALESCE(prej.qty, 0.0) * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS party_rej_value,
                    
                    CASE 
                        WHEN (COALESCE(prod.qty, 0.0) + COALESCE(inw.qty, 0.0)) > 0 
                        THEN (COALESCE(prej.qty, 0.0) / (COALESCE(prod.qty, 0.0) + COALESCE(inw.qty, 0.0)) * 100.0)
                        ELSE 0.0 
                    END AS party_rej_percent,
                    
                    COALESCE(trsf.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS transfer_kg,
                    COALESCE(trsf.qty, 0.0) AS transfer_qty,
                    COALESCE(trsf.qty, 0.0) * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS transfer_value,
                    
                    COALESCE(disp.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS dispatch_kg,
                    COALESCE(disp.qty, 0.0) AS dispatch_qty,
                    COALESCE(disp.qty, 0.0) * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS dispatch_value,
                    
                    COALESCE(bal.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0) AS balance_kg,
                    COALESCE(bal.qty, 0.0) AS balance_qty,
                    COALESCE(bal.qty, 0.0) * COALESCE((SELECT value::numeric FROM jsonb_each_text(pp.standard_price) LIMIT 1), 0.0) AS balance_value
                    
                FROM product_template pt
                JOIN product_product pp ON pp.product_tmpl_id = pt.id
                LEFT JOIN product_template pat ON pt.pattern_id = pat.id
                LEFT JOIN prod_stats prod ON prod.product_id = pp.id
                LEFT JOIN inw_stats inw ON inw.product_id = pp.id
                LEFT JOIN rej_stats rej ON rej.product_id = pp.id
                LEFT JOIN prej_stats prej ON prej.product_id = pp.id
                LEFT JOIN trsf_stats trsf ON trsf.product_id = pp.id
                LEFT JOIN disp_stats disp ON disp.product_id = pp.id
                LEFT JOIN balance_stats bal ON bal.pt_id = pt.id
                WHERE pt.casting_ok = true
            );
        """)

