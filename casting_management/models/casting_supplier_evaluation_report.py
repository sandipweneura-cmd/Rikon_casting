# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingSupplierEvaluationReport(models.Model):
    _name = 'casting.supplier.evaluation.report'
    _description = 'Supplier Evaluation Report'
    _auto = False
    _order = 'total_marks desc, partner_id'

    sr_no = fields.Integer(string='SrNo', readonly=True)
    partner_id = fields.Many2one('res.partner', string='Supplier Name', readonly=True)
    delivery_marks = fields.Float(string='DeliveryMarks', readonly=True)
    quality_marks = fields.Float(string='QualityMarks', readonly=True)
    price_marks = fields.Float(string='PriceMarks', readonly=True)
    total_marks = fields.Float(string='TotalMarks', readonly=True)
    rank = fields.Selection([
        ('A', 'A'),
        ('B', 'B'),
        ('C', 'C'),
    ], string='Rank', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_supplier_evaluation_report;
            CREATE OR REPLACE VIEW casting_supplier_evaluation_report AS (
                SELECT
                    rp.id AS id,
                    ROW_NUMBER() OVER (ORDER BY rp.name) AS sr_no,
                    rp.id AS partner_id,
                    -- Delivery Marks (max 30): based on on-time delivery rate
                    ROUND(COALESCE(
                        30.0 * (CAST(ot.on_time_count AS NUMERIC) / NULLIF(ot.total_count, 0)), 
                        30.0
                    ), 2) AS delivery_marks,
                    -- Quality Marks (max 40): based on returns/rejections rate
                    ROUND(COALESCE(
                        40.0 * (1.0 - (CAST(q.returned_qty AS NUMERIC) / NULLIF(q.incoming_qty, 0))), 
                        40.0
                    ), 2) AS quality_marks,
                    -- Price Marks (max 30): default to 30.0
                    30.0 AS price_marks,
                    -- Total Marks (max 100)
                    ROUND(
                        COALESCE(30.0 * (CAST(ot.on_time_count AS NUMERIC) / NULLIF(ot.total_count, 0)), 30.0) +
                        COALESCE(40.0 * (1.0 - (CAST(q.returned_qty AS NUMERIC) / NULLIF(q.incoming_qty, 0))), 40.0) +
                        30.0,
                        2
                    ) AS total_marks,
                    -- Rank (A: 81-100, B: 71-80, C: 0-70)
                    CASE 
                        WHEN (
                            COALESCE(30.0 * (CAST(ot.on_time_count AS NUMERIC) / NULLIF(ot.total_count, 0)), 30.0) +
                            COALESCE(40.0 * (1.0 - (CAST(q.returned_qty AS NUMERIC) / NULLIF(q.incoming_qty, 0))), 40.0) +
                            30.0
                        ) >= 81.0 THEN 'A'
                        WHEN (
                            COALESCE(30.0 * (CAST(ot.on_time_count AS NUMERIC) / NULLIF(ot.total_count, 0)), 30.0) +
                            COALESCE(40.0 * (1.0 - (CAST(q.returned_qty AS NUMERIC) / NULLIF(q.incoming_qty, 0))), 40.0) +
                            30.0
                        ) >= 71.0 THEN 'B'
                        ELSE 'C'
                    END AS rank
                FROM res_partner rp
                LEFT JOIN (
                    -- Subquery for Quality Marks calculation
                    SELECT 
                        sp.partner_id,
                        SUM(sm.quantity) AS incoming_qty,
                        SUM(COALESCE(returns.qty, 0.0)) AS returned_qty
                    FROM stock_move sm
                    JOIN stock_picking sp ON sm.picking_id = sp.id
                    JOIN stock_picking_type spt ON sp.picking_type_id = spt.id
                    LEFT JOIN (
                        SELECT 
                            origin_returned_move_id,
                            SUM(quantity) AS qty
                        FROM stock_move
                        WHERE state = 'done' AND origin_returned_move_id IS NOT NULL
                        GROUP BY origin_returned_move_id
                    ) returns ON returns.origin_returned_move_id = sm.id
                    WHERE spt.code = 'incoming' AND sm.state = 'done'
                    GROUP BY sp.partner_id
                ) q ON q.partner_id = rp.id
                LEFT JOIN (
                    -- Subquery for Delivery Marks calculation (on-time rate)
                    SELECT 
                        sp.partner_id,
                        COUNT(*) FILTER (WHERE sp.date_done <= sp.date_deadline OR sp.date_deadline IS NULL) AS on_time_count,
                        COUNT(*) AS total_count
                    FROM stock_picking sp
                    JOIN stock_picking_type spt ON sp.picking_type_id = spt.id
                    WHERE sp.state = 'done' AND spt.code = 'incoming'
                    GROUP BY sp.partner_id
                ) ot ON ot.partner_id = rp.id
                WHERE rp.supplier_rank > 0
            );
        """)
