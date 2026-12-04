# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingHeatTreatmentCycle(models.Model):
    _name = 'casting.heat.treatment.cycle'
    _description = 'Heat Treatment Cycle'
    _order = 'name'

    name = fields.Char(string='Cycle', required=True)
    description = fields.Text(string='Description')

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Cycle"
