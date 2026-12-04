# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingLadleType(models.Model):
    _name = 'casting.ladle.type'
    _description = 'Ladle Type'
    _order = 'name'

    name = fields.Char(string='Ladle Type', required=True)

    def action_delete_record(self):
        self.ensure_one()
        self.unlink()


class CastingLadleMaster(models.Model):
    _name = 'casting.ladle.master'
    _description = 'Ladle Master'
    _order = 'name'

    code = fields.Char(string='Ladle Code', required=True)
    name = fields.Char(string='Ladle Name', required=True)
    max_cap = fields.Float(string='Max Cap(KG)', required=True)
    life_of_lining = fields.Integer(string='Life of Lining')
    type_id = fields.Many2one('casting.ladle.type', string='Type')
    remarks = fields.Text(string='Remarks')
