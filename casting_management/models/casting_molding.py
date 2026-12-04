# -*- coding: utf-8 -*-
from odoo import fields, models, api

class CastingSandGroup(models.Model):
    _name = 'casting.sand.group'
    _description = 'Sand Group'
    _order = 'name'

    name = fields.Char(string='Group Name', required=True)

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Sand Group"


class CastingSandTypeLine(models.Model):
    _name = 'casting.sand.type.line'
    _description = 'Sand Type Detail Line'

    sand_type_id = fields.Many2one('product.template', string='Sand Type', ondelete='cascade', domain="[('sand_ok', '=', True)]")
    material_id = fields.Many2one('product.template', string='Material', required=True, domain="[('molding_material', '=', True)]")
    item_code = fields.Char(related='material_id.default_code', string='Item Code', readonly=True)
    usage_per_100_kg = fields.Float(string='Usage per 100 KG', required=True)
    group_id = fields.Many2one('casting.sand.group', string='Group')
    group_name = fields.Char(related='group_id.name', string='Group', readonly=True)
    exclude_consumption = fields.Boolean(string='Exclude in Sand Consumption', default=False)

class PatternChillLine(models.Model):
    _name = 'pattern.chill.line'
    _description = 'Pattern Chill Line'

    pattern_id = fields.Many2one('product.template', string='Pattern', ondelete='cascade', domain="[('pattern_ok', '=', True)]")
    chill_id = fields.Many2one('product.template', string='Chill', domain="[('chill_ok', '=', True)]")
    qty = fields.Float(string='Qty')
    size = fields.Char(string='Size')
    is_bottom = fields.Boolean(string='Is Bottom', default=False)

    @api.onchange('chill_id')
    def _onchange_chill_id(self):
        if self.chill_id:
            self.size = self.chill_id.chill_size

class PatternSprueLine(models.Model):
    _name = 'pattern.sprue.line'
    _description = 'Pattern Sprue Line'

    pattern_id = fields.Many2one('product.template', string='Pattern', ondelete='cascade', domain="[('pattern_ok', '=', True)]")
    qty = fields.Float(string='Qty')
    size = fields.Char(string='Size')
    item_name = fields.Char(string='Item Name')
    is_bottom = fields.Boolean(string='Is Bottom', default=False)

class PatternRunnerLine(models.Model):
    _name = 'pattern.runner.line'
    _description = 'Pattern Runner Line'

    pattern_id = fields.Many2one('product.template', string='Pattern', ondelete='cascade', domain="[('pattern_ok', '=', True)]")
    qty = fields.Float(string='Qty')
    size = fields.Char(string='Size')
    item_name = fields.Char(string='Item Name')
    is_bottom = fields.Boolean(string='Is Bottom', default=False)

class PatternInGateLine(models.Model):
    _name = 'pattern.ingate.line'
    _description = 'Pattern InGate Line'

    pattern_id = fields.Many2one('product.template', string='Pattern', ondelete='cascade', domain="[('pattern_ok', '=', True)]")
    qty = fields.Float(string='Qty')
    size = fields.Char(string='Size')
    item_name = fields.Char(string='Item Name')
    is_bottom = fields.Boolean(string='Is Bottom', default=False)

class PatternRiserLine(models.Model):
    _name = 'pattern.riser.line'
    _description = 'Pattern Riser Line'

    pattern_id = fields.Many2one('product.template', string='Pattern', ondelete='cascade', domain="[('pattern_ok', '=', True)]")
    qty = fields.Float(string='Qty')
    size = fields.Char(string='Size')
    item_name = fields.Char(string='Item Name')
    is_bottom = fields.Boolean(string='Is Bottom', default=False)

class PatternConsumableLine(models.Model):
    _name = 'pattern.consumable.line'
    _description = 'Pattern Consumable Line'

    pattern_id = fields.Many2one('product.template', string='Pattern', ondelete='cascade', domain="[('pattern_ok', '=', True)]")
    qty = fields.Float(string='Qty')
    size = fields.Char(string='Size')
    item_name = fields.Char(string='Item Name')
    is_bottom = fields.Boolean(string='Is Bottom', default=False)


