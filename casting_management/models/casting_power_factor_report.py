# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingPowerFactorReport(models.Model):
    _name = 'casting.power.factor.report'
    _description = 'Power Factor Report'
    _auto = False
    _order = 'date desc, id'

    sequence_display = fields.Char(string='SrNo', readonly=True)
    date = fields.Date(string='Date', readonly=True)
    starting_kwh = fields.Float(string='Starting KWH', readonly=True, digits=(16, 2))
    ending_kwh = fields.Float(string='Ending KWH', readonly=True, digits=(16, 2))
    starting_kvah = fields.Float(string='Starting KVAH', readonly=True, digits=(16, 2))
    ending_kvah = fields.Float(string='Ending KVAH', readonly=True, digits=(16, 2))
    active_power = fields.Float(string='Active Power Consumed (KWH)', readonly=True, digits=(16, 2))
    apparent_power = fields.Float(string='Apparent Power Consumed (KVAH)', readonly=True, digits=(16, 2))
    power_factor = fields.Float(string='Power Factor', readonly=True, digits=(16, 4))
    type = fields.Selection([
        ('furnace', 'Furnace'),
        ('auxillary', 'Auxillary'),
        ('vf1', 'VF-1')
    ], string='Source', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_power_factor_report;
            CREATE OR REPLACE VIEW casting_power_factor_report AS (
                SELECT
                    ROW_NUMBER() OVER (ORDER BY date DESC, type, line_id) AS id,
                    ROW_NUMBER() OVER (ORDER BY date DESC, type, line_id)::TEXT AS sequence_display,
                    date,
                    start_unit_kwh AS starting_kwh,
                    end_unit_kwh AS ending_kwh,
                    starting_kvah,
                    ending_kvah,
                    diff_unit_kwh AS active_power,
                    consumed_kvah AS apparent_power,
                    (CASE WHEN consumed_kvah > 0.0 THEN diff_unit_kwh / consumed_kvah ELSE 0.0 END) AS power_factor,
                    type
                FROM (
                    SELECT id AS line_id, 'furnace' AS type, date, start_unit_kwh, end_unit_kwh, starting_kvah, ending_kvah, diff_unit_kwh, consumed_kvah FROM casting_power_consumption_furnace_line
                    UNION ALL
                    SELECT id AS line_id, 'auxillary' AS type, date, start_unit_kwh, end_unit_kwh, starting_kvah, ending_kvah, diff_unit_kwh, consumed_kvah FROM casting_power_consumption_auxillary_line
                    UNION ALL
                    SELECT id AS line_id, 'vf1' AS type, date, start_unit_kwh, end_unit_kwh, starting_kvah, ending_kvah, diff_unit_kwh, consumed_kvah FROM casting_power_consumption_vf1_line
                ) combined
            );
        """)
