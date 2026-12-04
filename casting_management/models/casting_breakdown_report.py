# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingBreakdownReport(models.Model):
    _name = 'casting.breakdown.report'
    _description = 'Breakdown Report'
    _auto = False
    _order = 'month desc'

    sr_no = fields.Integer(string='SrNo', readonly=True)
    month = fields.Date(string='Month', readonly=True)
    total_bd_time = fields.Float(string='Total B.D. Time (min)', readonly=True, digits=(16, 2))
    total_productive_time = fields.Float(string='Total Productive Time (min)', readonly=True, digits=(16, 2))
    breakdown_rate = fields.Float(string='Breakdown (%)', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_breakdown_report;
            CREATE OR REPLACE VIEW casting_breakdown_report AS (
                WITH resolve_minutes AS (
                    SELECT
                        r.id,
                        b.occurred_date AS date,
                        date_trunc('month', b.occurred_date)::date AS month,
                        CASE 
                            WHEN r.breakdown_hours IS NOT NULL AND r.breakdown_hours LIKE '%:%' THEN
                                (COALESCE(NULLIF(REGEXP_REPLACE(SPLIT_PART(r.breakdown_hours, ':', 1), '[^0-9]', '', 'g'), ''), '0')::float * 60.0) +
                                COALESCE(NULLIF(REGEXP_REPLACE(SPLIT_PART(r.breakdown_hours, ':', 2), '[^0-9]', '', 'g'), ''), '0')::float
                            ELSE 0.0
                        END AS bd_min
                    FROM casting_breakdown_resolve r
                    JOIN casting_breakdown_entry b ON r.breakdown_id = b.id
                    WHERE r.state = 'registered' AND b.occurred_date IS NOT NULL
                ),
                monthly_bd AS (
                    SELECT
                        month,
                        SUM(bd_min) AS total_bd_time
                    FROM resolve_minutes
                    GROUP BY month
                )
                SELECT
                    ROW_NUMBER() OVER (ORDER BY m.month DESC) AS id,
                    ROW_NUMBER() OVER (ORDER BY m.month DESC) AS sr_no,
                    m.month,
                    m.total_bd_time,
                    GREATEST(0.0, (24 * 60 * 30) - m.total_bd_time) AS total_productive_time,
                    ROUND((
                        CASE WHEN (24 * 60 * 30) > 0 
                             THEN (m.total_bd_time / (24 * 60 * 30)::float * 100.0)
                             ELSE 0.0 
                        END
                    )::numeric, 2)::double precision AS breakdown_rate
                FROM monthly_bd m
            );
        """)
