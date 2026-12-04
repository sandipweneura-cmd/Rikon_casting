# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingMttrMtbfReport(models.Model):
    _name = 'casting.mttr.mtbf.report'
    _description = 'MTTR MTBF MTTF Report'
    _auto = False
    _order = 'month desc'

    sr_no = fields.Integer(string='SrNo', readonly=True)
    month = fields.Date(string='Month', readonly=True)
    total_bd_time = fields.Float(string='Total B.D. Time (min)', readonly=True, digits=(16, 2))
    bd_count = fields.Integer(string='No Of B.D. Occurred', readonly=True)
    total_productive_time = fields.Float(string='Total Productive Time (min)', readonly=True, digits=(16, 2))
    mttr = fields.Float(string='MTTR', readonly=True, digits=(16, 2))
    mtbf = fields.Float(string='MTBF', readonly=True, digits=(16, 2))
    mttf = fields.Float(string='MTTF', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_mttr_mtbf_report;
            CREATE OR REPLACE VIEW casting_mttr_mtbf_report AS (
                WITH bd_entries AS (
                    SELECT
                        b.id AS breakdown_id,
                        date_trunc('month', b.occurred_date)::date AS month,
                        COALESCE(
                            (
                                SELECT 
                                    CASE 
                                        WHEN r.breakdown_hours IS NOT NULL AND r.breakdown_hours LIKE '%:%' THEN
                                            (COALESCE(NULLIF(REGEXP_REPLACE(SPLIT_PART(r.breakdown_hours, ':', 1), '[^0-9]', '', 'g'), ''), '0')::float * 60.0) +
                                            COALESCE(NULLIF(REGEXP_REPLACE(SPLIT_PART(r.breakdown_hours, ':', 2), '[^0-9]', '', 'g'), ''), '0')::float
                                        ELSE 0.0
                                    END
                                FROM casting_breakdown_resolve r
                                WHERE r.breakdown_id = b.id AND r.state = 'registered'
                                LIMIT 1
                            ), 0.0
                        ) AS bd_min
                    FROM casting_breakdown_entry b
                    WHERE b.occurred_date IS NOT NULL AND b.state IN ('registered', 'resolved')
                ),
                monthly_stats AS (
                    SELECT
                        month,
                        SUM(bd_min) AS total_bd_time,
                        COUNT(breakdown_id) AS bd_count
                    FROM bd_entries
                    GROUP BY month
                )
                SELECT
                    ROW_NUMBER() OVER (ORDER BY m.month DESC) AS id,
                    ROW_NUMBER() OVER (ORDER BY m.month DESC) AS sr_no,
                    m.month,
                    m.total_bd_time,
                    m.bd_count,
                    GREATEST(0.0, (24 * 60 * 30) - m.total_bd_time) AS total_productive_time,
                    ROUND((
                        CASE WHEN m.bd_count > 0 THEN m.total_bd_time / m.bd_count::float ELSE 0.0 END
                    )::numeric, 2)::double precision AS mttr,
                    ROUND((
                        CASE WHEN m.bd_count > 0 THEN (24 * 60 * 30)::float / m.bd_count::float ELSE 0.0 END
                    )::numeric, 2)::double precision AS mtbf,
                    ROUND((
                        CASE WHEN m.bd_count > 0 THEN GREATEST(0.0, (24 * 60 * 30) - m.total_bd_time) / m.bd_count::float ELSE 0.0 END
                    )::numeric, 2)::double precision AS mttf
                FROM monthly_stats m
            );
        """)
