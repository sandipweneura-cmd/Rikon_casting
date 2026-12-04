# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingEquipmentParetoReport(models.Model):
    _name = 'casting.equipment.pareto.report'
    _description = 'Equipment Pareto Analysis'
    _auto = False
    _order = 'total_bd_duration desc, id asc'

    sr_no = fields.Integer(string='SrNo', readonly=True)
    equipment_name = fields.Char(string='Equipment Name', readonly=True)
    total_bd_duration = fields.Float(string='Total B.D. Duration (min)', readonly=True, digits=(16, 2))
    cumulative_percentage = fields.Float(string='Cumulative B.D. (%)', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_equipment_pareto_report;
            CREATE OR REPLACE VIEW casting_equipment_pareto_report AS (
                WITH equipment_breakdowns AS (
                    SELECT
                        ce.id AS machine_id,
                        ce.name AS equipment_name,
                        SUM(
                            CASE 
                                WHEN r.breakdown_hours IS NOT NULL AND r.breakdown_hours LIKE '%:%' THEN
                                    (COALESCE(NULLIF(REGEXP_REPLACE(SPLIT_PART(r.breakdown_hours, ':', 1), '[^0-9]', '', 'g'), ''), '0')::float * 60.0) +
                                    COALESCE(NULLIF(REGEXP_REPLACE(SPLIT_PART(r.breakdown_hours, ':', 2), '[^0-9]', '', 'g'), ''), '0')::float
                                ELSE 0.0
                            END
                        ) AS total_bd_duration
                    FROM casting_breakdown_resolve r
                    JOIN casting_breakdown_entry b ON r.breakdown_id = b.id
                    JOIN casting_equipment ce ON b.equipment_name_id = ce.id
                    WHERE r.state = 'registered'
                    GROUP BY ce.id, ce.name
                    HAVING SUM(
                        CASE 
                            WHEN r.breakdown_hours IS NOT NULL AND r.breakdown_hours LIKE '%:%' THEN
                                (COALESCE(NULLIF(REGEXP_REPLACE(SPLIT_PART(r.breakdown_hours, ':', 1), '[^0-9]', '', 'g'), ''), '0')::float * 60.0) +
                                COALESCE(NULLIF(REGEXP_REPLACE(SPLIT_PART(r.breakdown_hours, ':', 2), '[^0-9]', '', 'g'), ''), '0')::float
                            ELSE 0.0
                        END
                    ) > 0
                ),
                ranked_breakdowns AS (
                    SELECT
                        machine_id,
                        equipment_name,
                        total_bd_duration,
                        SUM(total_bd_duration) OVER (ORDER BY total_bd_duration DESC, machine_id) AS cumulative_bd,
                        SUM(total_bd_duration) OVER () AS total_sum
                    FROM equipment_breakdowns
                )
                SELECT
                    machine_id AS id,
                    ROW_NUMBER() OVER (ORDER BY total_bd_duration DESC, machine_id) AS sr_no,
                    equipment_name,
                    total_bd_duration,
                    ROUND((cumulative_bd / NULLIF(total_sum, 0.0) * 100.0)::numeric, 2)::double precision AS cumulative_percentage
                FROM ranked_breakdowns
            );
        """)
