# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingColorCode(models.Model):
    _name = 'casting.color.code'
    _description = 'Color Code'
    _order = 'name'

    name = fields.Char(string='Color Code', required=True)
