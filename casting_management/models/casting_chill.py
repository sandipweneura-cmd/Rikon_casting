# -*- coding: utf-8 -*-
from odoo import fields, models, api

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    chill_ok = fields.Boolean(string='Chill Product')
    chill_size = fields.Char(string='Chill Size')

class CastingChillLegacy(models.Model):
    _name = 'casting.chill'
    _description = 'Legacy Chill Master'
    name = fields.Char(string='Name')
    code = fields.Char(string='Code')
    size = fields.Char(string='Size')
    remarks = fields.Text(string='Remarks')
