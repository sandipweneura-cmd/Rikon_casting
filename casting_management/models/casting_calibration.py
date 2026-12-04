# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError

class CastingCalibrationEntry(models.Model):
    _name = 'casting.calibration.entry'
    _description = 'Calibration Entry'
    _order = 'calibration_date desc, id desc'

    name = fields.Char(string='Entry No', required=True, copy=False, readonly=True, index=True, default='New')
    date = fields.Date(string='Date', default=fields.Date.context_today, required=True)
    
    equipment_code_id = fields.Many2one('casting.equipment', string='Equipment Code', required=True)
    equipment_name_id = fields.Many2one('casting.equipment', string='Equipment Name', required=True)
    
    last_calibration_date = fields.Date(string='Last Calibration Date')
    calibration_date = fields.Date(string='Calibration Date')
    next_calibration_date = fields.Date(string='Next Calibration Date')
    
    certificate_received = fields.Selection([
        ('yes', 'Yes'),
        ('no', 'No')
    ], string='Certificate Received', default='no')
    certificate_no = fields.Char(string='Certificate No')
    
    calibration_by = fields.Char(string='Calibration By', required=True)
    remarks = fields.Text(string='Remarks', required=True)
    
    ref_doc_desc = fields.Text(string='Reference Document Details')
    attachment_ids = fields.Many2many('ir.attachment', string='Reference Documents')
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('registered', 'Registered')
    ], string='Status', default='draft', required=True)

    @api.onchange('equipment_code_id')
    def _onchange_equipment_code_id(self):
        if self.equipment_code_id:
            self.equipment_name_id = self.equipment_code_id
            self._fill_last_calibration()
            self._compute_next_calibration()

    @api.onchange('equipment_name_id')
    def _onchange_equipment_name_id(self):
        if self.equipment_name_id:
            self.equipment_code_id = self.equipment_name_id
            self._fill_last_calibration()
            self._compute_next_calibration()

    @api.onchange('calibration_date')
    def _onchange_calibration_date(self):
        self._compute_next_calibration()

    def _fill_last_calibration(self):
        if self.equipment_code_id:
            # Query for the last registered calibration entry for this equipment
            last_entry = self.env['casting.calibration.entry'].search([
                ('equipment_code_id', '=', self.equipment_code_id.id),
                ('state', '=', 'registered')
            ], order='calibration_date desc', limit=1)
            
            if last_entry:
                self.last_calibration_date = last_entry.calibration_date
            else:
                self.last_calibration_date = False

    def _compute_next_calibration(self):
        from datetime import timedelta
        if self.calibration_date and self.equipment_code_id:
            freq = self.equipment_code_id.calibration_frequency or 0
            if freq > 0:
                self.next_calibration_date = self.calibration_date + timedelta(days=freq)
            else:
                self.next_calibration_date = False

    def action_register(self):
        self.ensure_one()
        self.write({'state': 'registered'})
        return True

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'New':
                date_val = fields.Date.to_date(vals.get('date')) or fields.Date.context_today(self)
                day_str = date_val.strftime('%d')
                year_str = date_val.strftime('%y')
                month_str = date_val.strftime('%m')
                prefix = f"{day_str}{year_str}{month_str}"
                
                self.env.cr.execute("""
                    SELECT name FROM casting_calibration_entry 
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
        return super(CastingCalibrationEntry, self).create(vals_list)


class CastingEquipmentInherit(models.Model):
    _inherit = 'casting.equipment'

    calibration_line_ids = fields.One2many('casting.calibration.entry', 'equipment_code_id', string='Calibration Entries')
    next_calibration_date = fields.Date(string='Next Calibration Date', compute='_compute_calibration_dates', store=True)

    @api.depends('calibration_line_ids.state', 'calibration_line_ids.next_calibration_date')
    def _compute_calibration_dates(self):
        for rec in self:
            registered_calibrations = rec.calibration_line_ids.filtered(lambda c: c.state == 'registered')
            if registered_calibrations:
                latest = max(registered_calibrations, key=lambda c: c.calibration_date or fields.Date.today())
                rec.next_calibration_date = latest.next_calibration_date
            else:
                rec.next_calibration_date = False
