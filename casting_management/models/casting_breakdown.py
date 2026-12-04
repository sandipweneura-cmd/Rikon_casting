# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError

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

class CastingBreakdownEntry(models.Model):
    _name = 'casting.breakdown.entry'
    _description = 'Breakdown Entry'
    _order = 'occurred_date desc, id desc'

    name = fields.Char(string='Entry No', required=True, copy=False, readonly=True, index=True, default='New')
    breakdown_no = fields.Char(string='Breakdown No', readonly=True, copy=False)
    
    equipment_code_id = fields.Many2one('casting.equipment', string='Equipment Code', required=True)
    equipment_name_id = fields.Many2one('casting.equipment', string='Equipment Name', required=True)
    
    occurred_date = fields.Date(string='Break Down Occurred Date', default=fields.Date.context_today, required=True)
    occurred_time = fields.Selection(selection=_get_time_selection, string='Occurred Time', required=True)
    
    operator = fields.Char(string='Operator')
    reason = fields.Text(string='Reason')
    breakdown_detail = fields.Text(string='Breakdown Detail')
    area = fields.Char(string='Area')
    
    ref_doc_desc = fields.Text(string='Reference Document Details')
    attachment_ids = fields.Many2many('ir.attachment', string='Reference Documents')
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('registered', 'Registered'),
        ('resolved', 'Resolved')
    ], string='Status', default='draft', required=True)

    @api.onchange('equipment_code_id')
    def _onchange_equipment_code_id(self):
        if self.equipment_code_id:
            self.equipment_name_id = self.equipment_code_id

    @api.onchange('equipment_name_id')
    def _onchange_equipment_name_id(self):
        if self.equipment_name_id:
            self.equipment_code_id = self.equipment_name_id

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.breakdown_no} - {rec.equipment_name_id.name}" if rec.breakdown_no else rec.name

    def action_register(self):
        self.ensure_one()
        self.write({'state': 'registered'})
        return True

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # 1. Entry No Sequence
            if not vals.get('name') or vals.get('name') == 'New':
                date_val = fields.Date.to_date(vals.get('occurred_date')) or fields.Date.context_today(self)
                day_str = date_val.strftime('%d')
                year_str = date_val.strftime('%y')
                month_str = date_val.strftime('%m')
                prefix = f"{day_str}{year_str}{month_str}"
                
                self.env.cr.execute("""
                    SELECT name FROM casting_breakdown_entry 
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
            
            # 2. Breakdown No Sequence
            if not vals.get('breakdown_no'):
                self.env.cr.execute("SELECT MAX(id) FROM casting_breakdown_entry")
                max_id = self.env.cr.fetchone()[0] or 0
                vals['breakdown_no'] = str(max_id + 1).zfill(5)
                
        return super(CastingBreakdownEntry, self).create(vals_list)
