# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError

class CastingMoldingCoreLotWizard(models.TransientModel):
    _name = 'casting.molding.core.lot.wizard'
    _description = 'Select Molding Core Lot'

    line_id = fields.Many2one('casting.molding.core.consumption', string='Consumption Line', required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', related='line_id.product_id', string='Core Box Name', readonly=True)
    product_variant_id = fields.Many2one('product.product', compute='_compute_product_variant_id', string='Product Variant')
    
    lot_id = fields.Many2one(
        'stock.lot', string='Lot/Batch Number',
        domain="[('product_id', '=', product_variant_id)]"
    )
    qty_available = fields.Float(string='Available in Lot', compute='_compute_qty_available')

    @api.depends('product_id')
    def _compute_product_variant_id(self):
        for rec in self:
            rec.product_variant_id = rec.product_id.id if rec.product_id else False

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

    def action_apply(self):
        self.ensure_one()
        if not self.lot_id:
            raise UserError(_("Please select a Lot/Batch Number before applying."))
        self.line_id.write({
            'lot_id': self.lot_id.id
        })
        return {'type': 'ir.actions.act_window_close'}
