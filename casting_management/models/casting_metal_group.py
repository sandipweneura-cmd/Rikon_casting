# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingMetalGroup(models.Model):
    _name = 'casting.metal.group'
    _description = 'Casting Metal Group'
    _order = 'name'

    name = fields.Char(string='Metal Group', required=True)

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Metal Group"
