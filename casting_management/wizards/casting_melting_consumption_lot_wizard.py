# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError

class CastingMeltingConsumptionLotWizard(models.TransientModel):
    _name = 'casting.melting.consumption.lot.wizard'
    _description = 'Select Melting Consumption Lot'

    line_id = fields.Many2one('casting.melting.consumption.line', string='Consumption Line', required=True, ondelete='cascade')
    raw_material_id = fields.Many2one('product.template', related='line_id.raw_material_id', string='Raw Material', readonly=True)
    product_variant_id = fields.Many2one('product.product', compute='_compute_product_variant_id', string='Product Variant')
    
    lot_id = fields.Many2one(
        'stock.lot', string='Lot/Batch Number',
        domain="[('product_id', '=', product_variant_id)]"
    )
    qty_available = fields.Float(string='Available in Lot', compute='_compute_qty_available')
    
    # New fields for Batch Wise Stock list selection
    wizard_line_ids = fields.One2many('casting.melting.consumption.lot.wizard.line', 'wizard_id', string='Lots')
    total_stock = fields.Float(string='Total Stock', compute='_compute_totals')
    total_qty = fields.Float(string='Total Qty', compute='_compute_totals')

    @api.depends('raw_material_id')
    def _compute_product_variant_id(self):
        for rec in self:
            rec.product_variant_id = rec.raw_material_id.product_variant_id.id if rec.raw_material_id else False

    @api.depends('lot_id', 'product_variant_id')
    def _compute_qty_available(self):
        for rec in self:
            if rec.product_variant_id and rec.lot_id:
                quants = self.env['stock.quant'].search([
                    ('product_id', '=', rec.product_variant_id.id),
                    ('lot_id', '=', rec.lot_id.id),
                    ('location_id.usage', '=', 'internal')
                ])
                rec.qty_available = sum(q.quantity for q in quants)
            else:
                rec.qty_available = 0.0

    @api.depends('wizard_line_ids.batch_stock', 'wizard_line_ids.consumption_qty')
    def _compute_totals(self):
        for rec in self:
            rec.total_stock = sum(line.batch_stock for line in rec.wizard_line_ids)
            rec.total_qty = sum(line.consumption_qty for line in rec.wizard_line_ids)

    @api.model_create_multi
    def create(self, vals_list):
        wizards = super(CastingMeltingConsumptionLotWizard, self).create(vals_list)
        for wizard in wizards:
            product_template = wizard.line_id.raw_material_id
            if product_template:
                product_variant = product_template.product_variant_id
                if product_variant:
                    quants = self.env['stock.quant'].search([
                        ('product_id', '=', product_variant.id),
                        ('location_id.usage', '=', 'internal'),
                        ('lot_id', '!=', False)
                    ])
                    lot_stock = {}
                    for q in quants:
                        lot_stock[q.lot_id] = lot_stock.get(q.lot_id, 0.0) + q.quantity
                    
                    lines = []
                    for lot, stock in lot_stock.items():
                        if stock > 0.0:
                            is_current = (wizard.line_id.lot_id == lot)
                            lines.append((0, 0, {
                                'lot_id': lot.id,
                                'batch_stock': stock,
                                'consumption_qty': wizard.line_id.consumption_qty if is_current else 0.0
                            }))
                    
                    if wizard.line_id.lot_id and wizard.line_id.lot_id not in lot_stock:
                        lines.append((0, 0, {
                            'lot_id': wizard.line_id.lot_id.id,
                            'batch_stock': 0.0,
                            'consumption_qty': wizard.line_id.consumption_qty
                        }))

                    if lines:
                        wizard.write({'wizard_line_ids': lines})
        return wizards

    def action_apply(self):
        self.ensure_one()
        active_lines = self.wizard_line_ids.filtered(lambda l: l.consumption_qty > 0.0)
        if not active_lines:
            raise UserError(_("Please enter a consumption quantity for at least one batch."))
        
        # Update the original line with the first active batch line
        first_line = active_lines[0]
        self.line_id.write({
            'lot_id': first_line.lot_id.id,
            'consumption_qty': first_line.consumption_qty
        })
        
        # If there are more active batch lines, create new consumption lines under the same melting_id
        if len(active_lines) > 1 and self.line_id.melting_id:
            melting = self.line_id.melting_id
            new_lines_vals = []
            for extra_line in active_lines[1:]:
                new_lines_vals.append({
                    'melting_id': melting.id,
                    'raw_material_id': self.line_id.raw_material_id.id,
                    'ratio': self.line_id.ratio,
                    'is_metal_charge': self.line_id.is_metal_charge,
                    'lot_id': extra_line.lot_id.id,
                    'consumption_qty': extra_line.consumption_qty,
                })
            self.env['casting.melting.consumption.line'].create(new_lines_vals)
            
        return {'type': 'ir.actions.act_window_close'}


class CastingMeltingConsumptionLotWizardLine(models.TransientModel):
    _name = 'casting.melting.consumption.lot.wizard.line'
    _description = 'Select Melting Consumption Lot Line'

    wizard_id = fields.Many2one('casting.melting.consumption.lot.wizard', ondelete='cascade')
    lot_id = fields.Many2one('stock.lot', string='Batch/GRN No', readonly=True)
    batch_stock = fields.Float(string='Batch Stock', readonly=True)
    consumption_qty = fields.Float(string='ConsumptionQty')
