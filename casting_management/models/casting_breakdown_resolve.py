# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError
from datetime import datetime

def _get_time_selection(self=None):
    selection = []
    for h in range(24):
        hour_12 = h % 12
        if hour_12 == 0:
            hour_12 = 12
        period = "AM" if h < 12 else "PM"
        for m in (0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55):
            time_str = f"{str(hour_12).zfill(2)}:{str(m).zfill(2)} {period}"
            selection.append((time_str, time_str))
    return selection

class CastingBreakdownResolve(models.Model):
    _name = 'casting.breakdown.resolve'
    _description = 'Breakdown Resolve Entry'
    _order = 'resolved_date desc, id desc'

    name = fields.Char(string='Entry No', required=True, copy=False, readonly=True, index=True, default='New')
    
    breakdown_id = fields.Many2one('casting.breakdown.entry', string='BreakDown No', required=True, domain="[('state', '=', 'registered')]")
    equipment_id = fields.Many2one('casting.equipment', string='Equipment Detail', related='breakdown_id.equipment_name_id', readonly=True, store=True)
    
    resolved_date = fields.Date(string='Resolved Date', default=fields.Date.context_today, required=True)
    resolved_time = fields.Selection(selection=_get_time_selection, string='Time', required=True)
    
    breakdown_hours = fields.Char(string='Breakdown Hours', compute='_compute_breakdown_duration', store=True)
    breakdown_time_display = fields.Char(string='Breakdown Time', compute='_compute_breakdown_time_display', store=True)
    
    supervisor_id = fields.Many2one('hr.employee', string='Supervisor Name', required=True)
    repaired_by = fields.Selection([
        ('inhouse', 'InHouse'),
        ('outside', 'OutSide Party')
    ], string='Repaired By', default='inhouse', required=True)
    party_name = fields.Char(string='Party Name')
    repairing_details = fields.Text(string='Repairing Details')
    
    line_ids = fields.One2many('casting.breakdown.resolve.line', 'resolve_id', string='Cost Incurred')
    total_cost = fields.Float(string='Total Cost', compute='_compute_total_cost', store=True)
    
    ref_doc_desc = fields.Text(string='Reference Document Details')
    attachment_ids = fields.Many2many('ir.attachment', string='Reference Documents')
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('registered', 'Registered')
    ], string='Status', default='draft', required=True)

    @api.depends('breakdown_id.occurred_date', 'breakdown_id.occurred_time', 'resolved_date', 'resolved_time')
    def _compute_breakdown_duration(self):
        for rec in self:
            if rec.breakdown_id and rec.breakdown_id.occurred_date and rec.breakdown_id.occurred_time and rec.resolved_date and rec.resolved_time:
                try:
                    # Convert occurred date & time to datetime
                    occ_dt_str = f"{rec.breakdown_id.occurred_date} {rec.breakdown_id.occurred_time}"
                    occ_dt = datetime.strptime(occ_dt_str, "%Y-%m-%d %I:%M %p")
                    
                    # Convert resolved date & time to datetime
                    res_dt_str = f"{rec.resolved_date} {rec.resolved_time}"
                    res_dt = datetime.strptime(res_dt_str, "%Y-%m-%d %I:%M %p")
                    
                    diff = res_dt - occ_dt
                    total_seconds = int(diff.total_seconds())
                    if total_seconds < 0:
                        rec.breakdown_hours = "0:0"
                    else:
                        hours = total_seconds // 3600
                        minutes = (total_seconds % 3600) // 60
                        rec.breakdown_hours = f"{hours}:{minutes}"
                except Exception:
                    rec.breakdown_hours = "0:0"
            else:
                rec.breakdown_hours = ""

    @api.depends('breakdown_id.occurred_date', 'breakdown_id.occurred_time')
    def _compute_breakdown_time_display(self):
        for rec in self:
            if rec.breakdown_id and rec.breakdown_id.occurred_date and rec.breakdown_id.occurred_time:
                try:
                    d = rec.breakdown_id.occurred_date
                    t = rec.breakdown_id.occurred_time
                    rec.breakdown_time_display = f"{d.strftime('%d %b %Y')} {t}"
                except Exception:
                    rec.breakdown_time_display = f"{rec.breakdown_id.occurred_date} {rec.breakdown_id.occurred_time}"
            else:
                rec.breakdown_time_display = ""

    @api.depends('line_ids.total_rate')
    def _compute_total_cost(self):
        for rec in self:
            rec.total_cost = sum(line.total_rate for line in rec.line_ids)

    def action_register(self):
        self.ensure_one()
        self.write({'state': 'registered'})
        if self.breakdown_id:
            self.breakdown_id.write({'state': 'resolved'})
        return True

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'New':
                date_val = fields.Date.to_date(vals.get('resolved_date')) or fields.Date.context_today(self)
                day_str = date_val.strftime('%d')
                year_str = date_val.strftime('%y')
                month_str = date_val.strftime('%m')
                prefix = f"{day_str}{year_str}{month_str}"
                
                self.env.cr.execute("""
                    SELECT name FROM casting_breakdown_resolve 
                    WHERE name LIKE %s 
                    ORDER BY name DESC LIMIT 1
                """, (prefix + '%',))
                res = self.env.cr.fetchone()
                if res:
                    last_seq = res[0]
                    try:
                        seq_num = int(last_seq[len(prefix):]) + 1
                    except ValueError:
                        seq_num = 1
                else:
                    seq_num = 1
                vals['name'] = f"{prefix}{str(seq_num).zfill(5)}"
        return super(CastingBreakdownResolve, self).create(vals_list)


class CastingBreakdownResolveLine(models.Model):
    _name = 'casting.breakdown.resolve.line'
    _description = 'Breakdown Resolve Line'

    resolve_id = fields.Many2one('casting.breakdown.resolve', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Spares', required=True)
    qty = fields.Float(string='Qty', default=1.0, required=True)
    rate = fields.Float(string='Rate')
    uom_id = fields.Many2one('uom.uom', string='UOM', related='product_id.uom_id', readonly=True)
    total_rate = fields.Float(string='Total Rate', compute='_compute_total_rate', store=True)

    @api.depends('qty', 'rate')
    def _compute_total_rate(self):
        for rec in self:
            rec.total_rate = rec.qty * rec.rate