class CastingMoldLine(models.Model):
    _name = 'casting.mold.line'
    _description = 'Mold Line Master'
    _order = 'name'

    name = fields.Char(string='Mold Line Name', required=True)
    sand_type_ids = fields.Many2many(
        'product.template',
        'casting_mold_line_casting_sand_type_rel',
        'casting_mold_line_id',
        'casting_sand_type_id',
        string='Sand Type',
        domain="[('sand_ok', '=', True)]",
        required=True
    )
    moldbox_set_ids = fields.Many2many('casting.moldbox.set', string='Default MoldBox Set', required=True)
    description = fields.Text(string='Description')
    no_of_mold = fields.Float(string='No of Mold')
    mold_time = fields.Float(string='Per Hour', default=1.0)
    max_production = fields.Float(string='Max Production per Shift')
    max_pattern_change = fields.Float(string='Max Pattern Change per Shift')
    status = fields.Selection([
        ('block', 'Block'),
        ('unblock', 'UnBlock')
    ], string='Status', default='unblock')
    status_filter = fields.Selection([
        ('all', 'All'),
        ('block', 'Block'),
        ('unblock', 'UnBlock')
    ], string='Status Filter', default='unblock', store=False)

    all_mold_line_ids = fields.Many2many(
        'casting.mold.line',
        compute='_compute_all_mold_line_ids',
        string='All Mold Lines'
    )

    @api.depends('status_filter')
    def _compute_all_mold_line_ids(self):
        for record in self:
            domain = []
            if record.status_filter == 'block':
                domain.append(('status', '=', 'block'))
            elif record.status_filter == 'unblock':
                domain.append(('status', '=', 'unblock'))
            record.all_mold_line_ids = self.search(domain)

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Mold Line Master"



class CastingMoldingProcess(models.Model):
    _name = 'casting.molding.process'
    _description = 'Molding Process Master'
    _order = 'code'

    code = fields.Char(string='Process Code', required=True, copy=False, default=lambda self: self._get_next_code())
    name = fields.Char(string='Process Name', required=True)
    short_code = fields.Char(string='Short Code')
    mold_line_id = fields.Many2one('casting.mold.line', string='Mold Line')
    report_short_code = fields.Char(string='Report Short Code')

    
    remarks = fields.Text(string='Remarks')

    all_process_ids = fields.Many2many(
        'casting.molding.process',
        compute='_compute_all_process_ids',
        string='All Molding Processes'
    )

    def _compute_all_process_ids(self):
        all_procs = self.search([])
        for record in self:
            record.all_process_ids = all_procs

    @api.model
    def _get_next_code(self):
        max_code = 0
        records = self.search([])
        for rec in records:
            try:
                val = int(rec.code)
                if val > max_code:
                    max_code = val
            except (ValueError, TypeError):
                pass
        return str(max_code + 1).zfill(5)

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Molding Process Master"


class CastingCoat(models.Model):
    _name = 'casting.coat'
    _description = 'Coat Master'
    _order = 'code'

    code = fields.Char(string='Coat Code', required=True, copy=False, default=lambda self: self._get_next_code())
    name = fields.Char(string='Coat Name', required=True)
    short_code = fields.Char(string='Short Code')
    remarks = fields.Text(string='Remarks')

    all_coat_ids = fields.Many2many(
        'casting.coat',
        compute='_compute_all_coat_ids',
        string='All Coats'
    )

    def _compute_all_coat_ids(self):
        all_coats = self.search([])
        for record in self:
            record.all_coat_ids = all_coats

    @api.model
    def _get_next_code(self):
        max_code = 0
        records = self.search([])
        for rec in records:
            try:
                val = int(rec.code)
                if val > max_code:
                    max_code = val
            except (ValueError, TypeError):
                pass
        return str(max_code + 1).zfill(5)

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Coat Master"


