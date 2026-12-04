# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingFoundryReturn(models.Model):
    _name = 'casting.foundry.return'
    _description = 'Foundry Return Master'
    _order = 'code, name'

    code = fields.Char(string='Item Code', required=True)
    name = fields.Char(string='Item Name', required=True)
    
    # Unit of measure: Many2one to uom.uom
    casting_uom_id = fields.Many2one('uom.uom', string='Unit of Measure', required=True)
    
    # Metal Group
    metal_group = fields.Many2one('casting.metal.group', string='Metal Group')
    
    # Metal Grade
    applicable_grade_ids = fields.Many2many(
        'casting.metal.grade',
        'casting_foundry_return_metal_grade_rel',
        'return_id',
        'grade_id',
        string='Metal Grade',
        domain="[('status', '=', 'unblock')]"
    )
    
    # Right side fields
    item_group_id = fields.Many2one('casting.supplier.group', string='Item Group', domain="[('status', '=', 'Active')]")
    item_subgroup_id = fields.Many2one('casting.supplier.subgroup', string='Item Subgroup', domain="[('status', '=', 'Active'), ('group_id', '=', item_group_id)]")
    item_type_id = fields.Many2one('casting.supplier.type', string='Item Type', domain="[('status', '=', 'Active')]")
    remarks = fields.Text(string='Remarks')
    color_code_id = fields.Many2one('casting.color.code', string='Color Code')
    return_type = fields.Selection([
        ('rr', 'RR'),
        ('back_to_furnace', 'Back To Furnace'),
        ('ingot', 'Ingot')
    ], string='Return Type', default='rr')
