# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError

class CastingVerifyBoqWizard(models.TransientModel):
    _name = 'casting.verify.boq.wizard'
    _description = 'Verify BOQ Stock Wizard'

    production_id = fields.Many2one(
        'casting.molding.production',
        string='Molding Production',
        readonly=True,
    )
    line_ids = fields.One2many(
        'casting.verify.boq.wizard.line',
        'wizard_id',
        string='BOQ Lines',
    )


    def action_save(self):
        self.ensure_one()
        # Save the selected lots to Mold Production record
        lines = []
        for line in self.line_ids:
            if not line.lot_id:
                raise UserError(_("Please select a Lot/Batch number for all core items."))
            lines.append((0, 0, {
                'product_id': line.product_id.id,
                'lot_id': line.lot_id.id if line.lot_id else False,
                'qty_per_mold': line.qty_per_mold,
                'consumed_qty': line.consumed_qty,
            }))
        self.production_id.write({
            'core_consumption_ids': [(5, 0, 0)] + lines
        })
        return {'type': 'ir.actions.act_window_close'}


class CastingVerifyBoqWizardLine(models.TransientModel):
    _name = 'casting.verify.boq.wizard.line'
    _description = 'Verify BOQ Stock Wizard Line'

    wizard_id = fields.Many2one(
        'casting.verify.boq.wizard',
        ondelete='cascade',
    )
    product_id = fields.Many2one(
        'product.product',
        string='Item',
        readonly=True,
    )
    item_name = fields.Char(
        string='Item Name',
        readonly=True,
    )
    item_code = fields.Char(
        string='Item Code',
        readonly=True,
    )
    qty_per_mold = fields.Char(
        string='Qty per casting',
        readonly=True,
    )
    lot_id = fields.Many2one(
        'stock.lot', string='Lot/Batch',
        domain="[('product_id', '=', product_id)]"
    )
    avail_stock = fields.Float(
        string='Avail Stock',
        compute='_compute_avail_stock',
        readonly=True,
    )
    consumed_qty = fields.Float(
        string='Consumed Qty',
        readonly=True,
    )

    @api.depends('product_id', 'lot_id')
    def _compute_avail_stock(self):
        for line in self:
            if line.product_id:
                if line.lot_id:
                    quants = self.env['stock.quant'].search([
                        ('product_id', '=', line.product_id.id),
                        ('lot_id', '=', line.lot_id.id),
                        ('location_id.usage', '=', 'internal')
                    ])
                    line.avail_stock = sum(q.quantity for q in quants)
                else:
                    line.avail_stock = line.product_id.qty_available
            else:
                line.avail_stock = 0.0

    def action_split_lot(self):
        self.ensure_one()
        split_wizard = self.env['casting.verify.boq.lot.split.wizard'].create({
            'wizard_line_id': self.id,
            'target_qty': self.consumed_qty,
            'line_ids': [(0, 0, {
                'lot_id': self.lot_id.id if self.lot_id else False,
                'qty': self.consumed_qty
            })]
        })
        return {
            'name': 'Split Lot Consumption',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.verify.boq.lot.split.wizard',
            'view_mode': 'form',
            'res_id': split_wizard.id,
            'target': 'new',
            'views': [[False, 'form']],
        }


class CastingVerifyBoqLotSplitWizard(models.TransientModel):
    _name = 'casting.verify.boq.lot.split.wizard'
    _description = 'Split BOQ Lot Wizard'

    wizard_line_id = fields.Many2one('casting.verify.boq.wizard.line', string='Parent Wizard Line')
    product_id = fields.Many2one('product.product', string='Product', related='wizard_line_id.product_id', readonly=True)
    target_qty = fields.Float(string='Total Consumed Qty to Deduct', readonly=True)
    line_ids = fields.One2many('casting.verify.boq.lot.split.wizard.line', 'split_wizard_id', string='Split Lines')

    def action_confirm(self):
        self.ensure_one()
        total_split = sum(l.qty for l in self.line_ids)
        if abs(total_split - self.target_qty) > 0.001:
            raise UserError(_("The sum of split quantities (%s) must equal the total consumed quantity (%s).") % (total_split, self.target_qty))

        for l in self.line_ids:
            if not l.lot_id:
                raise UserError(_("Please select a Lot/Batch number for all lines."))
            if l.qty <= 0.0:
                raise UserError(_("Quantity must be greater than zero."))

        parent_wizard = self.wizard_line_id.wizard_id
        original_item_name = self.wizard_line_id.item_name
        original_item_code = self.wizard_line_id.item_code
        original_qty_per_mold = self.wizard_line_id.qty_per_mold
        original_product = self.wizard_line_id.product_id
        
        self.wizard_line_id.unlink()

        for l in self.line_ids:
            self.env['casting.verify.boq.wizard.line'].create({
                'wizard_id': parent_wizard.id,
                'product_id': original_product.id,
                'item_name': original_item_name,
                'item_code': original_item_code,
                'qty_per_mold': original_qty_per_mold,
                'lot_id': l.lot_id.id,
                'consumed_qty': l.qty,
            })

        return {
            'name': 'Consumption Detail',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.verify.boq.wizard',
            'view_mode': 'form',
            'res_id': parent_wizard.id,
            'target': 'new',
            'views': [[False, 'form']],
        }


class CastingVerifyBoqLotSplitWizardLine(models.TransientModel):
    _name = 'casting.verify.boq.lot.split.wizard.line'
    _description = 'Split BOQ Lot Wizard Line'

    split_wizard_id = fields.Many2one('casting.verify.boq.lot.split.wizard', ondelete='cascade')
    lot_id = fields.Many2one('stock.lot', string='Lot/Batch')
    qty = fields.Float(string='Consumed Qty', default=0.0)
    avail_stock = fields.Float(string='Avail Stock', compute='_compute_avail_stock', readonly=True)

    @api.depends('lot_id', 'split_wizard_id.product_id')
    def _compute_avail_stock(self):
        for line in self:
            product = line.split_wizard_id.product_id
            if product and line.lot_id:
                quants = self.env['stock.quant'].search([
                    ('product_id', '=', product.id),
                    ('lot_id', '=', line.lot_id.id),
                    ('location_id.usage', '=', 'internal')
                ])
                line.avail_stock = sum(q.quantity for q in quants)
            else:
                line.avail_stock = 0.0
