# -*- coding: utf-8 -*-
from odoo import fields, models, api

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    sand_ok = fields.Boolean(string='Sand Product')
    sand_category = fields.Selection([
        ('molding', 'Molding Sand'),
        ('core', 'Coal Core Sand'),
        ('shell_core', 'Shell Core Sand'),
    ], string='Sand Category', default='molding')
    sand_supplier_id = fields.Many2one(
        'res.partner',
        string='Sand Supplier',
        domain="[('supplier_ok', '=', True)]",
    )
    density = fields.Float(string='Density', default=2.50)
    gread = fields.Char(string='Grain Fineness Number (GFN)')
    status_sand = fields.Selection([
        ('block', 'Block'),
        ('unblock', 'UnBlock')
    ], string='Sand Status', default='unblock')
    sand_filter = fields.Selection([
        ('all', 'All'),
        ('block', 'Block'),
        ('unblock', 'UnBlock')
    ], string='Sand Status Filter', default='unblock', store=False)

    # Relational details for sand details
    sand_line_ids = fields.One2many('casting.sand.type.line', 'sand_type_id', string='Materials')
    all_sand_ids = fields.Many2many(
        'product.template',
        compute='_compute_all_sand_ids',
        string='All Sand Records'
    )

    @api.depends('sand_filter')
    def _compute_all_sand_ids(self):
        for record in self:
            domain = [('sand_ok', '=', True)]
            if record.sand_filter == 'block':
                domain.append(('status_sand', '=', 'block'))
            elif record.sand_filter == 'unblock':
                domain.append(('status_sand', '=', 'unblock'))
            record.all_sand_ids = self.env['product.template'].search(domain)

class CastingSandTypeLegacy(models.Model):
    _name = 'casting.sand.type'
    _description = 'Legacy Sand Type Master'
    name = fields.Char(string='Name')
    sand_category = fields.Selection([
        ('molding', 'Molding'),
        ('core', 'Coal Core'),
        ('shell_core', 'Shell Core'),
    ], string='Category')
    density = fields.Float(string='Density')
    status = fields.Selection([('block', 'Block'), ('unblock', 'Unblock')], string='Status')

