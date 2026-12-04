# -*- coding: utf-8 -*-
from odoo import fields, models, api, _

class CastingMaintenanceChecklist(models.Model):
    _name = 'casting.maintenance.checklist'
    _description = 'Maintenance Checklist'
    _order = 'name'

    name = fields.Char(string='Checklist Name', required=True)


class CastingMaintenanceDue(models.Model):
    _name = 'casting.maintenance.due'
    _description = 'Preventive Maintenance Due'
    _order = 'planned_date desc, id desc'

    equipment_id = fields.Many2one('casting.equipment', string='Equipment Name', required=True)
    equipment_code = fields.Char(string='Equipment Code', related='equipment_id.code', readonly=True, store=True)
    next_calibration_date = fields.Date(string='Next Calibration Date', related='equipment_id.next_calibration_date', store=True)
    
    checklist_id = fields.Many2one('casting.maintenance.checklist', string='CheckList', required=True)
    
    frequency = fields.Selection([
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('yearly', 'Yearly')
    ], string='Frequency', default='daily', required=True)
    
    supervisor_id = fields.Many2one('hr.employee', string='Supervisor', required=True)
    planned_date = fields.Date(string='Planned Date', default=fields.Date.context_today, required=True)
    
    state = fields.Selection([
        ('pending', 'Pending'),
        ('done', 'Done'),
        ('skipped', 'Skip')
    ], string='Status', default='pending', required=True)

    is_overdue = fields.Boolean(string='Is Overdue', compute='_compute_is_overdue', search='_search_is_overdue')
    calibration_entry_id = fields.Many2one('casting.calibration.entry', string='Calibration Reference', ondelete='cascade')

    @api.depends('planned_date', 'state')
    def _compute_is_overdue(self):
        today = fields.Date.context_today(self)
        for record in self:
            record.is_overdue = record.state == 'pending' and record.planned_date and record.planned_date <= today

    def _search_is_overdue(self, operator, value):
        if operator == '=' and value:
            return [('state', '=', 'pending'), ('planned_date', '<=', fields.Date.today())]
        return []

    def action_done(self):
        self.write({'state': 'done'})

    def action_skip(self):
        self.write({'state': 'skipped'})

    @api.model
    def cron_generate_calibration_maintenance_due(self):
        today = fields.Date.today()
        # Find all registered calibration entries whose next calibration date is passed
        past_calibrations = self.env['casting.calibration.entry'].search([
            ('state', '=', 'registered'),
            ('next_calibration_date', '!=', False),
            ('next_calibration_date', '<=', today)
        ])
        
        # Get a default checklist (e.g., 'Calibration') or create one
        checklist = self.env['casting.maintenance.checklist'].search([('name', 'ilike', 'calibration')], limit=1)
        if not checklist:
            checklist = self.env['casting.maintenance.checklist'].search([], limit=1)
        if not checklist:
            checklist = self.env['casting.maintenance.checklist'].create({'name': 'Calibration Check'})

        # Get a default supervisor
        supervisor = self.env['hr.employee'].search([('department_id.name', '=', 'Maintenance')], limit=1)
        if not supervisor:
            supervisor = self.env['hr.employee'].search([], limit=1)
        if not supervisor:
            supervisor = self.env['hr.employee'].create({'name': 'Maintenance Supervisor'})

        for cal in past_calibrations:
            # Check if there is already a due record for this calibration entry
            existing_due = self.search([
                ('calibration_entry_id', '=', cal.id)
            ], limit=1)
            
            if not existing_due:
                equip = cal.equipment_code_id
                # Determine frequency based on days
                freq = 'yearly'
                if equip.calibration_frequency:
                    if equip.calibration_frequency <= 1:
                        freq = 'daily'
                    elif equip.calibration_frequency <= 7:
                        freq = 'weekly'
                    elif equip.calibration_frequency <= 31:
                        freq = 'monthly'
                    elif equip.calibration_frequency <= 92:
                        freq = 'quarterly'
                
                self.create({
                    'equipment_id': equip.id,
                    'checklist_id': checklist.id,
                    'frequency': freq,
                    'supervisor_id': supervisor.id,
                    'planned_date': cal.next_calibration_date,
                    'state': 'pending',
                    'calibration_entry_id': cal.id
                })
        return True

    @api.model
    def search(self, args, offset=0, limit=None, order=None):
        if not self.env.context.get('skip_cron_scan'):
            self.with_context(skip_cron_scan=True).cron_generate_calibration_maintenance_due()
        return super(CastingMaintenanceDue, self).search(args, offset=offset, limit=limit, order=order)
