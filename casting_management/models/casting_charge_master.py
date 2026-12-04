# -*- coding: utf-8 -*-
from odoo import fields, models, api
from odoo.exceptions import ValidationError


class CastingChargeMaster(models.Model):
    _name = 'casting.charge.master'
    _description = 'Charge Master'
    _order = 'name'

    name = fields.Char(string='Charge Name', required=True)
    metal_grade_id = fields.Many2one(
        'casting.metal.grade', 
        string='Select Metal Grade', 
        required=True, 
        domain="[('status', '=', 'unblock')]"
    )
    derive_from_id = fields.Many2one(
        'casting.charge.master', 
        string='Derive From',
        domain="[('metal_grade_id', '=', metal_grade_id), ('id', '!=', id)]"
    )
    is_default = fields.Boolean(string='Is Default', default=False)

    # Line relationships
    charging_line_ids = fields.One2many(
        'casting.charge.master.line', 
        'charge_master_id', 
        string='Charging Materials'
    )
    reclaim_line_ids = fields.One2many(
        'casting.charge.master.reclaim.line', 
        'charge_master_id', 
        string='Reclaim Materials'
    )

    # Computed fields for the KPI dashboard
    total_charging_qty = fields.Float(
        string='Total Charging Qty', 
        compute='_compute_totals', 
        store=True
    )
    total_reclaim_qty = fields.Float(
        string='Total Reclaim Qty', 
        compute='_compute_totals', 
        store=True
    )
    total_qty = fields.Float(
        string='Total Weight', 
        compute='_compute_totals', 
        store=True
    )
    diff_qty = fields.Float(
        string='Difference', 
        compute='_compute_totals', 
        store=True
    )

    @api.depends('charging_line_ids.usage_qty', 'reclaim_line_ids.reclaim_percentage')
    def _compute_totals(self):
        for record in self:
            total_charging = sum(record.charging_line_ids.mapped('usage_qty'))
            total_reclaim = sum(record.reclaim_line_ids.mapped('reclaim_percentage'))
            total = total_charging + total_reclaim
            record.total_charging_qty = total_charging
            record.total_reclaim_qty = total_reclaim
            record.total_qty = total
            record.diff_qty = 100.0 - total if total else 0.0

    @api.onchange('derive_from_id')
    def _onchange_derive_from_id(self):
        if self.derive_from_id:
            # Copy charging lines
            charging_lines = []
            for line in self.derive_from_id.charging_line_ids:
                charging_lines.append((0, 0, {
                    'product_id': line.product_id.id,
                    'usage_qty': line.usage_qty,
                    'exclude_consumption': line.exclude_consumption,
                }))
            self.charging_line_ids = [(5, 0, 0)] + charging_lines

            # Copy reclaim lines
            reclaim_lines = []
            for line in self.derive_from_id.reclaim_line_ids:
                reclaim_lines.append((0, 0, {
                    'foundry_return_id': line.foundry_return_id.id,
                    'reclaim_percentage': line.reclaim_percentage,
                }))
            self.reclaim_line_ids = [(5, 0, 0)] + reclaim_lines

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for record in records:
            if record.is_default:
                record._set_only_default()
        return records

    def write(self, vals):
        res = super().write(vals)
        if vals.get('is_default'):
            for record in self:
                record._set_only_default()
        return res

    def _set_only_default(self):
        self.ensure_one()
        if self.is_default and self.metal_grade_id:
            others = self.search([
                ('metal_grade_id', '=', self.metal_grade_id.id),
                ('id', '!=', self.id),
                ('is_default', '=', True)
            ])
            if others:
                others.write({'is_default': False})


class CastingChargeMasterLine(models.Model):
    _name = 'casting.charge.master.line'
    _description = 'Charge Master Line (Charging Materials)'
    _order = 'id'

    charge_master_id = fields.Many2one(
        'casting.charge.master', 
        string='Charge Master', 
        ondelete='cascade', 
        required=True
    )
    product_id = fields.Many2one(
        'product.template', 
        string='Charging Material', 
        required=True, 
        domain="[('charging_material', '=', True)]"
    )
    usage_qty = fields.Float(string='Usage per 100 KG', required=True)
    exclude_consumption = fields.Boolean(string='Exclude in Consumption', default=False)


class CastingChargeMasterReclaimLine(models.Model):
    _name = 'casting.charge.master.reclaim.line'
    _description = 'Charge Master Reclaim Line (Reclaim Materials)'
    _order = 'id'

    charge_master_id = fields.Many2one(
        'casting.charge.master', 
        string='Charge Master', 
        ondelete='cascade', 
        required=True
    )
    foundry_return_id = fields.Many2one(
        'product.template', 
        string='Foundry Return', 
        required=True,
        domain="[('charging_material', '=', True)]"
    )
    reclaim_percentage = fields.Float(string='Reclaim Per 100 KG', required=True)
