# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingFurnaceLiningReport(models.Model):
    _name = 'casting.furnace.lining.report'
    _description = 'Furnace Lining Report'
    _auto = False
    _order = 'from_date desc, furnace_id desc'

    sequence = fields.Char(string='Sr No', readonly=True)
    furnace_id = fields.Many2one('casting.furnace', string='Furnace', readonly=True)
    from_date = fields.Date(string='From Date', readonly=True)
    to_date = fields.Date(string='To Date', readonly=True)
    life_of_lining = fields.Integer(string='Life of Lining', readonly=True)
    no_of_heat_done = fields.Integer(string='No of Heat Done', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_furnace_lining_report;
            CREATE OR REPLACE VIEW casting_furnace_lining_report AS (
                WITH group_assigned AS (
                    SELECT
                        id,
                        furnace_id,
                        date,
                        life_of_lining,
                        new_lining,
                        SUM(CASE WHEN new_lining = TRUE THEN 1 ELSE 0 END) OVER (
                            PARTITION BY furnace_id 
                            ORDER BY date ASC, id ASC
                        ) AS lining_group_id
                    FROM casting_melting_entry
                )
                SELECT
                    ROW_NUMBER() OVER (ORDER BY furnace_id ASC, lining_group_id DESC) AS id,
                    ROW_NUMBER() OVER (ORDER BY furnace_id ASC, lining_group_id DESC)::TEXT AS sequence,
                    furnace_id,
                    MIN(date) AS from_date,
                    MAX(date) AS to_date,
                    COALESCE(MAX(life_of_lining), 0) AS life_of_lining,
                    COUNT(id) AS no_of_heat_done
                FROM group_assigned
                GROUP BY furnace_id, lining_group_id
            );
        """)
