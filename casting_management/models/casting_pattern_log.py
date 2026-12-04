# -*- coding: utf-8 -*-
from odoo import fields, models, api

class CastingPatternLog(models.Model):
    _name = 'casting.pattern.log'
    _description = 'Pattern Status Log'
    _order = 'apply_date desc, id desc'

    pattern_tmpl_id = fields.Many2one('product.template', string='Pattern Code', domain="[('pattern_ok', '=', True)]", required=True)
    pattern_code = fields.Char(related='pattern_tmpl_id.default_code', string='Pattern Code', readonly=True, store=True)
    apply_date = fields.Date(string='Apply Date', default=fields.Date.context_today, required=True)
    status = fields.Selection([
        ('active', 'Active'),
        ('inactive', 'Inactive')
    ], string='Status', required=True)
    reason = fields.Text(string='Reason')


# class ProductTemplate(models.Model):
#     _inherit = 'product.template'
# 
#     reason_pattern_change = fields.Char(string='Reason for Status Change')
# 
#     def write(self, vals):
#         if 'status_pattern' in vals:
#             for record in self:
#                 if record.status_pattern != vals['status_pattern']:
#                     self.env['casting.pattern.log'].create({
#                         'pattern_tmpl_id': record.id,
#                         'apply_date': fields.Date.context_today(self),
#                         'status': vals['status_pattern'],
#                         'reason': vals.get('reason_pattern_change') or record.reason_pattern_change or 'Status updated via Form View',
#                     })
#         return super(ProductTemplate, self).write(vals)

