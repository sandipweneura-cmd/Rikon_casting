# -*- coding: utf-8 -*-
from odoo import fields, models, api, tools, _
from odoo.exceptions import UserError
from datetime import datetime
import logging

def _parse_datetime(value):
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return fields.Datetime.to_datetime(value)
    except Exception:
        pass
    try:
        dt = datetime.strptime(value.strip().upper(), '%I:%M %p')
        return datetime.combine(datetime.today(), dt.time())
    except Exception:
        pass
    try:
        dt = datetime.strptime(value.strip(), '%H:%M')
        return datetime.combine(datetime.today(), dt.time())
    except Exception:
        pass
    return None

_logger = logging.getLogger(__name__)

def _get_datetime_from_shift_time(env, date_val, time_str, reference_date_val=None, reference_time_str=None):
    if not date_val or not time_str:
        return False
    try:
        t = datetime.strptime(time_str.strip().upper(), "%I:%M %p").time()
    except ValueError:
        try:
            t = datetime.strptime(time_str.strip(), "%H:%M").time()
        except ValueError:
            return False
            
    dt = datetime.combine(date_val, t)
    
    if reference_date_val and reference_time_str:
        try:
            ref_t = datetime.strptime(reference_time_str.strip().upper(), "%I:%M %p").time()
        except ValueError:
            try:
                ref_t = datetime.strptime(reference_time_str.strip(), "%H:%M").time()
            except ValueError:
                ref_t = None
        if ref_t:
            ref_dt = datetime.combine(reference_date_val, ref_t)
            if dt < ref_dt:
                from datetime import timedelta
                dt += timedelta(days=1)
                
    user_tz = env.user.tz or 'UTC'
    import pytz
    try:
        local_tz = pytz.timezone(user_tz)
        local_dt = local_tz.localize(dt)
        return local_dt.astimezone(pytz.utc).replace(tzinfo=None)
    except Exception:
        return dt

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

class CastingProductionEntry(models.Model):
    _name = 'casting.production.entry'
    _description = 'Casting Production Entry'
    _order = 'date desc, id desc'

    STAGE_PREFIXES = {
        'knockout': 'KO',
        'fettling': 'FT',
        'shotblast': 'SB',
        'grinder': 'GR',
        'visual_inspection': 'VI',
        'painting': 'PT',
        'galvanize': 'GV',
        'machining': 'MC',
        'ced_coating': 'CC',
        'oil_deeping': 'OD',
        'core_rejection_entry': 'CR',
        'molding_rejection_entry': 'MR',
        'chemical_analysis': 'CA',
        'mechanical_analysis': 'MA',
        'micro_analysis': 'MS',
    }

    PREV_STAGE_MAP = {
        'knockout': 'pouring',
        'fettling': 'knockout',
        'shotblast': 'fettling',
        'grinder': 'shotblast',
        'visual_inspection': 'grinder',
        'painting': 'visual_inspection',
        'galvanize': 'painting',
        'machining': 'galvanize',
        'ced_coating': 'machining',
        'oil_deeping': 'ced_coating',
    }

    def _process_to_stage(self, process_name):
        if not process_name:
            return False
        name_clean = process_name.strip().upper()
        mapping = {
            'POURING': 'pouring',
            'KNOCKOUT': 'knockout',
            'FETTLING': 'fettling',
            'SHOTBLAST': 'shotblast',
            'GRINDER': 'grinder',
            'VISUAL INSPECTION': 'visual_inspection',
            'FINISH GOODS': 'finish_goods',
            'FIRST STAGE INSPECTION': 'first_stage_inspection',
            'SECOND STAGE INSPECTION': 'second_stage_inspection',
            'PAINTING': 'painting',
            'GALVANIZE': 'galvanize',
            'MACHINING': 'machining',
            'CED COATING': 'ced_coating',
            'OIL DEEPING': 'oil_deeping'
        }
        return mapping.get(name_clean, name_clean.lower().replace(" ", "_"))

    def _stage_to_process_name(self, stage):
        if not stage:
            return ""
        mapping = {
            'pouring': 'POURING',
            'knockout': 'KNOCKOUT',
            'fettling': 'FETTLING',
            'shotblast': 'SHOTBLAST',
            'grinder': 'GRINDER',
            'visual_inspection': 'VISUAL INSPECTION',
            'finish_goods': 'FINISH GOODS',
            'first_stage_inspection': 'FIRST STAGE INSPECTION',
            'second_stage_inspection': 'SECOND STAGE INSPECTION',
            'painting': 'PAINTING',
            'galvanize': 'GALVANIZE',
            'machining': 'MACHINING',
            'ced_coating': 'CED COATING',
            'oil_deeping': 'OIL DEEPING'
        }
        return mapping.get(stage, stage.upper().replace("_", " "))

    def get_prev_stage(self):
        self.ensure_one()
        if self.stage in ('core_production', 'mold_production', 'melting_entry'):
            return False

        if not self.casting_id:
            return False

        if self.casting_id:
            route = self.env['casting.route.master'].search([
                ('product_id', '=', self.casting_id.id),
                ('metal_grade_id', '=', self.metal_grade_id.id)
            ], limit=1)
            if not route:
                route = self.env['casting.route.master'].search([
                    ('product_id', '=', self.casting_id.id)
                ], limit=1)
            
            if route:
                lines = route.route_line_ids.sorted('sequence')
                stages_in_route = []
                for line in lines:
                    stg = self._process_to_stage(line.process_id.name)
                    if stg:
                        stages_in_route.append(stg)
                
                current_stg_mapped = 'pouring' if self.stage == 'pouring_entry' else self.stage
                if current_stg_mapped in stages_in_route:
                    idx = stages_in_route.index(current_stg_mapped)
                    if idx > 0:
                        prev = stages_in_route[idx - 1]
                        return prev
                    else:
                        return 'melting_entry'
                else:
                    return False

        return self.PREV_STAGE_MAP.get(self.stage)

    def get_next_stages(self, casting, metal_grade, stage):
        if casting:
            route = self.env['casting.route.master'].search([
                ('product_id', '=', casting.id),
                ('metal_grade_id', '=', metal_grade.id)
            ], limit=1)
            if not route:
                route = self.env['casting.route.master'].search([
                    ('product_id', '=', casting.id)
                ], limit=1)
            
            if route:
                lines = route.route_line_ids.sorted('sequence')
                stages_in_route = []
                for line in lines:
                    stg = self._process_to_stage(line.process_id.name)
                    if stg:
                        stages_in_route.append(stg)
                
                current_stg_mapped = 'pouring' if stage == 'pouring_entry' else stage
                if current_stg_mapped in stages_in_route:
                    idx = stages_in_route.index(current_stg_mapped)
                    if idx < len(stages_in_route) - 1:
                        next_stg = stages_in_route[idx + 1]
                        res = [next_stg]
                        if next_stg == 'pouring':
                            res.append('pouring_entry')
                        return res
                    else:
                        return []
                else:
                    return []
        
        return [k for k, v in self.PREV_STAGE_MAP.items() if v == stage]

    name = fields.Char(string='Entry No', required=True, copy=False, readonly=True, index=True, default='New')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('registered', 'Registered')
    ], string='Status', default='draft', required=True)

    def action_register_entry(self):
        self.ensure_one()
        if self.stage == 'upload_spectro_reading':
            self.action_import_spectro_physical()
        self.write({'state': 'registered'})
        return True

    def _add_finish_goods_to_stock(self):
        """Add OK qty of finish goods to the casting product's stock."""
        self.ensure_one()
        product = self.casting_id.product_variant_id
        if not product or not product.is_storable:
            return

        warehouse = self.env['stock.warehouse'].search(
            [('company_id', '=', self.env.company.id)], limit=1)
        location = warehouse.lot_stock_id if warehouse else False
        if not location:
            location = self.env['stock.location'].search([
                ('usage', '=', 'internal'),
                ('company_id', '=', self.env.company.id)
            ], limit=1)
        if not location:
            location = self.env['stock.location'].search(
                [('usage', '=', 'internal')], limit=1)
        if not location:
            return

        quant = self.env['stock.quant'].search([
            ('product_id', '=', product.id),
            ('location_id', '=', location.id),
            ('lot_id', '=', False),
        ], limit=1)
        if quant:
            quant.write({'quantity': quant.quantity + self.qty})
        else:
            self.env['stock.quant'].create({
                'product_id': product.id,
                'location_id': location.id,
                'quantity': self.qty,
            })

    def _revert_finish_goods_from_stock(self):
        """Revert finish goods qty from casting product stock (on unregister/delete)."""
        self.ensure_one()
        product = self.casting_id.product_variant_id
        if not product or not product.is_storable:
            return

        warehouse = self.env['stock.warehouse'].search(
            [('company_id', '=', self.env.company.id)], limit=1)
        location = warehouse.lot_stock_id if warehouse else False
        if not location:
            location = self.env['stock.location'].search([
                ('usage', '=', 'internal'),
                ('company_id', '=', self.env.company.id)
            ], limit=1)
        if not location:
            return

        quant = self.env['stock.quant'].search([
            ('product_id', '=', product.id),
            ('location_id', '=', location.id),
            ('lot_id', '=', False),
        ], limit=1)
        if quant:
            quant.write({'quantity': max(0.0, quant.quantity - self.qty)})

    stage = fields.Selection([
        ('core_production', 'Core Production'),
        ('mold_production', 'Mold Production'),
        ('melting_entry', 'Melting Entry'),
        ('pouring_entry', 'Pouring Entry'),
        ('knockout', 'Knockout'),
        ('fettling', 'Fettling'),
        ('shotblast', 'Shotblast'),
        ('grinder', 'Grinder'),
        ('visual_inspection', 'Visual Inspection'),
        ('painting', 'Painting'),
        ('galvanize', 'Galvanize'),
        ('machining', 'Machining'),
        ('ced_coating', 'Ced Coating'),
        ('oil_deeping', 'Oil Deeping'),
        ('molding_rejection_entry', 'Molding Rejection Entry'),
        ('core_rejection_entry', 'Core Rejection Entry'),
        ('heat_treatment_entry', 'Heat Treatment Entry'),
        ('chemical_analysis', 'Chemical Analysis'),
        ('mechanical_analysis', 'Mechanical Analysis'),
        ('micro_analysis', 'Micro Analysis'),
        ('casting_rejection_entry', 'Casting Rejection Entry'),
        ('upload_spectro_reading', 'Upload Spectro Reading'),
        ('power_consumption_entry', 'Power Consumption Entry'),
        ('heat_reason', 'Heat Reason'),
        ('finish_goods', 'Finish Goods'),
        ('first_stage_inspection', 'First Stage Inspection'),
        ('second_stage_inspection', 'Second Stage Inspection'),
        ('correction_dilution', 'Correction / Dilution')
    ], string='Stage', required=True)

    # Tab 1: Process Perform
    casting_id = fields.Many2one('product.template', string='Casting Name', domain="[('casting_ok', '=', True)]")
    casting_code_id = fields.Many2one('casting.master.code', string='Casting Code')
    metal_grade_id = fields.Many2one('casting.metal.grade', string='Select Metal Grade')
    prev_process = fields.Char(string='Prev Process', compute='_compute_prev_process', store=True)
    qty = fields.Float(string='Qty', default=1.0, compute='_compute_qty', store=True, readonly=False)

    @api.depends('core_rejection_line_ids.rej_qty', 'casting_rejection_line_ids.rej_qty', 'stage')
    def _compute_qty(self):
        for rec in self:
            if rec.stage == 'core_rejection_entry':
                rec.qty = sum(rec.core_rejection_line_ids.mapped('rej_qty'))
            elif rec.stage == 'casting_rejection_entry':
                rec.qty = sum(rec.casting_rejection_line_ids.mapped('rej_qty'))
            elif not rec.qty:
                rec.qty = 1.0
    available_stock_display = fields.Char(string='Available Stock', compute='_compute_available_stock_display')
    weight = fields.Float(string='Weight', related='casting_id.spec_after_fettling_weight', readonly=True)

    sequence_display = fields.Char(string='Sr No', compute='_compute_sequence_display', store=True)
    pre_ced_weight = fields.Float(string='Pre CED Wt', compute='_compute_ced_weights')
    ced_weight = fields.Float(string='CED Wt', compute='_compute_ced_weights')
    process_loss = fields.Float(string='Process Loss', compute='_compute_ced_weights')
    pre_fet_weight = fields.Float(string='Pre FET Wt', compute='_compute_fet_weights')
    fet_weight = fields.Float(string='FET Wt', compute='_compute_fet_weights')
    fet_process_loss = fields.Float(string='Fettling Process Loss', compute='_compute_fet_weights')
    pre_fg_weight = fields.Float(string='Pre FG Wt', compute='_compute_fg_weights')
    fg_weight = fields.Float(string='FG Wt', compute='_compute_fg_weights')
    fg_process_loss = fields.Float(string='FG Process Loss', compute='_compute_fg_weights')
    pre_fsi_weight = fields.Float(string='Pre FSI Wt', compute='_compute_fsi_weights')
    fsi_weight = fields.Float(string='FSI Wt', compute='_compute_fsi_weights')
    fsi_process_loss = fields.Float(string='FSI Process Loss', compute='_compute_fsi_weights')
    pre_galv_weight = fields.Float(string='Pre GALV. Wt', compute='_compute_galv_weights')
    galv_weight = fields.Float(string='GALV. Wt', compute='_compute_galv_weights')
    galv_process_loss = fields.Float(string='GALV. Process Loss', compute='_compute_galv_weights')
    pre_gr_weight = fields.Float(string='Pre GR Wt', compute='_compute_gr_weights')
    gr_weight = fields.Float(string='GR Wt', compute='_compute_gr_weights')
    gr_process_loss = fields.Float(string='GR Process Loss', compute='_compute_gr_weights')
    pre_ht2_weight = fields.Float(string='Pre HT2 Wt', compute='_compute_ht2_weights')
    ht2_weight = fields.Float(string='HT2 Wt', compute='_compute_ht2_weights')
    ht2_process_loss = fields.Float(string='HT2 Process Loss', compute='_compute_ht2_weights')
    per_pc_weight = fields.Float(string='Per Pc Weight', related='casting_id.spec_after_fettling_weight', readonly=True)
    production_qty = fields.Float(string='Production Qty', related='qty', readonly=True)
    production_weight = fields.Float(string='Production Weight', compute='_compute_production_weight')
    pre_ko_weight = fields.Float(string='Pre KO Wt', compute='_compute_ko_weights')
    ko_weight = fields.Float(string='KO Wt', compute='_compute_ko_weights')
    ko_process_loss = fields.Float(string='KO Process Loss', compute='_compute_ko_weights')
    pre_mc_weight = fields.Float(string='Pre M/C Wt', compute='_compute_mc_weights')
    mc_weight = fields.Float(string='M/C Wt', compute='_compute_mc_weights')
    mc_process_loss = fields.Float(string='M/C Process Loss', compute='_compute_mc_weights')
    hardness = fields.Float(string='Hardness (BHN)', compute='_compute_mechanical_properties')
    uts = fields.Float(string='UTS (N/MM2)', compute='_compute_mechanical_properties')
    elongation = fields.Float(string='Elongation %', compute='_compute_mechanical_properties')
    rej_weight = fields.Float(string='Rej. Wt.', compute='_compute_rej_weight')
    pearlite = fields.Float(string='Pearlite %', compute='_compute_micro_properties')
    ferrite = fields.Float(string='Ferrite %', compute='_compute_micro_properties')
    nodule_count = fields.Float(string='Nodule Count', compute='_compute_micro_properties')
    graphite_type_a = fields.Float(string='Graphite Type A', compute='_compute_micro_properties')
    nodularity = fields.Float(string='Nodularity %', compute='_compute_micro_properties')
    next_process = fields.Char(string='Next Process', compute='_compute_next_process', store=True)
    ok_qty = fields.Float(string='Ok Qty', compute='_compute_ok_qty')
    cycle_time_sec = fields.Float(string='Cycle Time (In Sec)', default=0.0)
    load_unload_time_sec = fields.Float(string='Load-Unload Time (In Sec)', default=0.0)
    total_cycle_time_min = fields.Float(string='Total Cycle Time (In Min)', compute='_compute_oee_values')
    total_load_unload_time_min = fields.Float(string='Total Load-Unload Time (In Min)', compute='_compute_oee_values')
    setup_time_min = fields.Float(string='Setup Time (In Min)', default=0.0)
    breakdown_min = fields.Float(string='Break Down (In Min)', default=0.0)
    misc_time_min = fields.Float(string='Misc. Time (In Min)', default=0.0)
    reason = fields.Char(string='Reason')
    core_reason = fields.Char(
        string='Core Rejection Reason',
        compute='_compute_core_reason',
        store=True
    )
    planned_production_time_min = fields.Float(string='Planned Production Time (In Min)', default=480.0)
    run_time_min = fields.Float(string='Run Time (In Min)', compute='_compute_oee_values')
    availability = fields.Float(string='Availability', compute='_compute_oee_values')
    performance = fields.Float(string='Performance', compute='_compute_oee_values')
    quality_rate = fields.Float(string='Quality Rate', compute='_compute_oee_values')
    oee = fields.Float(string='OEE', compute='_compute_oee_values')
    machine_id = fields.Many2one('casting.equipment', string='Machine Name')
    pre_od_weight = fields.Float(string='Pre OD Wt', compute='_compute_od_weights')
    od_weight = fields.Float(string='OD Wt', compute='_compute_od_weights')
    od_process_loss = fields.Float(string='OD Process Loss', compute='_compute_od_weights')
    pre_paint_weight = fields.Float(string='Pre PAINT Wt', compute='_compute_paint_weights')
    paint_weight = fields.Float(string='PAINT Wt', compute='_compute_paint_weights')
    paint_process_loss = fields.Float(string='PAINT Process Loss', compute='_compute_paint_weights')
    pre_ssi_weight = fields.Float(string='Pre SSI Wt', compute='_compute_ssi_weights')
    ssi_weight = fields.Float(string='SSI Wt', compute='_compute_ssi_weights')
    ssi_process_loss = fields.Float(string='SSI Process Loss', compute='_compute_ssi_weights')
    pre_sb_weight = fields.Float(string='Pre SB Wt', compute='_compute_sb_weights')
    sb_weight = fields.Float(string='SB Wt', compute='_compute_sb_weights')
    sb_process_loss = fields.Float(string='SB Process Loss', compute='_compute_sb_weights')
    pre_vi_weight = fields.Float(string='Pre VIS. INSP. Wt', compute='_compute_vi_weights')
    vi_weight = fields.Float(string='VIS. INSP. Wt', compute='_compute_vi_weights')
    vi_process_loss = fields.Float(string='VIS. INSP. Process Loss', compute='_compute_vi_weights')
    heat_no_display = fields.Char(string='Heat No', compute='_compute_heat_no_display')

    # Tab 2: Item Details
    item_line_ids = fields.One2many('casting.production.entry.item.line', 'production_id', string='Item Details')

    # Tab 3: Time Details
    shift_id = fields.Many2one('casting.shift', string='Shift')
    date = fields.Date(string='Process Start Date', default=fields.Date.context_today)
    start_time = fields.Selection(selection=_get_time_selection, string='Start Time', default='11:35 AM')
    end_date = fields.Date(string='Process End Date', default=fields.Date.context_today)
    end_time = fields.Selection(selection=_get_time_selection, string='End Time', default='11:35 AM')
    time_duration = fields.Char(string='Time Duration', compute='_compute_time_duration')

    # Load/Unload (Per Casting)
    ideal_time = fields.Char(string='Ideal Time', default='00:00')
    act_time = fields.Char(string='Act. Time', default='00:00')
    time_diff = fields.Char(string='Time Diff.', default='00:00')

    casting_should_be_produced = fields.Float(string='Casting should be Produced', default=0.0)
    actual_production = fields.Float(string='Actual Production', default=1.0)
    difference = fields.Float(string='Difference', compute='_compute_difference', store=True)
    match_plate_code = fields.Char(string='Match Plate Code', compute='_compute_match_plate_code', store=True)
    furnace_id = fields.Many2one('casting.furnace', string='Furnace', compute='_compute_furnace_id', store=True)

    # Other Detail (Bottom Panel)
    machine_id = fields.Many2one('casting.equipment', string='Machine', domain="[('category', '=', 'MACHINES')]")
    department_id = fields.Many2one('hr.department', string='Department')
    employee_id = fields.Many2one('hr.employee', string='Contractor/Emp Name',
                                  domain="[('department_id', '=', department_id)]")
    remark = fields.Text(string='Remark')

    @api.onchange('department_id')
    def _onchange_department_id(self):
        """Reset employee when department changes."""
        self.employee_id = False

    # Heatwise breakdown lines (stored)
    heat_line_ids = fields.One2many('casting.production.entry.heat.line', 'production_id', string='Heatwise Details')

    # Molding Rejection Fields
    pattern_id = fields.Many2one('product.template', string='Pattern', domain="[('pattern_ok', '=', True)]")
    molding_production_ids = fields.Many2many(
        'casting.molding.production',
        'casting_production_entry_molding_rel',
        'entry_id', 'molding_id',
        string='Selected Molding Entries'
    )
    available_rej_qty = fields.Float(string='Available Rej Qty', compute='_compute_available_rej_qty')
    rejection_reason = fields.Text(string='Rejection Reason')

    @api.depends('molding_production_ids.ok_qty')
    def _compute_available_rej_qty(self):
        for rec in self:
            rec.available_rej_qty = sum(rec.molding_production_ids.mapped('ok_qty'))

    # Core Rejection Fields
    corebox_id = fields.Many2one('product.template', string='CoreBox Name', domain="[('core_ok', '=', True)]")
    core_rejection_line_ids = fields.One2many(
        'casting.production.core.rejection.line',
        'production_id',
        string='Core Rejection Lines'
    )

    # Casting Rejection Fields
    filter_heat_no_id = fields.Many2one('casting.melting.entry', string='Filter Heat No', domain="[('id', 'in', available_heat_ids)]")
    available_heat_ids = fields.Many2many('casting.melting.entry', compute='_compute_available_heat_ids', string='Available Heats')
    filter_process = fields.Selection([
        ('knockout', 'Knockout'),
        ('fettling', 'Fettling'),
        ('shotblast', 'Shotblast'),
        ('grinder', 'Grinder'),
        ('visual_inspection', 'Visual Inspection'),
        ('painting', 'Painting'),
        ('galvanize', 'Galvanize'),
        ('machining', 'Machining'),
        ('ced_coating', 'Ced Coating'),
        ('oil_deeping', 'Oil Deeping'),
        ('finish_goods', 'Finish Goods'),
    ], string='Process Name')
    total_stock = fields.Float(string='Total Stock', compute='_compute_total_stock')
    casting_rejection_line_ids = fields.One2many(
        'casting.production.casting.rejection.line',
        'production_id',
        string='Casting Rejection Lines'
    )

    # Upload Spectro Reading Fields
    spectro_file = fields.Binary(string='Upload Spectro Reading')
    spectro_filename = fields.Char(string='Spectro Filename')
    physical_file = fields.Binary(string='Upload Physical Properties')
    physical_filename = fields.Char(string='Physical Filename')
    total_records = fields.Integer(string='Total Records', default=0)
    records_inserted = fields.Integer(string='Records Inserted', default=0)
    records_failed = fields.Integer(string='Records Failed', default=0)
    upload_log = fields.Text(string='Upload Log')

    # Power Consumption Entry Fields
    power_month = fields.Selection([
        ('1', 'January'), ('2', 'February'), ('3', 'March'), ('4', 'April'),
        ('5', 'May'), ('6', 'June'), ('7', 'July'), ('8', 'August'),
        ('9', 'September'), ('10', 'October'), ('11', 'November'), ('12', 'December')
    ], string='Month')
    power_year = fields.Selection([
        ('2024', '2024'), ('2025', '2025'), ('2026', '2026'), ('2027', '2027'),
        ('2028', '2028'), ('2029', '2029'), ('2030', '2030')
    ], string='Year')
    
    furnace_line_ids = fields.One2many(
        'casting.power.consumption.furnace.line',
        'production_id',
        string='Furnace Meter Readings'
    )
    auxillary_line_ids = fields.One2many(
        'casting.power.consumption.auxillary.line',
        'production_id',
        string='Auxillary Meter Readings'
    )
    vf1_line_ids = fields.One2many(
        'casting.power.consumption.vf1.line',
        'production_id',
        string='VF-1 Meter Readings'
    )

    # Heat Reason Fields
    heat_reason_month = fields.Selection([
        ('1', 'January'), ('2', 'February'), ('3', 'March'), ('4', 'April'),
        ('5', 'May'), ('6', 'June'), ('7', 'July'), ('8', 'August'),
        ('9', 'September'), ('10', 'October'), ('11', 'November'), ('12', 'December')
    ], string='Month')
    heat_reason_year = fields.Selection([
        ('2024', '2024'), ('2025', '2025'), ('2026', '2026'), ('2027', '2027'),
        ('2028', '2028'), ('2029', '2029'), ('2030', '2030')
    ], string='Year')
    heat_reason_line_ids = fields.One2many(
        'casting.production.heat.reason.line',
        'production_id',
        string='Heat Reasons'
    )

    # First Stage Inspection Rejection Fields
    rej_bc = fields.Float(string='BC', default=0.0)
    rej_bh = fields.Float(string='BH', default=0.0)
    rej_bi = fields.Float(string='BI', default=0.0)
    rej_bm = fields.Float(string='BM', default=0.0)
    rej_cd = fields.Float(string='CD', default=0.0)
    rej_chem = fields.Float(string='CHEM', default=0.0)
    rej_crk = fields.Float(string='CRK', default=0.0)
    rej_cs = fields.Float(string='CS', default=0.0)
    rej_em = fields.Float(string='EM', default=0.0)
    rej_exmc = fields.Float(string='EXMC', default=0.0)
    rej_fd = fields.Float(string='FD', default=0.0)
    
    rej_hh = fields.Float(string='HH', default=0.0)
    rej_inc = fields.Float(string='INC', default=0.0)
    rej_kd = fields.Float(string='KD', default=0.0)
    rej_lh = fields.Float(string='LH', default=0.0)
    rej_mb = fields.Float(string='MB', default=0.0)
    rej_ml = fields.Float(string='ML', default=0.0)
    rej_mr = fields.Float(string='MR', default=0.0)
    rej_ous = fields.Float(string='O/US', default=0.0)
    rej_out = fields.Float(string='OUT', default=0.0)
    rej_scar = fields.Float(string='SCAR', default=0.0)
    rej_sd = fields.Float(string='SD', default=0.0)
    
    rej_sdc = fields.Float(string='SDC', default=0.0)
    rej_shr = fields.Float(string='SHR', default=0.0)
    rej_sldr = fields.Float(string='SLDR', default=0.0)
    rej_sp = fields.Float(string='SP', default=0.0)
    rej_swe = fields.Float(string='SWE', default=0.0)
    rej_ucd = fields.Float(string='UCD', default=0.0)
    rej_woc = fields.Float(string='W/OC', default=0.0)
    
    rej_qty = fields.Float(string='Rej Qty', compute='_compute_rej_qty_sum', store=True)

    # Furnace Summary
    furnace_consume_unit = fields.Float(string='Furnace Consume Unit', compute='_compute_power_summary', store=True)
    furnace_consumed_kvah = fields.Float(string='Furnace Consumed KVAH', compute='_compute_power_summary', store=True)
    furnace_mult_factor = fields.Float(string='Furnace Multiplication Factor', default=1.0)
    furnace_total_consume = fields.Float(string='Furnace Total Consume Unit', compute='_compute_power_summary', store=True)
    furnace_unit_cost = fields.Float(string='Furnace Unit Cost', default=0.0)
    furnace_power_cost = fields.Float(string='Furnace Power Cost', compute='_compute_power_summary', store=True)

    # Auxillary Summary
    auxillary_consume_unit = fields.Float(string='Auxillary Consume Unit', compute='_compute_power_summary', store=True)
    auxillary_consumed_kvah = fields.Float(string='Auxillary Consumed KVAH', compute='_compute_power_summary', store=True)
    auxillary_mult_factor = fields.Float(string='Auxillary Multiplication Factor', default=1.0)
    auxillary_total_consume = fields.Float(string='Auxillary Total Consume Unit', compute='_compute_power_summary', store=True)
    auxillary_unit_cost = fields.Float(string='Auxillary Unit Cost', default=0.0)
    auxillary_power_cost = fields.Float(string='Auxillary Power Cost', compute='_compute_power_summary', store=True)

    # VF-1 Summary
    vf1_consume_unit = fields.Float(string='VF-1 Consume Unit', compute='_compute_power_summary', store=True)
    vf1_consumed_kvah = fields.Float(string='VF-1 Consumed KVAH', compute='_compute_power_summary', store=True)
    vf1_mult_factor = fields.Float(string='VF-1 Multiplication Factor', default=1.0)
    vf1_total_consume = fields.Float(string='VF-1 Total Consume Unit', compute='_compute_power_summary', store=True)
    vf1_unit_cost = fields.Float(string='VF-1 Unit Cost', default=0.0)
    vf1_power_cost = fields.Float(string='VF-1 Power Cost', compute='_compute_power_summary', store=True)

    @api.depends('casting_rejection_line_ids.stock_qty', 'casting_rejection_line_ids.process', 'filter_process')
    def _compute_total_stock(self):
        for rec in self:
            fg_lines = rec.casting_rejection_line_ids.filtered(lambda l: l.process == 'finish_goods')
            if fg_lines:
                rec.total_stock = sum(fg_lines.mapped('stock_qty'))
            elif rec.casting_rejection_line_ids:
                if rec.filter_process:
                    rec.total_stock = sum(rec.casting_rejection_line_ids.mapped('stock_qty'))
                else:
                    rec.total_stock = rec.casting_rejection_line_ids[-1].stock_qty
            else:
                rec.total_stock = 0.0

    @api.onchange('casting_rejection_line_ids', 'casting_rejection_line_ids.rej_qty')
    def _onchange_casting_rejection_line_ids(self):
        stage_order = [
            'knockout', 'fettling', 'shotblast', 'grinder', 'visual_inspection',
            'painting', 'galvanize', 'machining', 'ced_coating', 'oil_deeping', 'finish_goods'
        ]
        heats = set(line.heat_no_id.id for line in self.casting_rejection_line_ids if line.heat_no_id)
        for h_id in heats:
            lines = self.casting_rejection_line_ids.filtered(lambda l: l.heat_no_id and l.heat_no_id.id == h_id)
            sorted_lines = lines.sorted(key=lambda l: stage_order.index(l.process) if l.process in stage_order else 99)
            
            # Find the original batch stock for this heat (e.g. 80.0)
            initial_base_qty = 0.0
            for line in sorted_lines:
                if line.base_stock_qty > 0.0:
                    initial_base_qty = line.base_stock_qty
                    break
            if initial_base_qty == 0.0 and sorted_lines:
                initial_base_qty = sorted_lines[0].stock_qty or 80.0
                
            accumulated_rej = 0.0
            for line in sorted_lines:
                line.base_stock_qty = initial_base_qty
                line.stock_qty = max(0.0, initial_base_qty - accumulated_rej)
                accumulated_rej += line.rej_qty
        self._compute_total_stock()

    # Chemical Analysis Fields
    from_date = fields.Date(string='From Date')
    to_date = fields.Date(string='To Date')
    heat_no_id = fields.Many2one('casting.melting.entry', string='Heat No')
    chemical_reading_1_ids = fields.One2many(
        'casting.production.chemical.reading.1.line',
        'production_id',
        string='1st Reading Chemical'
    )
    chemical_reading_2_ids = fields.One2many(
        'casting.production.chemical.reading.2.line',
        'production_id',
        string='2nd Reading Chemical'
    )
    chemical_reading_3_ids = fields.One2many(
        'casting.production.chemical.reading.3.line',
        'production_id',
        string='3rd Reading Chemical'
    )

    # Mechanical Analysis Fields
    mechanical_reading_1_ids = fields.One2many(
        'casting.production.mechanical.reading.1.line',
        'production_id',
        string='1st Reading Mechanical'
    )
    mechanical_reading_2_ids = fields.One2many(
        'casting.production.mechanical.reading.2.line',
        'production_id',
        string='2nd Reading Mechanical'
    )
    mechanical_reading_3_ids = fields.One2many(
        'casting.production.mechanical.reading.3.line',
        'production_id',
        string='3rd Reading Mechanical'
    )

    # Micro Analysis Fields
    micro_reading_1_ids = fields.One2many(
        'casting.production.micro.reading.1.line',
        'production_id',
        string='1st Reading Micro'
    )
    micro_reading_2_ids = fields.One2many(
        'casting.production.micro.reading.2.line',
        'production_id',
        string='2nd Reading Micro'
    )
    micro_reading_3_ids = fields.One2many(
        'casting.production.micro.reading.3.line',
        'production_id',
        string='3rd Reading Micro'
    )

    # AI Predictive Rejection Guard Fields (Option 3)
    ai_rejection_risk_percent = fields.Float(string='AI Defect Risk (%)', readonly=True)
    ai_rejection_risk_level = fields.Selection([
        ('low', 'Low Risk (<15%)'),
        ('medium', 'Medium Risk (15-40%)'),
        ('high', 'High Risk (>40%)')
    ], string='AI Risk Level', default='low', readonly=True)
    ai_defect_predictions_html = fields.Html(string='AI Predictive Defect Guard', readonly=True, tracking=False)

    def action_predict_ai_rejection_risk(self):
        self.ensure_one()
        import json
        
        # Gather Chemical Readings
        chem_1 = []
        for line in getattr(self, 'chemical_reading_1_ids', []):
            chem_1.append({
                "element": line.element_name,
                "min": line.min_val,
                "max": line.max_val,
                "achieved": line.achieved_val,
                "out_of_range": line.is_out_of_range
            })
            
        chem_2 = []
        for line in getattr(self, 'chemical_reading_2_ids', []):
            chem_2.append({
                "element": line.element_name,
                "min": line.min_val,
                "max": line.max_val,
                "achieved": line.achieved_val,
                "out_of_range": line.is_out_of_range
            })

        heat_name = self.heat_no_id.heat_no if self.heat_no_id else "N/A"
        grade_name = self.metal_grade_id.name if self.metal_grade_id else "N/A"

        system_prompt = (
            "You are a Senior Metallurgical Quality AI Engineer specializing in iron/steel foundry defect diagnosis. "
            "Given chemical spectro readings, grade specs, and heat parameters, analyze potential defect risks "
            "(such as Blow Holes, Shrinkage, Sand Drop, Cold Shut, Mould Shift, Chemical Out-of-Range). "
            "Respond ONLY with a JSON object with keys: "
            "\"risk_percent\": float, \"risk_level\": \"low\"|\"medium\"|\"high\", "
            "\"likely_defects\": [{\"name\": str, \"probability\": float, \"reason\": str}], "
            "\"preventive_actions\": [str], \"summary\": str"
        )

        user_prompt = f"""
        Production Entry No: {self.name}
        Heat No: {heat_name}
        Metal Grade: {grade_name}
        1st Chemical Readings: {json.dumps(chem_1)}
        2nd Chemical Readings: {json.dumps(chem_2)}
        Remarks: {self.remark or 'None'}
        """

        try:
            res = self.env['casting.groq.ai.service']._call_groq_json(system_prompt, user_prompt)
            risk_pct = float(res.get("risk_percent", 5.0))
            
            # Derive risk_level strictly from risk_pct for 100% consistency
            if risk_pct >= 40.0:
                risk_level = 'high'
            elif risk_pct >= 15.0:
                risk_level = 'medium'
            else:
                risk_level = 'low'
                
            defects = res.get("likely_defects", [])
            actions = res.get("preventive_actions", [])
            summary = res.get("summary", "")

            badge_color = "bg-success" if risk_level == 'low' else ("bg-warning text-dark" if risk_level == 'medium' else "bg-danger")
            badge_icon = "fa-check-circle" if risk_level == 'low' else ("fa-exclamation-triangle" if risk_level == 'medium' else "fa-ban")

            defects_html = ""
            for d in defects:
                defects_html += f"<tr><td><b>{d.get('name')}</b></td><td class='text-end fw-bold'>{d.get('probability', 0.0):.1f}%</td><td><small>{d.get('reason', '')}</small></td></tr>"

            actions_html = ""
            for a in actions:
                actions_html += f"<li class='mb-1'><i class='fa fa-arrow-circle-right text-primary me-2'/>{a}</li>"

            html_content = f"""
            <div class="card mb-3 border shadow-sm">
                <div class="card-header d-flex justify-content-between align-items-center bg-white text-dark border-bottom p-2">
                    <h5 class="m-0 fw-bold"><i class="fa fa-shield me-2 text-primary"/>AI Predictive Quality Guard</h5>
                    <span class="badge {badge_color} fs-6"><i class="fa {badge_icon} me-1"/>Risk: {risk_pct:.1f}% ({risk_level.upper()})</span>
                </div>
                <div class="card-body">
                    <div class="row">
                        <div class="col-md-7">
                            <h6 class="fw-bold text-secondary mb-2"><i class="fa fa-bug me-1"/>Predicted Defect Probabilities</h6>
                            <table class="table table-sm table-bordered m-0" style="font-size: 13px;">
                                <thead class="table-light">
                                    <tr><th>Defect Mode</th><th class="text-end">Probability</th><th>Metallurgical Root Cause</th></tr>
                                </thead>
                                <tbody>
                                    {defects_html or "<tr><td colspan='3' class='text-success text-center'>No high risk defects predicted! Chemistry is within specs.</td></tr>"}
                                </tbody>
                            </table>
                        </div>
                        <div class="col-md-5">
                            <h6 class="fw-bold text-secondary mb-2"><i class="fa fa-wrench me-1"/>Shop-Floor Action Steps</h6>
                            <ul class="list-unstyled m-0" style="font-size: 13px;">
                                {actions_html or "<li class='text-success'>All parameters meet foundry standards.</li>"}
                            </ul>
                        </div>
                    </div>
                    <div class="mt-3 p-2 bg-light rounded text-muted">
                        <small><b>AI Metallurgical Assessment:</b> {summary}</small>
                    </div>
                </div>
            </div>
            """

            self.write({
                'ai_rejection_risk_percent': risk_pct,
                'ai_rejection_risk_level': risk_level,
                'ai_defect_predictions_html': html_content
            })

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('AI Defect Risk Prediction Complete'),
                    'message': _('Defect Risk Level: %s (Risk: %.1f%%)') % (risk_level.upper(), risk_pct),
                    'type': 'danger' if risk_level == 'high' else ('warning' if risk_level == 'medium' else 'success'),
                    'sticky': False,
                    'next': {
                        'type': 'ir.actions.client',
                        'tag': 'reload',
                    }
                }
            }

        except Exception as e:
            self.write({
                'ai_rejection_risk_level': 'low',
                'ai_defect_predictions_html': f"<div class='alert alert-danger'>AI Risk Assessment Error: {str(e)}</div>"
            })
            raise e

    def _revert_molding_rejection(self, quantity):
        remaining = quantity
        for mold in self.molding_production_ids:
            if remaining <= 0.0:
                break
            reverted = min(remaining, mold.rej_qty)
            mold.write({
                'ok_qty': mold.ok_qty + reverted,
                'rej_qty': mold.rej_qty - reverted,
            })
            remaining -= reverted

    def _apply_molding_rejection(self, quantity):
        remaining = quantity
        for mold in self.molding_production_ids:
            if remaining <= 0.0:
                break
            rejected = min(remaining, mold.ok_qty)
            mold.write({
                'ok_qty': mold.ok_qty - rejected,
                'rej_qty': mold.rej_qty + rejected,
                'rejection_reason': self.rejection_reason or mold.rejection_reason,
            })
            remaining -= rejected

    def action_register(self):
        self.ensure_one()
        return {
            'name': 'Register',
            'type': 'ir.actions.act_window',
            'res_model': 'molding.rejection.register.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_entry_id': self.id,
                'default_from_date': self.date,
                'default_to_date': self.date,
            }
        }

    def action_clear_filters(self):
        self.ensure_one()
        self.write({
            'casting_id': False,
            'casting_code_id': False,
            'pattern_id': False,
            'molding_production_ids': [(5, 0, 0)],
        })
        return True

    def action_update(self):
        self.ensure_one()
        return True

    def action_view_rejection_reasons(self):
        self.ensure_one()
        return {
            'name': 'Rejection Reason',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.production.entry',
            'res_id': self.id,
            'view_mode': 'form',
            'view_id': self.env.ref('casting_management.view_casting_production_entry_reason_form').id,
            'target': 'new',
        }

    def _compute_core_stock(self, pattern_id, corebox_id, casting_id=None):
        return corebox_id.qty_available or 0.0

    def action_register_core_rejection(self):
        self.ensure_one()
        lines = []
        domain = [('core_ok', '=', True)]
        if self.corebox_id:
            domain.append(('id', '=', self.corebox_id.id))
        if self.pattern_id:
            domain.append(('pattern_id', '=', self.pattern_id.id))
        elif self.casting_id and self.casting_id.pattern_id:
            domain.append(('pattern_id', '=', self.casting_id.pattern_id.id))

        coreboxes = self.env['product.template'].search(domain)
        for cb in coreboxes:
            pat = cb.pattern_id or self.pattern_id or (self.casting_id and self.casting_id.pattern_id)
            if not pat:
                continue

            stock = self._compute_core_stock(pat, cb, self.casting_id)

            # If corebox is not explicitly selected in filter, skip if stock <= 0
            if not self.corebox_id and stock <= 0:
                continue

            lines.append((0, 0, {
                'pattern_id': pat.id,
                'corebox_id': cb.id,
                'stock_qty': stock,
                'rej_qty': 0.0,
                'reason': False,
            }))
        self.write({
            'core_rejection_line_ids': [(5, 0, 0)] + lines
        })
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_clear_core_filters(self):
        self.ensure_one()
        self.write({
            'casting_id': False,
            'casting_code_id': False,
            'pattern_id': False,
            'corebox_id': False,
            'core_rejection_line_ids': [(5, 0, 0)],
        })
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_search_casting_rejection(self):
        self.ensure_one()
        casting = self.casting_id
        if not casting:
            raise UserError(_("Please select a Casting Name first."))
        casting_code = self.casting_code_id
        heat_no = self.filter_heat_no_id
        process = self.filter_process
        from_date = self.from_date
        to_date = self.to_date

        # 1. Fetch all poured quantities (registered only)
        pouring_domain = [
            ('casting_id', '=', casting.id),
            ('pouring_id.state', '=', 'registered')
        ]
        if self.metal_grade_id:
            pouring_domain.append(('pouring_id.heat_no_id.metal_grade_id', '=', self.metal_grade_id.id))
        pouring_lines = self.env['casting.pouring.entry.line'].search(pouring_domain)
        pouring_lines = sorted(pouring_lines, key=lambda l: (l.pouring_id.date or fields.Date.today(), l.id))
        
        poured_batches = []
        for pl in pouring_lines:
            if pl.pouring_id.heat_no_id:
                poured_batches.append({
                    'heat_id': pl.pouring_id.heat_no_id.id,
                    'metal_grade_id': pl.pouring_id.heat_no_id.metal_grade_id.id if pl.pouring_id.heat_no_id.metal_grade_id else False,
                    'qty': pl.qty
                })

        # 2. For each stage, allocate entries to these poured batches to get virtual/actual heat lines
        stages_to_process = ['knockout', 'fettling', 'shotblast', 'grinder', 'visual_inspection', 'painting', 'galvanize', 'machining', 'ced_coating', 'oil_deeping', 'finish_goods']
        
        entry_heat_lines = {}
        for stg in stages_to_process:
            stg_domain = [
                ('casting_id', '=', casting.id),
                ('stage', '=', stg),
                ('state', '=', 'registered')
            ]
            if self.metal_grade_id:
                stg_domain.append(('metal_grade_id', '=', self.metal_grade_id.id))
            stg_entries = self.env['casting.production.entry'].search(stg_domain, order='date asc, id asc')
            
            available_batches = [dict(b) for b in poured_batches]
            for prod in stg_entries:
                if prod.heat_line_ids:
                    for hl in prod.heat_line_ids:
                        h_id = hl.heat_no_id.id
                        h_qty = hl.qty
                        for ab in available_batches:
                            if ab['heat_id'] == h_id:
                                sub = min(ab['qty'], h_qty)
                                ab['qty'] -= sub
                                h_qty -= sub
                                if h_qty <= 0:
                                    break
            
            for prod in stg_entries:
                lines_list = []
                if prod.heat_line_ids:
                    for hl in prod.heat_line_ids:
                        lines_list.append({
                            'heat_id': hl.heat_no_id.id,
                            'metal_grade_id': hl.heat_no_id.metal_grade_id.id if hl.heat_no_id.metal_grade_id else False,
                            'qty': hl.qty
                        })
                else:
                    rem_qty = prod.qty
                    for ab in available_batches:
                        if ab['qty'] > 0:
                            alloc = min(ab['qty'], rem_qty)
                            if alloc > 0:
                                lines_list.append({
                                    'heat_id': ab['heat_id'],
                                    'metal_grade_id': ab['metal_grade_id'],
                                    'qty': alloc
                                })
                                ab['qty'] -= alloc
                                rem_qty -= alloc
                            if rem_qty <= 0:
                                break
                entry_heat_lines[prod.id] = lines_list

        # 3. Find rejection lines (excluding current record, registered only)
        rej_domain = [
            ('production_id.casting_id', '=', casting.id),
            ('production_id', '!=', self.id),
            ('production_id.stage', '=', 'casting_rejection_entry'),
            ('production_id.state', '=', 'registered')
        ]
        if self.metal_grade_id:
            rej_domain.append(('metal_grade_id', '=', self.metal_grade_id.id))
        rejection_lines = self.env['casting.production.casting.rejection.line'].search(rej_domain)
        
        rej_totals = {}
        for rl in rejection_lines:
            key = (rl.heat_no_id.id, rl.process)
            rej_totals[key] = rej_totals.get(key, 0.0) + rl.rej_qty

        # Add direct rejections from production entries
        for stg in stages_to_process:
            stg_domain = [
                ('casting_id', '=', casting.id),
                ('stage', '=', stg),
                ('state', '=', 'registered')
            ]
            if self.metal_grade_id:
                stg_domain.append(('metal_grade_id', '=', self.metal_grade_id.id))
            stg_entries = self.env['casting.production.entry'].search(stg_domain)
            for prod in stg_entries:
                if prod.rej_qty > 0.0:
                    p_lines = entry_heat_lines.get(prod.id, [])
                    total_entry_heat_qty = sum(pl['qty'] for pl in p_lines)
                    for pl in p_lines:
                        h_id = pl['heat_id']
                        if total_entry_heat_qty > 0:
                            prop_rej = prod.rej_qty * (pl['qty'] / total_entry_heat_qty)
                        else:
                            prop_rej = 0.0
                        key = (h_id, stg)
                        rej_totals[key] = rej_totals.get(key, 0.0) + prop_rej

        # 4. Compute transferred totals
        transferred_totals = {}
        for stg in stages_to_process:
            stg_domain = [
                ('casting_id', '=', casting.id),
                ('stage', '=', stg),
                ('state', '=', 'registered')
            ]
            if self.metal_grade_id:
                stg_domain.append(('metal_grade_id', '=', self.metal_grade_id.id))
            stg_entries = self.env['casting.production.entry'].search(stg_domain, order='date asc, id asc')
            
            next_stages = self.get_next_stages(casting, self.metal_grade_id, stg)
            
            for prod in stg_entries:
                p_lines = entry_heat_lines.get(prod.id, [])
                for pl in p_lines:
                    h_id = pl['heat_id']
                    
                    t_qty = 0.0
                    for ns in next_stages:
                        ns_domain = [
                            ('casting_id', '=', casting.id),
                            ('stage', '=', ns),
                            ('state', '=', 'registered')
                        ]
                        if self.metal_grade_id:
                            ns_domain.append(('metal_grade_id', '=', self.metal_grade_id.id))
                        ns_entries = self.env['casting.production.entry'].search(ns_domain, order='date asc, id asc')
                        for ns_prod in ns_entries:
                            for nsl in entry_heat_lines.get(ns_prod.id, []):
                                if nsl['heat_id'] == h_id:
                                    t_qty += nsl['qty']
                                    
                    transferred_totals[(h_id, stg)] = transferred_totals.get((h_id, stg), 0.0) + t_qty

        # 5. Build consumed tracker
        consumed_tracker = {}
        all_keys = set(list(transferred_totals.keys()) + list(rej_totals.keys()))
        for key in all_keys:
            consumed_tracker[key] = transferred_totals.get(key, 0.0) + rej_totals.get(key, 0.0)

        # 6. Find production entries matching filters
        domain = [
            ('casting_id', '=', casting.id),
            ('stage', 'in', stages_to_process),
            ('state', '=', 'registered')
        ]
        if self.metal_grade_id:
            domain.append(('metal_grade_id', '=', self.metal_grade_id.id))
        if process:
            domain.append(('stage', '=', process))
        if from_date:
            domain.append(('date', '>=', from_date))
        if to_date:
            domain.append(('date', '<=', to_date))

        production_entries = self.env['casting.production.entry'].search(domain, order='date asc, id asc')

        # 7. Generate search results lines including downstream stages (Finish Goods)
        lines = []
        poured_heat_ids = [b['heat_id'] for b in poured_batches if b.get('heat_id')]
        if heat_no:
            heats_to_process = [heat_no]
        elif poured_heat_ids:
            heats_to_process = self.env['casting.melting.entry'].search([('id', 'in', poured_heat_ids)])
        else:
            heats_to_process = []

        target_stages = [process] if process else stages_to_process

        for h in heats_to_process:
            h_id = h.id
            h_entries = [p for p in production_entries if any(pl['heat_id'] == h_id for pl in entry_heat_lines.get(p.id, []))]
            
            registered_stages = {}
            latest_date = fields.Date.today()
            latest_metal = h.metal_grade_id.id if h.metal_grade_id else (self.metal_grade_id.id if self.metal_grade_id else False)
            last_stock_qty = 0.0
            
            for prod in sorted(h_entries, key=lambda p: (stages_to_process.index(p.stage) if p.stage in stages_to_process else 99)):
                p_lines = entry_heat_lines.get(prod.id, [])
                for pl in p_lines:
                    if pl['heat_id'] == h_id:
                        already_rejected = rej_totals.get((h_id, prod.stage), 0.0)
                        stock_qty = max(0.0, pl['qty'] - already_rejected)
                        if stock_qty > 0.0:
                            registered_stages[prod.stage] = {
                                'production_date': prod.date,
                                'metal_grade_id': pl['metal_grade_id'],
                                'stock_qty': stock_qty,
                            }
                            latest_date = prod.date or latest_date
                            if pl['metal_grade_id']:
                                latest_metal = pl['metal_grade_id']
                            last_stock_qty = stock_qty

            if not last_stock_qty and poured_batches:
                for pb in poured_batches:
                    if pb['heat_id'] == h_id:
                        last_stock_qty = pb['qty']
                        break

            # Active stages: registered process stages for this heat + finish_goods
            active_stages = [stg for stg in stages_to_process if stg in registered_stages]
            if 'finish_goods' not in active_stages and last_stock_qty > 0.0:
                active_stages.append('finish_goods')

            for stg in active_stages:
                if stg in registered_stages:
                    data = registered_stages[stg]
                    lines.append((0, 0, {
                        'heat_no_id': h_id,
                        'production_date': data['production_date'],
                        'metal_grade_id': data['metal_grade_id'],
                        'base_stock_qty': data['stock_qty'],
                        'stock_qty': data['stock_qty'],
                        'process': stg,
                        'rej_qty': 0.0,
                    }))
                    last_stock_qty = data['stock_qty']
                elif last_stock_qty > 0.0:
                    already_rejected = rej_totals.get((h_id, stg), 0.0)
                    stg_stock = max(0.0, last_stock_qty - already_rejected)
                    if stg_stock > 0.0:
                        lines.append((0, 0, {
                            'heat_no_id': h_id,
                            'production_date': latest_date,
                            'metal_grade_id': latest_metal,
                            'base_stock_qty': stg_stock,
                            'stock_qty': stg_stock,
                            'process': stg,
                            'rej_qty': 0.0,
                        }))

        self.write({
            'casting_rejection_line_ids': [(5, 0, 0)] + lines
        })
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_clear_casting_filters(self):
        self.ensure_one()
        self.write({
            'casting_id': False,
            'casting_code_id': False,
            'filter_heat_no_id': False,
            'filter_process': False,
            'from_date': False,
            'to_date': False,
            'casting_rejection_line_ids': [(5, 0, 0)],
        })
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_register_entry(self):
        self.ensure_one()
        if self.stage == 'casting_rejection_entry':
            return self.action_register_casting_rejection()
        self.write({'state': 'registered'})
        return True

    def action_register_casting_rejection(self):
        self.ensure_one()
        for line in self.casting_rejection_line_ids:
            if line.rej_qty > line.stock_qty:
                raise UserError(_("Rejection quantity cannot exceed available stock for Heat %s.") % line.heat_no_id.name)
        
        self.write({'state': 'registered'})

        # Post stock for finish goods stock with heat lot number
        fg_lines = self.casting_rejection_line_ids.filtered(lambda l: l.process == 'finish_goods')
        if not fg_lines and self.casting_rejection_line_ids:
            fg_lines = [self.casting_rejection_line_ids[-1]]
            
        for line in fg_lines:
            if line.stock_qty > 0.0 and self.casting_id:
                product = self.casting_id.product_variant_id
                if product:
                    warehouse = self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id)], limit=1)
                    if not warehouse:
                        warehouse = self.env['stock.warehouse'].search([], limit=1)
                    location = warehouse.lot_stock_id if warehouse else self.env['stock.location'].search([('usage', '=', 'internal')], limit=1)
                    if location:
                        lot_name = line.heat_no_id.heat_no if line.heat_no_id and line.heat_no_id.heat_no else (line.heat_no_id.name if line.heat_no_id else False)
                        lot = False
                        if lot_name:
                            lot = self.env['stock.lot'].sudo().search([
                                ('name', '=', lot_name),
                                ('product_id', '=', product.id),
                                '|', ('company_id', '=', False), ('company_id', '=', self.env.company.id)
                            ], limit=1)
                            if not lot:
                                lot = self.env['stock.lot'].sudo().create({
                                    'name': lot_name,
                                    'product_id': product.id,
                                    'company_id': False,
                                })
                        
                        try:
                            self.env['stock.quant'].sudo()._update_available_quantity(
                                product, location, line.stock_qty, lot_id=lot
                            )
                        except Exception:
                            quant = self.env['stock.quant'].sudo().search([
                                ('product_id', '=', product.id),
                                ('location_id', '=', location.id),
                                ('lot_id', '=', lot.id if lot else False),
                            ], limit=1)
                            if quant:
                                quant.sudo().write({'quantity': quant.quantity + line.stock_qty})
                            else:
                                self.env['stock.quant'].sudo().create({
                                    'product_id': product.id,
                                    'location_id': location.id,
                                    'lot_id': lot.id if lot else False,
                                    'quantity': line.stock_qty,
                                    'reserved_quantity': 0.0,
                                })

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': _('Casting Rejection registered and %s qty added to product stock under Heat lot successfully.') % (fg_lines[0].stock_qty if fg_lines else 0),
                'sticky': False,
                'next': {'type': 'ir.actions.client', 'tag': 'reload'},
            }
        }

    @api.depends(
        'rej_bc', 'rej_bh', 'rej_bi', 'rej_bm', 'rej_cd', 'rej_chem', 'rej_crk',
        'rej_cs', 'rej_em', 'rej_exmc', 'rej_fd', 'rej_hh', 'rej_inc', 'rej_kd',
        'rej_lh', 'rej_mb', 'rej_ml', 'rej_mr', 'rej_ous', 'rej_out', 'rej_scar',
        'rej_sd', 'rej_sdc', 'rej_shr', 'rej_sldr', 'rej_sp', 'rej_swe', 'rej_ucd', 'rej_woc',
        'casting_rejection_line_ids.rej_qty', 'core_rejection_line_ids.rej_qty', 'stage'
    )
    def _compute_rej_qty_sum(self):
        for rec in self:
            if rec.stage == 'casting_rejection_entry':
                rec.rej_qty = sum(rec.casting_rejection_line_ids.mapped('rej_qty'))
            elif rec.stage == 'core_rejection_entry':
                rec.rej_qty = sum(rec.core_rejection_line_ids.mapped('rej_qty'))
            else:
                rec.rej_qty = (
                    rec.rej_bc + rec.rej_bh + rec.rej_bi + rec.rej_bm + rec.rej_cd +
                    rec.rej_chem + rec.rej_crk + rec.rej_cs + rec.rej_em + rec.rej_exmc +
                    rec.rej_fd + rec.rej_hh + rec.rej_inc + rec.rej_kd + rec.rej_lh +
                    rec.rej_mb + rec.rej_ml + rec.rej_mr + rec.rej_ous + rec.rej_out +
                    rec.rej_scar + rec.rej_sd + rec.rej_sdc + rec.rej_shr + rec.rej_sldr +
                    rec.rej_sp + rec.rej_swe + rec.rej_ucd + rec.rej_woc
                )

    @api.depends('core_rejection_line_ids.reason')
    def _compute_core_reason(self):
        REASON_LABELS = {
            'blow_hole': 'Blow Hole',
            'sand_inclusion': 'Sand Inclusion',
            'pin_hole': 'Pin Hole',
            'crack': 'Crack',
            'shrinkage': 'Shrinkage',
            'slag_inclusion': 'Slag Inclusion',
            'cold_shut': 'Cold Shut',
            'misrun': 'Misrun',
            'pour_short': 'Pour Short',
            'short_pouring': 'Short Pouring',
            'extra_metal': 'Extra Metal',
            'cold': 'Cold',
            'blow_holes': 'Blow Holes',
            'scar': 'Scar',
            'mould_shift': 'Mould Shift',
            'mould_leakage': 'Mould Leakage',
            'fettling_damage': 'Fettling Damage',
            'extra_metal_on_core_area': 'Extra Metal On Core Area',
            'defect': 'General Defect',
            'other': 'Other',
        }
        for rec in self:
            reasons = []
            for line in rec.core_rejection_line_ids:
                if line.reason and line.reason not in reasons:
                    reasons.append(line.reason)
            rec.core_reason = ', '.join(
                REASON_LABELS.get(r, r) for r in reasons
            ) if reasons else False

    @api.onchange('heat_reason_month', 'heat_reason_year')
    def _onchange_heat_reason_period(self):
        if self.heat_reason_month and self.heat_reason_year:
            import calendar
            from datetime import date
            
            try:
                month = int(self.heat_reason_month)
                year = int(self.heat_reason_year)
            except ValueError:
                return
                
            _, last_day = calendar.monthrange(year, month)
            
            # Clear lines
            self.heat_reason_line_ids = [(5, 0, 0)]
            
            # Create lines for all days of the month
            lines = []
            for day in range(1, last_day + 1):
                d = date(year, month, day)
                lines.append((0, 0, {
                    'date': d,
                }))
            self.heat_reason_line_ids = lines

    @api.onchange('power_month', 'power_year')
    def _onchange_power_period(self):
        if self.power_month and self.power_year:
            import calendar
            from datetime import date
            
            try:
                month = int(self.power_month)
                year = int(self.power_year)
            except ValueError:
                return
                
            _, last_day = calendar.monthrange(year, month)
            
            # Clear lines
            self.furnace_line_ids = [(5, 0, 0)]
            self.auxillary_line_ids = [(5, 0, 0)]
            self.vf1_line_ids = [(5, 0, 0)]
            
            # Create lines for all 3 meters
            furnace_lines = []
            auxillary_lines = []
            vf1_lines = []
            for day in range(1, last_day + 1):
                d = date(year, month, day)
                
                # Fetch total difference from melting processes of this day
                melting_entries = self.env['casting.melting.entry'].search([('date', '=', d)])
                total_diff = sum(m.meter_difference for m in melting_entries)
                
                furnace_lines.append((0, 0, {
                    'date': d,
                    'start_unit_kwh': 0.0,
                    'end_unit_kwh': total_diff,
                }))
                auxillary_lines.append((0, 0, {
                    'date': d,
                }))
                vf1_lines.append((0, 0, {
                    'date': d,
                }))
            self.furnace_line_ids = furnace_lines
            self.auxillary_line_ids = auxillary_lines
            self.vf1_line_ids = vf1_lines

    @api.depends(
        'furnace_line_ids.diff_unit_kwh', 'furnace_line_ids.consumed_kvah',
        'auxillary_line_ids.diff_unit_kwh', 'auxillary_line_ids.consumed_kvah',
        'vf1_line_ids.diff_unit_kwh', 'vf1_line_ids.consumed_kvah',
        'furnace_mult_factor', 'furnace_unit_cost',
        'auxillary_mult_factor', 'auxillary_unit_cost',
        'vf1_mult_factor', 'vf1_unit_cost'
    )
    def _compute_power_summary(self):
        for rec in self:
            # Furnace
            rec.furnace_consume_unit = sum(rec.furnace_line_ids.mapped('diff_unit_kwh'))
            rec.furnace_consumed_kvah = sum(rec.furnace_line_ids.mapped('consumed_kvah'))
            rec.furnace_total_consume = rec.furnace_consume_unit * rec.furnace_mult_factor
            rec.furnace_power_cost = rec.furnace_total_consume * rec.furnace_unit_cost

            # Auxillary
            rec.auxillary_consume_unit = sum(rec.auxillary_line_ids.mapped('diff_unit_kwh'))
            rec.auxillary_consumed_kvah = sum(rec.auxillary_line_ids.mapped('consumed_kvah'))
            rec.auxillary_total_consume = rec.auxillary_consume_unit * rec.auxillary_mult_factor
            rec.auxillary_power_cost = rec.auxillary_total_consume * rec.auxillary_unit_cost

            # VF1
            rec.vf1_consume_unit = sum(rec.vf1_line_ids.mapped('diff_unit_kwh'))
            rec.vf1_consumed_kvah = sum(rec.vf1_line_ids.mapped('consumed_kvah'))
            rec.vf1_total_consume = rec.vf1_consume_unit * rec.vf1_mult_factor
            rec.vf1_power_cost = rec.vf1_total_consume * rec.vf1_unit_cost

    def action_clear_meter(self):
        self.ensure_one()
        for line in self.furnace_line_ids + self.auxillary_line_ids + self.vf1_line_ids:
            line.write({
                'start_unit_kwh': 0.0,
                'end_unit_kwh': 0.0,
                'starting_kvah': 0.0,
                'ending_kvah': 0.0,
            })
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_register_meter(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': _('Power Consumption Meter readings registered successfully.'),
                'sticky': False,
                'next': {'type': 'ir.actions.client', 'tag': 'reload'},
            }
        }

    def _find_or_create_heat_entry(self, heat_no_str):
        if not heat_no_str:
            return False
        raw_heat = str(heat_no_str).strip()
        clean_heat = raw_heat.lstrip('0')
        padded_heat = raw_heat.zfill(3)

        # 1. First priority: Exact match on heat_no or name
        heat_entry = self.env['casting.melting.entry'].search([
            '|', '|', '|',
            ('heat_no', '=ilike', raw_heat),
            ('heat_no', '=ilike', padded_heat),
            ('name', '=ilike', raw_heat),
            ('name', '=ilike', padded_heat)
        ], limit=1)

        if not heat_entry and clean_heat:
            heat_entry = self.env['casting.melting.entry'].search([
                '|', ('heat_no', '=ilike', clean_heat), ('name', '=ilike', clean_heat)
            ], limit=1)

        # 2. Second priority: Prefix match (e.g. "001" matching "001 (22260700007)")
        if not heat_entry:
            heat_entry = self.env['casting.melting.entry'].search([
                '|', '|', '|',
                ('heat_no', '=ilike', f"{raw_heat}%"),
                ('heat_no', '=ilike', f"{padded_heat}%"),
                ('name', '=ilike', f"{raw_heat}%"),
                ('name', '=ilike', f"{padded_heat}%")
            ], limit=1)
        
        # 3. Fallback: if not found, create heat entry cleanly
        if not heat_entry:
            furnace = self.env['casting.furnace'].search([], limit=1)
            shift = self.env['casting.shift'].search([], limit=1)
            grade = self.env['casting.metal.grade'].search([], limit=1)
            melter = self.env['hr.employee'].search([], limit=1)
            
            vals = {
                'heat_no': raw_heat,
                'name': raw_heat,
                'date': fields.Date.today(),
            }
            if furnace:
                vals['furnace_id'] = furnace.id
            if shift:
                vals['shift_id'] = shift.id
            if grade:
                vals['metal_grade_id'] = grade.id
            if melter:
                vals['melter_id'] = melter.id

            heat_entry = self.env['casting.melting.entry'].create(vals)

        return heat_entry

    def action_import_spectro_physical(self):
        self.ensure_one()
        import base64
        import csv
        import io
        from io import BytesIO
        import openpyxl

        self.total_records = 0
        self.records_inserted = 0
        self.records_failed = 0
        log_msgs = []

        # 1. Process Spectro File
        if self.spectro_file:
            log_msgs.append("--- Processing Spectro Readings ---")
            try:
                file_content = base64.b64decode(self.spectro_file)
                if self.spectro_filename and (self.spectro_filename.endswith('.xlsx') or self.spectro_filename.endswith('.xls')):
                    wb = openpyxl.load_workbook(filename=BytesIO(file_content), read_only=True, data_only=True)
                    sheet = wb.active
                    rows = list(sheet.iter_rows(values_only=True))
                else:
                    csv_data = file_content.decode('utf-8-sig', errors='ignore')
                    reader = csv.reader(io.StringIO(csv_data))
                    rows = list(reader)

                if len(rows) > 1:
                    headers = [str(h).strip().upper() if h else '' for h in rows[0]]
                    data_rows = rows[1:]
                    self.total_records += len(data_rows)
                    
                    if 'ELEMENT' in headers or 'CHEMICAL' in headers:
                        heat_idx = headers.index('HEAT NO') if 'HEAT NO' in headers else (headers.index('HEAT') if 'HEAT' in headers else 0)
                        reading_idx = headers.index('READING') if 'READING' in headers else 1
                        elem_idx = headers.index('ELEMENT') if 'ELEMENT' in headers else (headers.index('CHEMICAL') if 'CHEMICAL' in headers else 2)
                        val_idx = headers.index('VALUE') if 'VALUE' in headers else (headers.index('ACHIEVED') if 'ACHIEVED' in headers else 3)
                        
                        for row_num, row in enumerate(data_rows, start=2):
                            try:
                                if not row or len(row) <= max(heat_idx, reading_idx, elem_idx, val_idx):
                                    continue
                                heat_no_str = str(row[heat_idx]).strip()
                                reading_num = str(row[reading_idx]).strip()
                                element_name = str(row[elem_idx]).strip()
                                val = float(row[val_idx]) if row[val_idx] is not None else 0.0
                                
                                if not heat_no_str:
                                    continue
                                    
                                heat_entry = self._find_or_create_heat_entry(heat_no_str)
                                if not heat_entry:
                                    log_msgs.append(f"Row {row_num}: Heat No '{heat_no_str}' not found.")
                                    self.records_failed += 1
                                    continue
                                    
                                prod_entry = self.env['casting.production.entry'].search([
                                    ('heat_no_id', '=', heat_entry.id),
                                    ('stage', '=', 'chemical_analysis')
                                ], limit=1)
                                if not prod_entry:
                                    prod_entry = self.env['casting.production.entry'].create({
                                        'heat_no_id': heat_entry.id,
                                        'metal_grade_id': heat_entry.metal_grade_id.id if heat_entry.metal_grade_id else False,
                                        'stage': 'chemical_analysis',
                                        'date': fields.Date.today(),
                                        'state': 'registered',
                                    })
                                    prod_entry.action_load_chemical_properties()
                                    
                                if reading_num == '1':
                                    line_model = 'casting.production.chemical.reading.1.line'
                                    lines_field = prod_entry.chemical_reading_1_ids
                                elif reading_num == '2':
                                    line_model = 'casting.production.chemical.reading.2.line'
                                    lines_field = prod_entry.chemical_reading_2_ids
                                else:
                                    line_model = 'casting.production.chemical.reading.3.line'
                                    lines_field = prod_entry.chemical_reading_3_ids
                                    
                                existing_line = lines_field.filtered(lambda l: l.element_name.strip().upper() == element_name.upper())
                                if existing_line:
                                    existing_line[0].write({'achieved_val': val})
                                else:
                                    self.env[line_model].create({
                                        'production_id': prod_entry.id,
                                        'element_name': element_name,
                                        'achieved_val': val
                                    })
                                self.records_inserted += 1
                            except Exception as ex:
                                log_msgs.append(f"Row {row_num} Error: {ex}")
                                self.records_failed += 1
                    else:
                        heat_idx = headers.index('HEAT NO') if 'HEAT NO' in headers else (headers.index('HEAT') if 'HEAT' in headers else 0)
                        reading_idx = headers.index('READING') if 'READING' in headers else 1
                        
                        for row_num, row in enumerate(data_rows, start=2):
                            try:
                                if not row or len(row) <= max(heat_idx, reading_idx):
                                    continue
                                heat_no_str = str(row[heat_idx]).strip()
                                reading_num = str(row[reading_idx]).strip()
                                if not heat_no_str:
                                    continue
                                    
                                heat_entry = self._find_or_create_heat_entry(heat_no_str)
                                if not heat_entry:
                                    log_msgs.append(f"Row {row_num}: Heat No '{heat_no_str}' not found.")
                                    self.records_failed += 1
                                    continue
                                    
                                prod_entry = self.env['casting.production.entry'].search([
                                    ('heat_no_id', '=', heat_entry.id),
                                    ('stage', '=', 'chemical_analysis')
                                ], limit=1)
                                if not prod_entry:
                                    prod_entry = self.env['casting.production.entry'].create({
                                        'heat_no_id': heat_entry.id,
                                        'metal_grade_id': heat_entry.metal_grade_id.id if heat_entry.metal_grade_id else False,
                                        'stage': 'chemical_analysis',
                                        'date': fields.Date.today(),
                                        'state': 'registered',
                                    })
                                    prod_entry.action_load_chemical_properties()
                                    
                                if reading_num == '1':
                                    line_model = 'casting.production.chemical.reading.1.line'
                                    lines_field = prod_entry.chemical_reading_1_ids
                                elif reading_num == '2':
                                    line_model = 'casting.production.chemical.reading.2.line'
                                    lines_field = prod_entry.chemical_reading_2_ids
                                else:
                                    line_model = 'casting.production.chemical.reading.3.line'
                                    lines_field = prod_entry.chemical_reading_3_ids
                                    
                                for col_idx, col_val in enumerate(row):
                                    if col_idx in (heat_idx, reading_idx):
                                        continue
                                    elem_name = headers[col_idx]
                                    if not elem_name:
                                        continue
                                    val = float(col_val) if col_val is not None else 0.0
                                    
                                    existing_line = lines_field.filtered(lambda l: l.element_name.strip().upper() == elem_name)
                                    if existing_line:
                                        existing_line[0].write({'achieved_val': val})
                                    else:
                                        self.env[line_model].create({
                                            'production_id': prod_entry.id,
                                            'element_name': elem_name,
                                            'achieved_val': val
                                        })
                                self.records_inserted += 1
                            except Exception as ex:
                                log_msgs.append(f"Row {row_num} Error: {ex}")
                                self.records_failed += 1
            except Exception as e:
                log_msgs.append(f"Error parsing Spectro file: {e}")

        # 2. Process Physical/Mechanical File
        if self.physical_file:
            log_msgs.append("--- Processing Physical/Mechanical Properties ---")
            try:
                file_content = base64.b64decode(self.physical_file)
                if self.physical_filename and (self.physical_filename.endswith('.xlsx') or self.physical_filename.endswith('.xls')):
                    wb = openpyxl.load_workbook(filename=BytesIO(file_content), read_only=True, data_only=True)
                    sheet = wb.active
                    rows = list(sheet.iter_rows(values_only=True))
                else:
                    csv_data = file_content.decode('utf-8-sig', errors='ignore')
                    reader = csv.reader(io.StringIO(csv_data))
                    rows = list(reader)

                if len(rows) > 1:
                    headers = [str(h).strip().upper() if h else '' for h in rows[0]]
                    data_rows = rows[1:]
                    self.total_records += len(data_rows)
                    
                    if 'ELEMENT' in headers or 'PROPERTY' in headers or 'PHYSICAL' in headers:
                        heat_idx = headers.index('HEAT NO') if 'HEAT NO' in headers else (headers.index('HEAT') if 'HEAT' in headers else 0)
                        reading_idx = headers.index('READING') if 'READING' in headers else 1
                        elem_idx = headers.index('PROPERTY') if 'PROPERTY' in headers else (headers.index('ELEMENT') if 'ELEMENT' in headers else (headers.index('PHYSICAL') if 'PHYSICAL' in headers else 2))
                        val_idx = headers.index('VALUE') if 'VALUE' in headers else (headers.index('ACHIEVED') if 'ACHIEVED' in headers else 3)
                        
                        for row_num, row in enumerate(data_rows, start=2):
                            try:
                                if not row or len(row) <= max(heat_idx, reading_idx, elem_idx, val_idx):
                                    continue
                                heat_no_str = str(row[heat_idx]).strip()
                                reading_num = str(row[reading_idx]).strip()
                                element_name = str(row[elem_idx]).strip()
                                val = float(row[val_idx]) if row[val_idx] is not None else 0.0
                                
                                if not heat_no_str:
                                    continue
                                    
                                heat_entry = self._find_or_create_heat_entry(heat_no_str)
                                if not heat_entry:
                                    log_msgs.append(f"Row {row_num}: Heat No '{heat_no_str}' not found.")
                                    self.records_failed += 1
                                    continue
                                    
                                prod_entry = self.env['casting.production.entry'].search([
                                    ('heat_no_id', '=', heat_entry.id),
                                    ('stage', '=', 'mechanical_analysis')
                                ], limit=1)
                                if not prod_entry:
                                    prod_entry = self.env['casting.production.entry'].create({
                                        'heat_no_id': heat_entry.id,
                                        'metal_grade_id': heat_entry.metal_grade_id.id if heat_entry.metal_grade_id else False,
                                        'stage': 'mechanical_analysis',
                                        'date': fields.Date.today(),
                                        'state': 'registered',
                                    })
                                    prod_entry._load_properties()
                                    
                                if reading_num == '1':
                                    line_model = 'casting.production.mechanical.reading.1.line'
                                    lines_field = prod_entry.mechanical_reading_1_ids
                                elif reading_num == '2':
                                    line_model = 'casting.production.mechanical.reading.2.line'
                                    lines_field = prod_entry.mechanical_reading_2_ids
                                else:
                                    line_model = 'casting.production.mechanical.reading.3.line'
                                    lines_field = prod_entry.mechanical_reading_3_ids
                                    
                                existing_line = lines_field.filtered(lambda l: l.element_name.strip().upper() == element_name.upper())
                                if existing_line:
                                    existing_line[0].write({'achieved_val': val})
                                else:
                                    self.env[line_model].create({
                                        'production_id': prod_entry.id,
                                        'element_name': element_name,
                                        'achieved_val': val
                                    })
                                self.records_inserted += 1
                            except Exception as ex:
                                log_msgs.append(f"Row {row_num} Error: {ex}")
                                self.records_failed += 1
                    else:
                        heat_idx = headers.index('HEAT NO') if 'HEAT NO' in headers else (headers.index('HEAT') if 'HEAT' in headers else 0)
                        reading_idx = headers.index('READING') if 'READING' in headers else 1
                        
                        for row_num, row in enumerate(data_rows, start=2):
                            try:
                                if not row or len(row) <= max(heat_idx, reading_idx):
                                    continue
                                heat_no_str = str(row[heat_idx]).strip()
                                reading_num = str(row[reading_idx]).strip()
                                if not heat_no_str:
                                    continue
                                    
                                heat_entry = self._find_or_create_heat_entry(heat_no_str)
                                if not heat_entry:
                                    log_msgs.append(f"Row {row_num}: Heat No '{heat_no_str}' not found.")
                                    self.records_failed += 1
                                    continue
                                    
                                prod_entry = self.env['casting.production.entry'].search([
                                    ('heat_no_id', '=', heat_entry.id),
                                    ('stage', '=', 'mechanical_analysis')
                                ], limit=1)
                                if not prod_entry:
                                    prod_entry = self.env['casting.production.entry'].create({
                                        'heat_no_id': heat_entry.id,
                                        'metal_grade_id': heat_entry.metal_grade_id.id if heat_entry.metal_grade_id else False,
                                        'stage': 'mechanical_analysis',
                                        'date': fields.Date.today(),
                                        'state': 'registered',
                                    })
                                    prod_entry._load_properties()
                                    
                                if reading_num == '1':
                                    line_model = 'casting.production.mechanical.reading.1.line'
                                    lines_field = prod_entry.mechanical_reading_1_ids
                                elif reading_num == '2':
                                    line_model = 'casting.production.mechanical.reading.2.line'
                                    lines_field = prod_entry.mechanical_reading_2_ids
                                else:
                                    line_model = 'casting.production.mechanical.reading.3.line'
                                    lines_field = prod_entry.mechanical_reading_3_ids
                                    
                                for col_idx, col_val in enumerate(row):
                                    if col_idx in (heat_idx, reading_idx):
                                        continue
                                    elem_name = headers[col_idx]
                                    if not elem_name:
                                        continue
                                    val = float(col_val) if col_val is not None else 0.0
                                    
                                    existing_line = lines_field.filtered(lambda l: l.element_name.strip().upper() == elem_name)
                                    if existing_line:
                                        existing_line[0].write({'achieved_val': val})
                                    else:
                                        self.env[line_model].create({
                                            'production_id': prod_entry.id,
                                            'element_name': elem_name,
                                            'achieved_val': val
                                        })
                                self.records_inserted += 1
                            except Exception as ex:
                                log_msgs.append(f"Row {row_num} Error: {ex}")
                                self.records_failed += 1
            except Exception as e:
                log_msgs.append(f"Error parsing Physical properties file: {e}")

        if not log_msgs:
            log_msgs.append("No files were uploaded.")
            
        self.upload_log = "\n".join(log_msgs)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Import Completed'),
                'message': _('Records inserted: %s, failed: %s') % (self.records_inserted, self.records_failed),
                'sticky': True,
                'next': {'type': 'ir.actions.client', 'tag': 'reload'},
            }
        }

    def action_clear_upload(self):
        self.ensure_one()
        self.write({
            'spectro_file': False,
            'spectro_filename': False,
            'physical_file': False,
            'physical_filename': False,
            'total_records': 0,
            'records_inserted': 0,
            'records_failed': 0,
            'upload_log': False,
        })
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def _deduct_core_box_stock(self, corebox_id, qty):
        if not corebox_id or qty <= 0.0:
            return
        product = corebox_id.product_variant_id or self.env['product.product'].search([('product_tmpl_id', '=', corebox_id.id)], limit=1)
        if not product:
            return
        warehouse = self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id)], limit=1)
        location = warehouse.lot_stock_id if warehouse else False
        if not location:
            location = self.env['stock.location'].search([('usage', '=', 'internal'), ('company_id', '=', self.env.company.id)], limit=1)
        if not location:
            location = self.env['stock.location'].search([('usage', '=', 'internal')], limit=1)
        if not location:
            return

        quants = self.env['stock.quant'].search([
            ('product_id', '=', product.id),
            ('location_id.usage', '=', 'internal'),
            ('quantity', '>', 0.0),
        ], order='id asc')
        if not quants:
            quants = self.env['stock.quant'].search([
                ('product_id', '=', product.id),
                ('location_id.usage', '=', 'internal'),
            ], order='id asc')

        rem = qty
        for q in quants:
            if rem <= 0:
                break
            deduct = min(rem, q.quantity)
            q.write({'quantity': max(0.0, q.quantity - deduct)})
            rem -= deduct
        if rem > 0 and quants:
            quants[0].write({'quantity': max(0.0, quants[0].quantity - rem)})

    def _add_core_box_stock(self, corebox_id, qty):
        if not corebox_id or qty <= 0.0:
            return
        product = corebox_id.product_variant_id or self.env['product.product'].search([('product_tmpl_id', '=', corebox_id.id)], limit=1)
        if not product:
            return
        warehouse = self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id)], limit=1)
        location = warehouse.lot_stock_id if warehouse else False
        if not location:
            location = self.env['stock.location'].search([('usage', '=', 'internal'), ('company_id', '=', self.env.company.id)], limit=1)
        if not location:
            location = self.env['stock.location'].search([('usage', '=', 'internal')], limit=1)
        if not location:
            return

        quants = self.env['stock.quant'].search([
            ('product_id', '=', product.id),
            ('location_id.usage', '=', 'internal'),
        ], order='id asc')
        if quants:
            quants[0].write({'quantity': quants[0].quantity + qty})
        else:
            self.env['stock.quant'].create({
                'product_id': product.id,
                'location_id': location.id,
                'quantity': qty,
            })

    def _revert_core_rejection(self):
        for line in self.core_rejection_line_ids:
            if line.rej_qty <= 0.0:
                continue
            self._add_core_box_stock(line.corebox_id, line.rej_qty)

            remaining = line.rej_qty
            prod_lines = self.env['casting.core.production.line'].search([
                ('production_id.pattern_id', '=', line.pattern_id.id),
                ('production_id.corebox_id', '=', line.corebox_id.id),
                ('rej_qty', '>', 0.0)
            ], order='id desc')
            
            for p_line in prod_lines:
                if remaining <= 0.0:
                    break
                reverted = min(remaining, p_line.rej_qty)
                p_line.write({
                    'ok_qty': p_line.ok_qty + reverted,
                    'rej_qty': p_line.rej_qty - reverted,
                    'ok_weight': (p_line.ok_qty + reverted) * p_line.weight,
                    'rej_weight': (p_line.rej_qty - reverted) * p_line.weight,
                })
                remaining -= reverted

    def _apply_core_rejection(self):
        for line in self.core_rejection_line_ids:
            if line.rej_qty <= 0.0:
                continue
            self._deduct_core_box_stock(line.corebox_id, line.rej_qty)

            remaining = line.rej_qty
            prod_lines = self.env['casting.core.production.line'].search([
                ('production_id.pattern_id', '=', line.pattern_id.id),
                ('production_id.corebox_id', '=', line.corebox_id.id),
                ('ok_qty', '>', 0.0)
            ], order='id asc')
            
            for p_line in prod_lines:
                if remaining <= 0.0:
                    break
                rejected = min(remaining, p_line.ok_qty)
                p_line.write({
                    'ok_qty': p_line.ok_qty - rejected,
                    'rej_qty': p_line.rej_qty + rejected,
                    'ok_weight': (p_line.ok_qty - rejected) * p_line.weight,
                    'rej_weight': (p_line.rej_qty + rejected) * p_line.weight,
                })
                remaining -= rejected

    @api.onchange('from_date', 'to_date')
    def _onchange_dates(self):
        domain = []
        if self.from_date:
            domain.append(('date', '>=', self.from_date))
        if self.to_date:
            domain.append(('date', '<=', self.to_date))
        return {'domain': {'heat_no_id': domain}}

    @api.onchange('heat_no_id')
    def _onchange_heat_no_id(self):
        if self.heat_no_id:
            self.metal_grade_id = self.heat_no_id.metal_grade_id.id
            self.date = self.heat_no_id.date
            self._load_properties()

    def action_load_chemical_properties(self):
        self.ensure_one()
        self._load_properties()
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_load_mechanical_properties(self):
        self.ensure_one()
        self._load_properties()
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_load_micro_properties(self):
        self.ensure_one()
        self._load_properties()
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def _load_properties(self):
        if not self.metal_grade_id:
            return
            
        if self.stage == 'chemical_analysis':
            self.chemical_reading_1_ids = [(5, 0, 0)]
            self.chemical_reading_2_ids = [(5, 0, 0)]
            self.chemical_reading_3_ids = [(5, 0, 0)]
            
            lines_1 = []
            lines_2 = []
            lines_3 = []
            for line in self.metal_grade_id.chemical_line_ids:
                lines_1.append((0, 0, {
                    'element_name': line.element_name,
                    'min_val': line.min_val,
                    'max_val': line.max_val,
                }))
                lines_2.append((0, 0, {
                    'element_name': line.element_name,
                    'min_val': line.min_val,
                    'max_val': line.max_val,
                }))
                lines_3.append((0, 0, {
                    'element_name': line.element_name,
                    'min_val': line.min_val,
                    'max_val': line.max_val,
                }))
                
            self.chemical_reading_1_ids = lines_1
            self.chemical_reading_2_ids = lines_2
            self.chemical_reading_3_ids = lines_3
            
        elif self.stage == 'mechanical_analysis':
            self.mechanical_reading_1_ids = [(5, 0, 0)]
            self.mechanical_reading_2_ids = [(5, 0, 0)]
            self.mechanical_reading_3_ids = [(5, 0, 0)]
            
            lines_1 = []
            lines_2 = []
            lines_3 = []
            for line in self.metal_grade_id.mechanical_line_ids:
                lines_1.append((0, 0, {
                    'element_name': line.element_name,
                    'min_val': line.min_val,
                    'max_val': line.max_val,
                }))
                lines_2.append((0, 0, {
                    'element_name': line.element_name,
                    'min_val': line.min_val,
                    'max_val': line.max_val,
                }))
                lines_3.append((0, 0, {
                    'element_name': line.element_name,
                    'min_val': line.min_val,
                    'max_val': line.max_val,
                }))
                
            self.mechanical_reading_1_ids = lines_1
            self.mechanical_reading_2_ids = lines_2
            self.mechanical_reading_3_ids = lines_3

        elif self.stage == 'micro_analysis':
            self.micro_reading_1_ids = [(5, 0, 0)]
            self.micro_reading_2_ids = [(5, 0, 0)]
            self.micro_reading_3_ids = [(5, 0, 0)]
            
            lines_1 = []
            lines_2 = []
            lines_3 = []
            for line in self.metal_grade_id.microstructure_line_ids:
                lines_1.append((0, 0, {
                    'element_name': line.element_name,
                    'min_val': line.min_val,
                    'max_val': line.max_val,
                }))
                lines_2.append((0, 0, {
                    'element_name': line.element_name,
                    'min_val': line.min_val,
                    'max_val': line.max_val,
                }))
                lines_3.append((0, 0, {
                    'element_name': line.element_name,
                    'min_val': line.min_val,
                    'max_val': line.max_val,
                }))
                
            self.micro_reading_1_ids = lines_1
            self.micro_reading_2_ids = lines_2
            self.micro_reading_3_ids = lines_3

    def action_register_chemical_analysis(self):
        self.ensure_one()
        return True

    # Legacy fields (kept for compatibility)
    product_id = fields.Many2one('product.template', string='Casting (Legacy)', domain="[('casting_ok', '=', True)]")
    operator_name = fields.Char(string='Operator Name')
    remarks = fields.Text(string='Remarks (Legacy)')

    def _compute_display_name(self):
        for record in self:
            stage_name = dict(self._fields['stage'].selection).get(record.stage, '').upper()
            prod_name = record.casting_id.name or record.product_id.name or ''
            date_str = str(record.date) if record.date else ''
            record.display_name = f"{stage_name} - {prod_name} - {date_str}"

    @api.depends('stage', 'casting_id', 'metal_grade_id')
    def _compute_prev_process(self):
        for rec in self:
            prev_stage = rec.get_prev_stage()
            if prev_stage:
                rec.prev_process = rec._stage_to_process_name(prev_stage)
            else:
                rec.prev_process = False

    @api.depends('date', 'name')
    def _compute_sequence_display(self):
        for idx, rec in enumerate(self):
            rec.sequence_display = str(idx + 1)

    @api.depends('qty', 'casting_id')
    def _compute_ced_weights(self):
        for rec in self:
            pre_wt = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)
            ced_wt = rec.qty * (rec.casting_id.spec_invoice_weight or 0.0)
            rec.pre_ced_weight = pre_wt
            rec.ced_weight = ced_wt
            rec.process_loss = max(0.0, pre_wt - ced_wt)

    @api.depends('qty', 'casting_id')
    def _compute_fet_weights(self):
        for rec in self:
            pre_wt = rec.qty * (rec.casting_id.spec_gross_weight or 0.0)
            fet_wt = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)
            rec.pre_fet_weight = pre_wt
            rec.fet_weight = fet_wt
            rec.fet_process_loss = max(0.0, pre_wt - fet_wt)

    @api.depends('qty', 'casting_id')
    def _compute_fg_weights(self):
        for rec in self:
            pre_wt = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)
            fg_wt = rec.qty * (rec.casting_id.spec_invoice_weight or 0.0)
            rec.pre_fg_weight = pre_wt
            rec.fg_weight = fg_wt
            rec.fg_process_loss = max(0.0, pre_wt - fg_wt)

    @api.depends('qty', 'casting_id')
    def _compute_fsi_weights(self):
        for rec in self:
            pre_wt = rec.qty * (rec.casting_id.spec_gross_weight or 0.0)
            fsi_wt = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)
            rec.pre_fsi_weight = pre_wt
            rec.fsi_weight = fsi_wt
            rec.fsi_process_loss = max(0.0, pre_wt - fsi_wt)

    @api.depends('qty', 'casting_id')
    def _compute_galv_weights(self):
        for rec in self:
            pre_wt = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)
            galv_wt = rec.qty * (rec.casting_id.spec_invoice_weight or 0.0)
            rec.pre_galv_weight = pre_wt
            rec.galv_weight = galv_wt
            rec.galv_process_loss = max(0.0, pre_wt - galv_wt)

    @api.depends('qty', 'casting_id')
    def _compute_gr_weights(self):
        for rec in self:
            pre_wt = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)
            gr_wt = rec.qty * (rec.casting_id.spec_invoice_weight or 0.0)
            rec.pre_gr_weight = pre_wt
            rec.gr_weight = gr_wt
            rec.gr_process_loss = max(0.0, pre_wt - gr_wt)

    @api.depends('qty', 'casting_id')
    def _compute_ht2_weights(self):
        for rec in self:
            pre_wt = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)
            ht_wt = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)
            rec.pre_ht2_weight = pre_wt
            rec.ht2_weight = ht_wt
            rec.ht2_process_loss = max(0.0, pre_wt - ht_wt)

    @api.depends('qty', 'casting_id')
    def _compute_production_weight(self):
        for rec in self:
            rec.production_weight = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)

    @api.depends('qty', 'casting_id')
    def _compute_ko_weights(self):
        for rec in self:
            pre_wt = rec.qty * (rec.casting_id.spec_gross_weight or 0.0)
            ko_wt = rec.qty * (rec.casting_id.spec_gross_weight or 0.0)
            rec.pre_ko_weight = pre_wt
            rec.ko_weight = ko_wt
            rec.ko_process_loss = max(0.0, pre_wt - ko_wt)

    @api.depends('qty', 'casting_id')
    def _compute_mc_weights(self):
        for rec in self:
            pre_wt = rec.qty * (rec.casting_id.spec_rough_machining_weight or rec.casting_id.spec_invoice_weight or 0.0)
            mc_wt = rec.qty * (rec.casting_id.spec_after_machining_weight or rec.casting_id.spec_invoice_weight or 0.0)
            rec.pre_mc_weight = pre_wt
            rec.mc_weight = mc_wt
            rec.mc_process_loss = max(0.0, pre_wt - mc_wt)

    @api.depends('mechanical_reading_1_ids.achieved_val', 'mechanical_reading_1_ids.element_name')
    def _compute_mechanical_properties(self):
        for rec in self:
            hardness = 0.0
            uts = 0.0
            elongation = 0.0
            for line in rec.mechanical_reading_1_ids:
                name = (line.element_name or '').strip().upper()
                if 'HARDNESS' in name or 'BHN' in name:
                    hardness = line.achieved_val
                elif 'UTS' in name or 'N/MM' in name:
                    uts = line.achieved_val
                elif 'ELONGATION' in name or '%' in name:
                    elongation = line.achieved_val
            rec.hardness = hardness
            rec.uts = uts
            rec.elongation = elongation

    @api.depends('rej_qty', 'weight')
    def _compute_rej_weight(self):
        for rec in self:
            rec.rej_weight = rec.rej_qty * rec.weight

    @api.depends('micro_reading_1_ids.achieved_val', 'micro_reading_1_ids.element_name')
    def _compute_micro_properties(self):
        for rec in self:
            pearlite = 0.0
            ferrite = 0.0
            nodule_count = 0.0
            graphite_type_a = 0.0
            nodularity = 0.0
            for line in rec.micro_reading_1_ids:
                name = (line.element_name or '').strip().upper()
                if 'PEARLITE' in name:
                    pearlite = line.achieved_val
                elif 'FERRITE' in name:
                    ferrite = line.achieved_val
                elif 'NODULE COUNT' in name or 'NODULE_COUNT' in name or 'COUNT' in name:
                    nodule_count = line.achieved_val
                elif 'GRAPHITE TYPE A' in name or 'GRAPHITE_TYPE_A' in name or 'GRAPHITE' in name:
                    graphite_type_a = line.achieved_val
                elif 'NODULARITY' in name:
                    nodularity = line.achieved_val
            rec.pearlite = pearlite
            rec.ferrite = ferrite
            rec.nodule_count = nodule_count
            rec.graphite_type_a = graphite_type_a
            rec.nodularity = nodularity

    @api.depends('stage', 'casting_id', 'metal_grade_id')
    def _compute_next_process(self):
        for rec in self:
            next_stages = rec.get_next_stages(rec.casting_id, rec.metal_grade_id, rec.stage)
            if next_stages:
                rec.next_process = ", ".join(rec._stage_to_process_name(stg) for stg in next_stages)
            else:
                rec.next_process = ""

    @api.depends('qty', 'rej_qty')
    def _compute_ok_qty(self):
        for rec in self:
            rec.ok_qty = max(0.0, rec.qty - rec.rej_qty)

    @api.depends(
        'qty', 'rej_qty', 'cycle_time_sec', 'load_unload_time_sec',
        'setup_time_min', 'breakdown_min', 'misc_time_min', 'planned_production_time_min'
    )
    def _compute_oee_values(self):
        for rec in self:
            total_prod = rec.qty
            ok_qty = max(0.0, total_prod - rec.rej_qty)
            rec.total_cycle_time_min = (rec.cycle_time_sec * total_prod) / 60.0
            rec.total_load_unload_time_min = (rec.load_unload_time_sec * total_prod) / 60.0
            rec.run_time_min = max(0.0, rec.planned_production_time_min - rec.breakdown_min - rec.setup_time_min - rec.misc_time_min)
            if rec.planned_production_time_min > 0:
                rec.availability = (rec.run_time_min / rec.planned_production_time_min) * 100.0
            else:
                rec.availability = 0.0
            if rec.run_time_min > 0:
                rec.performance = ((rec.total_cycle_time_min + rec.total_load_unload_time_min) / rec.run_time_min) * 100.0
            else:
                rec.performance = 0.0
            if total_prod > 0:
                rec.quality_rate = (ok_qty / total_prod) * 100.0
            else:
                rec.quality_rate = 0.0
            rec.oee = (rec.availability * rec.performance * rec.quality_rate) / 10000.0

    @api.depends('qty', 'casting_id')
    def _compute_od_weights(self):
        for rec in self:
            wt = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)
            rec.pre_od_weight = wt
            rec.od_weight = wt
            rec.od_process_loss = 0.0

    @api.depends('qty', 'casting_id')
    def _compute_paint_weights(self):
        for rec in self:
            wt = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)
            rec.pre_paint_weight = wt
            rec.paint_weight = wt
            rec.paint_process_loss = 0.0

    @api.depends('qty', 'casting_id')
    def _compute_ssi_weights(self):
        for rec in self:
            wt = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)
            rec.pre_ssi_weight = wt
            rec.ssi_weight = wt
            rec.ssi_process_loss = 0.0

    @api.depends('qty', 'casting_id')
    def _compute_sb_weights(self):
        for rec in self:
            wt = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)
            rec.pre_sb_weight = wt
            rec.sb_weight = wt
            rec.sb_process_loss = 0.0

    @api.depends('qty', 'casting_id')
    def _compute_vi_weights(self):
        for rec in self:
            wt = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)
            rec.pre_vi_weight = wt
            rec.vi_weight = wt
            rec.vi_process_loss = 0.0

    @api.depends('heat_line_ids.heat_no_id')
    def _compute_heat_no_display(self):
        for rec in self:
            heats = rec.heat_line_ids.mapped('heat_no_id.heat_no')
            rec.heat_no_display = ", ".join(filter(None, heats))


    @api.onchange('casting_id')
    def _onchange_casting_id(self):
        domain = {}
        if self.casting_id:
            self.casting_code_id = self.casting_id.id
            if self.casting_id.spec_metal_name_id:
                self.metal_grade_id = self.casting_id.spec_metal_name_id.id
            if self.casting_id.pattern_id:
                self.pattern_id = self.casting_id.pattern_id.id
            else:
                self.pattern_id = False

            # Filter heat number domain by casting's poured heats that still have available stock
            domain_pouring = [
                ('casting_id', '=', self.casting_id.id),
                ('pouring_id.state', '=', 'registered')
            ]
            if self.metal_grade_id:
                domain_pouring.append(('pouring_id.heat_no_id.metal_grade_id', '=', self.metal_grade_id.id))
            pouring_lines = self.env['casting.pouring.entry.line'].search(domain_pouring)
            all_heat_ids = list(set(pouring_lines.mapped('pouring_id.heat_no_id.id')))
            
            active_heat_ids = []
            for h_id in all_heat_ids:
                # Total poured for this heat and casting
                p_lines_ko = pouring_lines.filtered(lambda l: l.pouring_id.heat_no_id.id == h_id)
                p_qty = sum(l.qty for l in p_lines_ko)
                
                # Total registered in rejection / finish goods entries for this heat
                rej_lines = self.env['casting.production.casting.rejection.line'].search([
                    ('production_id.state', '=', 'registered'),
                    ('heat_no_id', '=', h_id)
                ])
                if self.casting_id:
                    rej_lines = rej_lines.filtered(lambda l: l.production_id.casting_id.id == self.casting_id.id or not l.production_id.casting_id)
                c_qty = sum(l.stock_qty + l.rej_qty for l in rej_lines)
                
                if (p_qty - c_qty) > 0.001:
                    active_heat_ids.append(h_id)
                    
            domain['filter_heat_no_id'] = [('id', 'in', active_heat_ids)]
        else:
            # If no casting selected, show heats that have remaining stock across all castings
            pouring_lines = self.env['casting.pouring.entry.line'].search([('pouring_id.state', '=', 'registered')])
            all_heats = list(set(pouring_lines.mapped('pouring_id.heat_no_id.id')))
            active_heat_ids = []
            for h_id in all_heats:
                p_lines = pouring_lines.filtered(lambda l: l.pouring_id.heat_no_id.id == h_id)
                p_qty = sum(l.qty for l in p_lines)
                rej_lines = self.env['casting.production.casting.rejection.line'].search([
                    ('production_id.state', '=', 'registered'),
                    ('heat_no_id', '=', h_id)
                ])
                c_qty = sum(l.stock_qty + l.rej_qty for l in rej_lines)
                if (p_qty - c_qty) > 0.001:
                    active_heat_ids.append(h_id)
            domain['filter_heat_no_id'] = [('id', 'in', active_heat_ids)]
            
        return {'domain': domain}

    @api.depends('casting_id', 'metal_grade_id', 'stage')
    def _compute_available_heat_ids(self):
        for rec in self:
            domain_pouring = [('pouring_id.state', '=', 'registered')]
            if rec.casting_id:
                domain_pouring.append(('casting_id', '=', rec.casting_id.id))
            if rec.metal_grade_id:
                domain_pouring.append(('pouring_id.heat_no_id.metal_grade_id', '=', rec.metal_grade_id.id))
            
            pouring_lines = self.env['casting.pouring.entry.line'].search(domain_pouring)
            all_heats = list(set(pouring_lines.mapped('pouring_id.heat_no_id.id')))
            
            valid_heat_ids = []
            for h_id in all_heats:
                p_lines = pouring_lines.filtered(lambda l: l.pouring_id.heat_no_id.id == h_id)
                p_qty = sum(l.qty for l in p_lines)
                
                rej_lines = self.env['casting.production.casting.rejection.line'].search([
                    ('production_id.state', '=', 'registered'),
                    ('heat_no_id', '=', h_id)
                ])
                if rec.casting_id:
                    rej_lines = rej_lines.filtered(lambda l: l.production_id.casting_id.id == rec.casting_id.id or not l.production_id.casting_id)
                c_qty = sum(l.stock_qty + l.rej_qty for l in rej_lines)
                
                if (p_qty - c_qty) > 0.001:
                    valid_heat_ids.append(h_id)
                    
            rec.available_heat_ids = [(6, 0, valid_heat_ids)]

    @api.onchange('casting_code_id')
    def _onchange_casting_code_id(self):
        if self.casting_code_id:
            self.casting_id = self.casting_code_id.id
            return self._onchange_casting_id()

    @api.onchange('qty')
    def _onchange_qty(self):
        self.actual_production = self.qty

    @api.depends('casting_id', 'stage', 'metal_grade_id', 'casting_id.qty_available')
    def _compute_available_stock_display(self):
        for rec in self:
            if not rec.casting_id or not rec.stage:
                rec.available_stock_display = "0.0"
                continue
            
    def _get_stage_available_stock(self):
        self.ensure_one()
        if not self.casting_id or not self.stage:
            return 0.0

        target_heats = False
        if self.filter_heat_no_id:
            target_heats = self.filter_heat_no_id
        elif self.heat_line_ids:
            target_heats = self.heat_line_ids.mapped('heat_no_id')

        if self.stage == 'knockout':
            pouring_domain = [
                ('casting_id', '=', self.casting_id.id),
                ('pouring_id.state', '=', 'registered')
            ]
            if target_heats:
                pouring_domain.append(('pouring_id.heat_no_id', 'in', target_heats.ids))
            elif self.metal_grade_id:
                pouring_domain.append(('pouring_id.heat_no_id.metal_grade_id', '=', self.metal_grade_id.id))
            pouring_lines = self.env['casting.pouring.entry.line'].search(pouring_domain)
            total_poured = sum(line.qty for line in pouring_lines)
            
            knockout_domain = [
                ('casting_id', '=', self.casting_id.id),
                ('stage', '=', 'knockout'),
                ('id', '!=', self._origin.id or self.id),
                ('state', '=', 'registered')
            ]
            if target_heats:
                knockout_domain.append(('heat_line_ids.heat_no_id', 'in', target_heats.ids))
            elif self.metal_grade_id:
                knockout_domain.append(('metal_grade_id', '=', self.metal_grade_id.id))
            knockout_entries = self.env['casting.production.entry'].search(knockout_domain)
            total_knocked_out = sum(e.qty for e in knockout_entries)
            return max(0.0, total_poured - total_knocked_out)

        prev_stage = self.get_prev_stage()
        if not prev_stage:
            return 0.0

        heats = target_heats
        if not heats:
            prev_heat_domain = [
                ('production_id.casting_id', '=', self.casting_id.id),
                ('production_id.stage', '=', prev_stage),
                ('production_id.state', '=', 'registered')
            ]
            if self.metal_grade_id:
                prev_heat_domain.append(('production_id.metal_grade_id', '=', self.metal_grade_id.id))
            prev_heat_lines = self.env['casting.production.entry.heat.line'].search(prev_heat_domain)
            heats = prev_heat_lines.mapped('heat_no_id')

        if not heats:
            prev_domain = [
                ('casting_id', '=', self.casting_id.id),
                ('stage', '=', prev_stage),
                ('state', '=', 'registered')
            ]
            if self.metal_grade_id:
                prev_domain.append(('metal_grade_id', '=', self.metal_grade_id.id))
            prev_entries = self.env['casting.production.entry'].search(prev_domain)
            total_prev = sum(e.qty for e in prev_entries)

            current_domain = [
                ('casting_id', '=', self.casting_id.id),
                ('stage', '=', self.stage),
                ('id', '!=', self._origin.id or self.id),
                ('state', '=', 'registered')
            ]
            if self.metal_grade_id:
                current_domain.append(('metal_grade_id', '=', self.metal_grade_id.id))
            current_entries = self.env['casting.production.entry'].search(current_domain)
            total_current = sum((e.qty + e.rej_qty) for e in current_entries)
            return max(0.0, total_prev - total_current)

        total_avail = 0.0
        for heat in heats:
            p_lines = self.env['casting.production.entry.heat.line'].search([
                ('production_id.casting_id', '=', self.casting_id.id),
                ('production_id.stage', '=', prev_stage),
                ('production_id.state', '=', 'registered'),
                ('heat_no_id', '=', heat.id)
            ])
            p_qty = 0.0
            for l in p_lines:
                entry = l.production_id
                t_qty = sum(hl.qty for hl in entry.heat_line_ids)
                prop_rej = (entry.rej_qty * (l.qty / t_qty)) if t_qty > 0 else 0.0
                p_qty += max(0.0, l.qty - prop_rej)

            c_lines = self.env['casting.production.entry.heat.line'].search([
                ('production_id.casting_id', '=', self.casting_id.id),
                ('production_id.stage', '=', self.stage),
                ('production_id.state', '=', 'registered'),
                ('production_id', '!=', self._origin.id or self.id),
                ('heat_no_id', '=', heat.id)
            ])
            c_qty = 0.0
            for l in c_lines:
                entry = l.production_id
                t_qty = sum(hl.qty for hl in entry.heat_line_ids)
                prop_rej = (entry.rej_qty * (l.qty / t_qty)) if t_qty > 0 else 0.0
                c_qty += l.qty + prop_rej

            rej_c_lines = self.env['casting.production.casting.rejection.line'].search([
                ('production_id.casting_id', '=', self.casting_id.id),
                ('process', '=', self.stage),
                ('production_id.state', '=', 'registered'),
                ('production_id', '!=', self._origin.id or self.id),
                ('heat_no_id', '=', heat.id)
            ])
            if self.stage == 'finish_goods':
                c_qty += sum(l.stock_qty for l in rej_c_lines)
            else:
                c_qty += sum(l.rej_qty for l in rej_c_lines)

            total_avail += max(0.0, p_qty - c_qty)

        return total_avail

    @api.depends('casting_id', 'metal_grade_id', 'stage', 'heat_line_ids.heat_no_id', 'filter_heat_no_id')
    def _compute_available_stock_display(self):
        for rec in self:
            if not rec.casting_id or not rec.stage:
                rec.available_stock_display = "0 / 0"
                continue
            avail = rec._get_stage_available_stock()
            rec.available_stock_display = f"{int(avail)} / {int(rec.casting_id.qty_available)}"

    @api.constrains('qty', 'casting_id', 'stage')
    def _check_available_stock_production(self):
        if self.env.context.get('skip_rejection_constrain') or self.env.context.get('skip_stock_check'):
            return
        for rec in self:
            if not rec.casting_id or not rec.stage or rec.stage == 'casting_rejection_entry':
                continue
            avail = rec._get_stage_available_stock()
            if (rec.qty + rec.rej_qty) > avail:
                raise UserError(_("Entered quantity (%s) cannot exceed available stock (%s) for casting %s.") % (rec.qty + rec.rej_qty, avail, rec.casting_id.display_name))

    @api.depends('start_time', 'end_time')
    def _compute_time_duration(self):
        for rec in self:
            if not rec.start_time or not rec.end_time:
                rec.time_duration = "00:00"
                continue
            try:
                t1 = _parse_datetime(rec.start_time)
                t2 = _parse_datetime(rec.end_time)
                if t1 and t2:
                    diff = t2 - t1
                    hours, remainder = divmod(diff.total_seconds(), 3600)
                    minutes, _ = divmod(remainder, 60)
                    rec.time_duration = f"{int(hours):02d}:{int(minutes):02d}"
                else:
                    rec.time_duration = "00:00"
            except Exception:
                rec.time_duration = "00:00"

    @api.depends('casting_should_be_produced', 'actual_production')
    def _compute_difference(self):
        for rec in self:
            rec.difference = rec.actual_production - rec.casting_should_be_produced

    @api.depends('casting_id', 'casting_id.pattern_id', 'casting_id.pattern_id.match_plate_code')
    def _compute_match_plate_code(self):
        for rec in self:
            rec.match_plate_code = rec.casting_id.pattern_id.match_plate_code if rec.casting_id and rec.casting_id.pattern_id else False

    @api.depends('heat_line_ids', 'heat_line_ids.heat_no_id', 'heat_line_ids.heat_no_id.furnace_id')
    def _compute_furnace_id(self):
        for rec in self:
            if rec.heat_line_ids and rec.heat_line_ids[0].heat_no_id:
                rec.furnace_id = rec.heat_line_ids[0].heat_no_id.furnace_id.id
            else:
                rec.furnace_id = False

    def action_open_heatwise_wizard(self):
        self.ensure_one()
        if not self.casting_id:
            raise UserError(_("Please select a Casting Name first."))
            
        wizard = self.env['casting.production.process.heatwise.wizard'].create({
            'production_id': self.id,
            'casting_id': self.casting_id.id,
        })
        wizard._populate_lines()
        
        return {
            'name': _('Heatwise Entry'),
            'type': 'ir.actions.act_window',
            'res_model': 'casting.production.process.heatwise.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'New':
                stage_val = vals.get('stage') or self.env.context.get('default_stage') or 'knockout'
                prefix = self.STAGE_PREFIXES.get(stage_val, 'PR')
                date_val = fields.Date.to_date(vals.get('date')) or fields.Date.context_today(self)

                day_str = date_val.strftime('%d')
                year_str = date_val.strftime('%y')
                month_str = date_val.strftime('%m')
                full_prefix = f"{prefix}{day_str}{year_str}{month_str}"
                
                self.env.cr.execute("""
                    SELECT name FROM casting_production_entry 
                    WHERE name LIKE %s 
                    ORDER BY name DESC LIMIT 1
                """, (full_prefix + '%',))
                res = self.env.cr.fetchone()
                if res:
                    last_seq = res[0]
                    try:
                        seq_num = int(last_seq[len(full_prefix):]) + 1
                    except ValueError:
                        seq_num = 1
                else:
                    seq_num = 1
                vals['name'] = f"{full_prefix}{str(seq_num).zfill(5)}"
        records = super(CastingProductionEntry, self).create(vals_list)
        for record in records:
            if record.stage == 'molding_rejection_entry' and record.qty > 0.0:
                record._apply_molding_rejection(record.qty)
            if record.stage == 'core_rejection_entry':
                record._apply_core_rejection()
            if record.stage == 'upload_spectro_reading' and (record.spectro_file or record.physical_file):
                record.action_import_spectro_physical()
        return records

    def write(self, vals):
        for rec in self:
            if rec.stage == 'molding_rejection_entry':
                rec._revert_molding_rejection(rec.qty)
            if rec.stage == 'core_rejection_entry':
                rec._revert_core_rejection()
            # If finish_goods is being reset to draft, revert the stock
            if rec.stage == 'finish_goods' and rec.state == 'registered' and vals.get('state') == 'draft':
                rec._revert_finish_goods_from_stock()
        
        # Reset state to draft on user-facing field updates if state is not explicitly set
        reset_fields = {
            'casting_id', 'casting_code_id', 'metal_grade_id', 'qty', 'date', 'end_date', 'shift_id',
            'item_line_ids', 'heat_line_ids'
        }
        if any(f in vals for f in reset_fields) and 'state' not in vals:
            vals['state'] = 'draft'

        res = super(CastingProductionEntry, self).write(vals)
        for rec in self:
            if rec.stage == 'molding_rejection_entry' and rec.qty > 0.0:
                rec._apply_molding_rejection(rec.qty)
            if rec.stage == 'core_rejection_entry':
                rec._apply_core_rejection()
            if rec.stage == 'upload_spectro_reading' and ('spectro_file' in vals or 'physical_file' in vals):
                rec.action_import_spectro_physical()
        return res

    def unlink(self):
        for rec in self:
            if rec.stage == 'molding_rejection_entry' and rec.qty > 0.0:
                rec._revert_molding_rejection(rec.qty)
            if rec.stage == 'core_rejection_entry':
                rec._revert_core_rejection()
            # Revert finish_goods stock when deleting a registered entry
            if rec.stage == 'finish_goods' and rec.state == 'registered' and rec.qty > 0.0:
                rec._revert_finish_goods_from_stock()
        return super(CastingProductionEntry, self).unlink()


class CastingProductionEntryItemLine(models.Model):
    _name = 'casting.production.entry.item.line'
    _description = 'Casting Production Entry Item Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    item_id = fields.Many2one('product.template', string='Item Name', domain="[('purchase_ok', '=', True)]")
    item_code_id = fields.Many2one('product.template', string='Item Code', domain="[('purchase_ok', '=', True)]")
    available_stock = fields.Float(string='Available Stock', readonly=True)
    qty = fields.Float(string='Qty', default=0.0)

    @api.onchange('item_id')
    def _onchange_item_id(self):
        if self.item_id:
            self.item_code_id = self.item_id.id
            self.available_stock = self.item_id.qty_available

    @api.onchange('item_code_id')
    def _onchange_item_code_id(self):
        if self.item_code_id:
            self.item_id = self.item_code_id.id
            self._onchange_item_id()


class CastingProductionEntryHeatLine(models.Model):
    _name = 'casting.production.entry.heat.line'
    _description = 'Casting Production Entry Heat Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    heat_no_id = fields.Many2one('casting.melting.entry', string='Heat No', required=True)
    qty = fields.Float(string='Transfer Qty', default=0.0)


class CastingProductionProcessHeatwiseWizard(models.TransientModel):
    _name = 'casting.production.process.heatwise.wizard'
    _description = 'Production Process Heatwise Wizard'

    production_id = fields.Many2one('casting.production.entry', required=True)
    casting_id = fields.Many2one('product.template', required=True)
    line_ids = fields.One2many('casting.production.process.heatwise.wizard.line', 'wizard_id', string='Lines')

    def _populate_lines(self):
        self.ensure_one()
        prev_stage = self.production_id.get_prev_stage()
        if not prev_stage:
            return
            
        wizard_lines = []
        
        if prev_stage == 'pouring':
            # Get from Pouring lines
            pouring_domain = [
                ('casting_id', '=', self.casting_id.id),
                ('pouring_id.state', '=', 'registered')
            ]
            if self.production_id.metal_grade_id:
                pouring_domain.append(('pouring_id.heat_no_id.metal_grade_id', '=', self.production_id.metal_grade_id.id))
            pouring_lines = self.env['casting.pouring.entry.line'].search(pouring_domain)
            heats = pouring_lines.mapped('pouring_id.heat_no_id')
            heats = heats.sorted(key=lambda h: (h.date or '', h.id))
            
            # Calculate discrepancy between actual registered entries and heat lines at this stage
            all_processed_lines = self.env['casting.production.entry.heat.line'].search([
                ('production_id.casting_id', '=', self.casting_id.id),
                ('production_id.stage', '=', self.production_id.stage),
                ('production_id.state', '=', 'registered'),
                ('production_id', '!=', self.production_id.id)
            ])
            total_heat_processed = 0.0
            for pl in all_processed_lines:
                entry = pl.production_id
                total_entry_heat_qty = sum(hl.qty for hl in entry.heat_line_ids)
                if total_entry_heat_qty > 0:
                    proportional_rej = entry.rej_qty * (pl.qty / total_entry_heat_qty)
                else:
                    proportional_rej = 0.0
                total_heat_processed += pl.qty + proportional_rej
                
            current_stage_entries = self.env['casting.production.entry'].search([
                ('casting_id', '=', self.casting_id.id),
                ('stage', '=', self.production_id.stage),
                ('state', '=', 'registered'),
                ('id', '!=', self.production_id.id)
            ])
            total_actual_processed = sum(e.qty + e.rej_qty for e in current_stage_entries)
            
            discrepancy = max(0.0, total_actual_processed - total_heat_processed)
            
            remaining_qty = self.production_id.qty
            
            for heat in heats:
                poured_qty = sum(line.qty for line in pouring_lines.filtered(lambda l: l.pouring_id.heat_no_id.id == heat.id))
                
                # Total processed in current stage
                processed_lines = all_processed_lines.filtered(lambda l: l.heat_no_id.id == heat.id)
                
                processed_qty = 0.0
                for pl in processed_lines:
                    entry = pl.production_id
                    total_entry_heat_qty = sum(hl.qty for hl in entry.heat_line_ids)
                    if total_entry_heat_qty > 0:
                        proportional_rej = entry.rej_qty * (pl.qty / total_entry_heat_qty)
                    else:
                        proportional_rej = 0.0
                    processed_qty += pl.qty + proportional_rej
                
                # Add rejections logged in casting rejection entries
                rej_lines = self.env['casting.production.casting.rejection.line'].search([
                    ('production_id.casting_id', '=', self.casting_id.id),
                    ('process', '=', self.production_id.stage),
                    ('production_id.state', '=', 'registered')
                ])
                heat_rej = rej_lines.filtered(lambda r: not r.heat_no_id or r.heat_no_id.id == heat.id)
                processed_qty += sum(r.rej_qty for r in heat_rej)
                
                # Deduct discrepancy from this heat's available stock
                if discrepancy > 0:
                    avail_to_deduct = max(0.0, poured_qty - processed_qty)
                    deduction = min(avail_to_deduct, discrepancy)
                    processed_qty += deduction
                    discrepancy -= deduction
                    
                batch_stock = max(0.0, poured_qty - processed_qty)
                if batch_stock <= 0:
                    continue
                    
                if remaining_qty > 0:
                    transfer_qty = min(batch_stock, remaining_qty)
                    remaining_qty -= transfer_qty
                else:
                    transfer_qty = 0.0
                
                metal_name = heat.metal_grade_id.name if heat.metal_grade_id else ''
                wizard_lines.append((0, 0, {
                    'heat_no_id': heat.id,
                    'metal_name': metal_name,
                    'batch_stock': batch_stock,
                    'transfer_qty': transfer_qty,
                }))
        else:
            # Get from previous stage heat lines
            heats = self.env['casting.melting.entry']
            prev_heat_lines = self.env['casting.production.entry.heat.line']
            prev_ko_lines = self.env['casting.knockout.heat.line']
            is_ko_fallback = False
            is_pouring_fallback = False
            
            prev_heat_domain = [
                ('production_id.casting_id', '=', self.casting_id.id),
                ('production_id.stage', '=', prev_stage),
                ('production_id.state', '=', 'registered'),
            ]
            if self.production_id.metal_grade_id:
                prev_heat_domain.append(('production_id.metal_grade_id', '=', self.production_id.metal_grade_id.id))
            prev_heat_lines = self.env['casting.production.entry.heat.line'].search(prev_heat_domain)
            heats = prev_heat_lines.mapped('heat_no_id')
            
            if not heats and prev_stage == 'knockout':
                prev_ko_domain = [
                    ('knockout_id.casting_id', '=', self.casting_id.id),
                    ('knockout_id.state', '=', 'registered'),
                ]
                if self.production_id.metal_grade_id:
                    prev_ko_domain.append(('knockout_id.metal_grade_id', '=', self.production_id.metal_grade_id.id))
                prev_ko_lines = self.env['casting.knockout.heat.line'].search(prev_ko_domain)
                heats = prev_ko_lines.mapped('heat_no_id')
                if heats:
                    is_ko_fallback = True
                    
            if not heats:
                pouring_domain = [
                    ('casting_id', '=', self.casting_id.id),
                    ('pouring_id.state', '=', 'registered')
                ]
                if self.production_id.metal_grade_id:
                    pouring_domain.append(('pouring_id.heat_no_id.metal_grade_id', '=', self.production_id.metal_grade_id.id))
                pouring_lines = self.env['casting.pouring.entry.line'].search(pouring_domain)
                heats = pouring_lines.mapped('pouring_id.heat_no_id')
                is_pouring_fallback = True
                
            heats = heats.sorted(key=lambda h: (h.date or '', h.id))
            
            # Calculate total available stock at previous stage
            prev_domain = [
                ('casting_id', '=', self.casting_id.id),
                ('stage', '=', prev_stage),
                ('state', '=', 'registered')
            ]
            if self.production_id.metal_grade_id:
                prev_domain.append(('metal_grade_id', '=', self.production_id.metal_grade_id.id))
            prev_entries = self.env['casting.production.entry'].search(prev_domain)
            total_prev_ok = sum(e.qty for e in prev_entries)
            total_prev_avail = max(0.0, total_prev_ok)
            
            total_raw_prev = 0.0
            if is_pouring_fallback:
                total_raw_prev = sum(line.qty for line in pouring_lines)
            elif is_ko_fallback:
                total_raw_prev = sum(line.qty for line in prev_ko_lines)
            fallback_ratio = (total_prev_avail / total_raw_prev) if (total_raw_prev > 0 and (is_pouring_fallback or is_ko_fallback)) else 1.0
            if is_pouring_fallback or is_ko_fallback:
                fallback_ratio = min(1.0, fallback_ratio)
            
            # Calculate discrepancy between actual registered entries and heat lines at this stage
            all_processed_lines = self.env['casting.production.entry.heat.line'].search([
                ('production_id.casting_id', '=', self.casting_id.id),
                ('production_id.stage', '=', self.production_id.stage),
                ('production_id.state', '=', 'registered'),
                ('production_id', '!=', self.production_id.id)
            ])
            total_heat_processed = 0.0
            for pl in all_processed_lines:
                entry = pl.production_id
                total_entry_heat_qty = sum(hl.qty for hl in entry.heat_line_ids)
                if total_entry_heat_qty > 0:
                    proportional_rej = entry.rej_qty * (pl.qty / total_entry_heat_qty)
                else:
                    proportional_rej = 0.0
                total_heat_processed += pl.qty + proportional_rej
                
            current_stage_entries = self.env['casting.production.entry'].search([
                ('casting_id', '=', self.casting_id.id),
                ('stage', '=', self.production_id.stage),
                ('state', '=', 'registered'),
                ('id', '!=', self.production_id.id)
            ])
            total_actual_processed = sum(e.qty + e.rej_qty for e in current_stage_entries)
            
            discrepancy = max(0.0, total_actual_processed - total_heat_processed)
            
            remaining_qty = self.production_id.qty
            
            for heat in heats:
                prev_qty = 0.0
                if is_pouring_fallback:
                    raw_q = sum(line.qty for line in pouring_lines.filtered(lambda l: l.pouring_id.heat_no_id.id == heat.id))
                    prev_qty = raw_q * fallback_ratio
                elif is_ko_fallback:
                    raw_q = sum(line.qty for line in prev_ko_lines.filtered(lambda l: l.heat_no_id.id == heat.id))
                    prev_qty = raw_q * fallback_ratio
                else:
                    for line in prev_heat_lines.filtered(lambda l: l.heat_no_id.id == heat.id):
                        entry = line.production_id
                        total_entry_heat_qty = sum(hl.qty for hl in entry.heat_line_ids)
                        if total_entry_heat_qty > 0:
                            proportional_rej = entry.rej_qty * (line.qty / total_entry_heat_qty)
                        else:
                            proportional_rej = 0.0
                        prev_qty += line.qty - proportional_rej
                    # Subtract casting rejections at prev_stage
                    prev_rej_lines = self.env['casting.production.casting.rejection.line'].search([
                        ('production_id.casting_id', '=', self.casting_id.id),
                        ('process', '=', prev_stage),
                        ('production_id.state', '=', 'registered')
                    ])
                    heat_prev_rej = prev_rej_lines.filtered(lambda r: r.heat_no_id and r.heat_no_id.id == heat.id)
                    prev_qty -= sum(r.rej_qty for r in heat_prev_rej)
                
                # Total processed in current stage
                processed_lines = all_processed_lines.filtered(lambda l: l.heat_no_id.id == heat.id)
                
                processed_qty = 0.0
                for pl in processed_lines:
                    entry = pl.production_id
                    total_entry_heat_qty = sum(hl.qty for hl in entry.heat_line_ids)
                    if total_entry_heat_qty > 0:
                        proportional_rej = entry.rej_qty * (pl.qty / total_entry_heat_qty)
                    else:
                        proportional_rej = 0.0
                    processed_qty += pl.qty + proportional_rej
                
                # Add rejections logged in casting rejection entries
                rej_lines = self.env['casting.production.casting.rejection.line'].search([
                    ('production_id.casting_id', '=', self.casting_id.id),
                    ('process', '=', self.production_id.stage),
                    ('production_id.state', '=', 'registered')
                ])
                heat_rej = rej_lines.filtered(lambda r: r.heat_no_id and r.heat_no_id.id == heat.id)
                if self.production_id and self.production_id.stage == 'finish_goods':
                    processed_qty += sum((r.stock_qty + r.rej_qty) for r in heat_rej)
                else:
                    processed_qty += sum(r.rej_qty for r in heat_rej)
                
                batch_stock = max(0.0, prev_qty - processed_qty)
                if batch_stock <= 0:
                    continue
                    
                if remaining_qty > 0:
                    transfer_qty = min(batch_stock, remaining_qty)
                    remaining_qty -= transfer_qty
                else:
                    transfer_qty = 0.0
                    
                metal_name = heat.metal_grade_id.name if heat.metal_grade_id else ''
                wizard_lines.append((0, 0, {
                    'heat_no_id': heat.id,
                    'metal_name': metal_name,
                    'batch_stock': batch_stock,
                    'transfer_qty': transfer_qty,
                }))
                
        self.line_ids = wizard_lines

    def action_apply(self):
        self.ensure_one()
        # Clear existing heat lines on the production entry
        self.production_id.heat_line_ids.unlink()
        
        new_heat_lines = []
        total_qty = 0.0
        for line in self.line_ids:
            if line.transfer_qty > 0:
                if line.transfer_qty > line.batch_stock:
                    raise UserError(_("Transfer Qty cannot exceed Batch Stock for Heat %s.") % line.heat_no_id.name)
                new_heat_lines.append((0, 0, {
                    'heat_no_id': line.heat_no_id.id,
                    'qty': line.transfer_qty,
                }))
                total_qty += line.transfer_qty
                
        self.production_id.write({
            'heat_line_ids': new_heat_lines,
            'qty': total_qty,
            'actual_production': total_qty,
        })
        return True


class CastingProductionProcessHeatwiseWizardLine(models.TransientModel):
    _name = 'casting.production.process.heatwise.wizard.line'
    _description = 'Production Process Heatwise Wizard Line'

    wizard_id = fields.Many2one('casting.production.process.heatwise.wizard', ondelete='cascade')
    heat_no_id = fields.Many2one('casting.melting.entry', string='Heat No', readonly=True)
    process_name = fields.Char(string='Stock In Process', default='PREV_PROCESS', readonly=True)
    metal_name = fields.Char(string='Metal Name', readonly=True)
    batch_stock = fields.Float(string='Batch Stock', readonly=True)
    transfer_qty = fields.Float(string='Transfer Qty')

    @api.model
    def create(self, vals):
        # Set process_name dynamically based on the wizard's production entry
        res = super(CastingProductionProcessHeatwiseWizardLine, self).create(vals)
        if res.wizard_id and res.wizard_id.production_id:
            stage_labels = dict(res.wizard_id.production_id._fields['stage'].selection)
            prev_stage = res.wizard_id.production_id.get_prev_stage()
            if prev_stage:
                res.process_name = res.wizard_id.production_id._stage_to_process_name(prev_stage)
        return res


# ==================== REST OF THE CASTING PRODUCTION MODELS ====================

class CastingMasterCode(models.Model):
    _name = 'casting.master.code'
    _description = 'Casting Code Master'
    _auto = False
    _order = 'name'

    name = fields.Char(string='Casting Code', readonly=True)
    casting_name = fields.Char(string='Casting Name', readonly=True)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW casting_master_code AS (
                SELECT 
                    id as id,
                    COALESCE(code, name->>'en_US') as name,
                    name->>'en_US' as casting_name
                FROM 
                    product_template
                WHERE 
                    casting_ok = True
            )
        """)


class CastingShift(models.Model):
    _name = 'casting.shift'
    _description = 'Shift Master'
    _order = 'name'

    name = fields.Char(string='Shift Name', required=True)
    start_time = fields.Char(string='Start Time', placeholder='e.g. 11:00 AM')
    end_time = fields.Char(string='End Time', placeholder='e.g. 11:00 PM')
    short_code = fields.Char(string='Short Code')

    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or "Shift"


class CastingCoreProduction(models.Model):
    _name = 'casting.core.production'
    _description = 'Casting Core Production'
    _order = 'date desc, id desc'

    name = fields.Char(string='Entry No', required=True, copy=False, readonly=True, index=True, default='New')
    casting_id = fields.Many2one('product.template', string='Casting Name', domain="[('casting_ok', '=', True)]", required=True)
    casting_code_id = fields.Many2one('casting.master.code', string='Casting Code', required=True)
    pattern_id = fields.Many2one('product.template', string='Pattern Code', domain="[('pattern_ok', '=', True)]", required=True)
    date = fields.Date(string='Date', default=fields.Date.context_today, required=True)
    shift_id = fields.Many2one('casting.shift', string='Shift', required=True)
    start_time = fields.Selection(selection=_get_time_selection, string='Start Time')
    end_time = fields.Selection(selection=_get_time_selection, string='End Time')
    temperature = fields.Float(string='Temperature (°C)', default=0.0)
    corebox_id = fields.Many2one('product.template', string='CoreBox Name', domain="[('core_ok', '=', True)]", required=True)
    sand_type_id = fields.Many2one('product.template', string='Sand Type', domain="[('sand_ok', '=', True)]")
    no_of_shots = fields.Float(string='No of Shots', default=0.0, required=True)
    core_maker_id = fields.Many2one(
        'hr.employee', string='Core Maker',
        domain="[('department_id.name', '=', 'Core Making')]"
    )
    core_production_type = fields.Selection([
        ('auto', 'Auto'),
        ('manual', 'Manual')
    ], string='Core Production', default='auto')
    machine_id = fields.Many2one('casting.equipment', string='Machine Name', domain="[('category', '=', 'MACHINES')]")
    approx_sand_consumed = fields.Float(string='Approx Consumed Sand (kg.)', default=0.0, readonly=True)
    total_new_sand = fields.Float(string='New Sand (Total)', default=0.0, readonly=True)
    remarks = fields.Text(string='Remarks')
    line_ids = fields.One2many('casting.core.production.line', 'production_id', string='Core Details')
    is_stock_sufficient = fields.Boolean(string="Is Stock Sufficient", compute="_compute_is_stock_sufficient")
    is_applied = fields.Boolean(string='Applied to Stock', default=False, copy=False, readonly=True)
    lot_id = fields.Many2one('stock.lot', string='Batch / Lot Number', copy=False, readonly=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('registered', 'Registered')
    ], string='Status', compute='_compute_state', store=True)

    @api.depends('is_applied')
    def _compute_state(self):
        for rec in self:
            rec.state = 'registered' if rec.is_applied else 'draft'

    @api.depends('approx_sand_consumed', 'sand_type_id', 'sand_type_id.sand_line_ids', 'sand_type_id.sand_line_ids.material_id.qty_available')
    def _compute_is_stock_sufficient(self):
        for rec in self:
            sufficient = True
            if rec.sand_type_id:
                for line in rec.sand_type_id.sand_line_ids:
                    qty_on_hand = line.material_id.qty_available if line.material_id else 0.0
                    consumed_stock = rec.approx_sand_consumed * (line.usage_per_100_kg / 100.0)
                    if qty_on_hand < consumed_stock:
                        sufficient = False
                        break
            rec.is_stock_sufficient = sufficient

    @api.onchange('casting_id')
    def _onchange_casting_id(self):
        domain = {'corebox_id': [('core_ok', '=', True)]}
        if self.casting_id:
            self.casting_code_id = self.casting_id.id
            self.pattern_id = self.casting_id.pattern_id
            self.temperature = getattr(self.casting_id, 'temperature', 0.0)
            
            # Fetch corebox based on pattern
            cb_domain = [('core_ok', '=', True)]
            if self.pattern_id:
                cb_domain.append(('pattern_id', '=', self.pattern_id.id))
            
            domain['corebox_id'] = cb_domain
            
            coreboxes = self.env['product.template'].search(cb_domain)
            if len(coreboxes) == 1:
                self.corebox_id = coreboxes[0]
                self._onchange_corebox_id()
            else:
                self.corebox_id = False
        return {'domain': domain}

    @api.onchange('casting_code_id')
    def _onchange_casting_code_id(self):
        if self.casting_code_id:
            self.casting_id = self.casting_code_id.id
            return self._onchange_casting_id()

    @api.onchange('shift_id')
    def _onchange_shift_id(self):
        if self.shift_id:
            self.start_time = self.shift_id.start_time
            self.end_time = self.shift_id.end_time

    @api.onchange('corebox_id')
    def _onchange_corebox_id(self):
        if self.corebox_id:
            self.sand_type_id = self.corebox_id.sand_type_id
            self.core_production_type = self.corebox_id.core_production_type
            self.machine_id = self.corebox_id.machine_name
            
            lines = []
            for line in self.corebox_id.core_line_ids:
                lines.append((0, 0, {
                    'core_line_id': line.id,
                    'name': line.name,
                    'qty': 0.0,
                    'cavity': line.no_of_cavity_per_box,
                    'per_casting': line.per_casting,
                    'weight': line.weight,
                    'ok_qty': 0.0,
                    'ok_weight': 0.0,
                    'rej_qty': 0.0,
                    'rej_weight': 0.0,
                    'apx_weight': 0.0,
                    'new_sand': 0.0,
                 }))
            self.line_ids = [(5, 0, 0)] + lines

    @api.onchange('no_of_shots')
    def _onchange_shots_or_rejection(self):
        total_sand = 0.0
        total_new_sand = 0.0
        for line in self.line_ids:
            line.qty = self.no_of_shots * line.cavity
            line.apx_weight = line.qty * line.weight
            line.ok_qty = max(0.0, line.qty - line.rej_qty)
            line.ok_weight = line.ok_qty * line.weight
            line.rej_weight = line.rej_qty * line.weight
            line.new_sand = line.apx_weight
            total_sand += line.apx_weight
            total_new_sand += line.new_sand
        self.approx_sand_consumed = total_sand
        self.total_new_sand = total_new_sand

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'New':
                date_val = fields.Date.to_date(vals.get('date')) or fields.Date.context_today(self)
                day_str = date_val.strftime('%d')
                year_str = date_val.strftime('%y')
                month_str = date_val.strftime('%m')
                prefix = f"CP{day_str}{year_str}{month_str}"
                
                self.env.cr.execute("""
                    SELECT name FROM casting_core_production 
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
        records = super(CastingCoreProduction, self).create(vals_list)
        return records

    def write(self, vals):
        old_data = {}
        for rec in self:
            if rec.is_applied:
                old_data[rec.id] = {
                    'no_of_shots': rec.no_of_shots,
                    'sand_type_id': rec.sand_type_id.id if rec.sand_type_id else False,
                }
        res = super(CastingCoreProduction, self).write(vals)
        for rec in self:
            old = old_data.get(rec.id)
            if old:
                rec._adjust_material_stock(
                    old_no_of_shots=old['no_of_shots'],
                    old_sand_type_id=old['sand_type_id']
                )
        return res

    def unlink(self):
        for rec in self:
            if rec.is_applied:
                rec._adjust_material_stock(
                    old_no_of_shots=rec.no_of_shots,
                    old_sand_type_id=rec.sand_type_id.id if rec.sand_type_id else False,
                    revert_all=True
                )
                rec._revert_produced_core_stock()
        return super(CastingCoreProduction, self).unlink()

    def _revert_produced_core_stock(self):
        self.ensure_one()
        if not self.lot_id:
            return
        product = self.corebox_id.product_variant_id
        if not product or not product.is_storable:
            return
            
        warehouse = self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id)], limit=1)
        location = warehouse.lot_stock_id
        if not location:
            location = self.env['stock.location'].search([
                ('usage', '=', 'internal'),
                ('company_id', '=', self.env.company.id)
            ], limit=1)
        if not location:
            location = self.env['stock.location'].search([('usage', '=', 'internal')], limit=1)
        if not location:
            return
            
        qty = sum(self.line_ids.mapped('ok_qty'))
        quant = self.env['stock.quant'].search([
            ('product_id', '=', product.id),
            ('location_id', '=', location.id),
            ('lot_id', '=', self.lot_id.id)
        ], limit=1)
        if quant:
            quant.write({
                'quantity': quant.quantity - qty
            })

    def _adjust_material_stock(self, old_no_of_shots=0.0, old_sand_type_id=False, revert_all=False):
        self.ensure_one()
        warehouse = self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id)], limit=1)
        location = warehouse.lot_stock_id
        if not location:
            location = self.env['stock.location'].search([
                ('usage', '=', 'internal'),
                ('company_id', '=', self.env.company.id)
            ], limit=1)
        if not location:
            location = self.env['stock.location'].search([('usage', '=', 'internal')], limit=1)
        if not location:
            return

        # 1. Revert previous consumption if any
        if old_sand_type_id and old_no_of_shots > 0.0:
            old_sand_type = self.env['product.template'].browse(old_sand_type_id)
            old_approx_consumed = sum((old_no_of_shots * line.cavity) * line.weight for line in self.line_ids)
            for line in old_sand_type.sand_line_ids:
                if not line.material_id:
                    continue
                product = self.env['product.product'].search([('product_tmpl_id', '=', line.material_id.id)], limit=1)
                if not product or not product.is_storable:
                    continue
                old_consumed = old_approx_consumed * (line.usage_per_100_kg / 100.0)
                if old_consumed > 0.0:
                    quant = self.env['stock.quant'].search([
                        ('product_id', '=', product.id),
                        ('location_id', '=', location.id)
                    ], limit=1)
                    if quant:
                        quant.write({
                            'quantity': quant.quantity + old_consumed
                        })
                    else:
                        self.env['stock.quant'].create({
                            'product_id': product.id,
                            'location_id': location.id,
                            'quantity': old_consumed,
                        })

        # 2. Apply new consumption if not reverting all
        if not revert_all and self.sand_type_id and self.no_of_shots > 0.0:
            approx_consumed = sum((self.no_of_shots * line.cavity) * line.weight for line in self.line_ids)
            for line in self.sand_type_id.sand_line_ids:
                if not line.material_id:
                    continue
                product = self.env['product.product'].search([('product_tmpl_id', '=', line.material_id.id)], limit=1)
                if not product or not product.is_storable:
                    continue
                new_consumed = approx_consumed * (line.usage_per_100_kg / 100.0)
                if new_consumed > 0.0:
                    quant = self.env['stock.quant'].search([
                        ('product_id', '=', product.id),
                        ('location_id', '=', location.id)
                    ], limit=1)
                    if quant:
                        quant.write({
                            'quantity': quant.quantity - new_consumed
                        })
                    else:
                        self.env['stock.quant'].create({
                            'product_id': product.id,
                            'location_id': location.id,
                            'quantity': -new_consumed,
                        })

    def action_save_and_verify(self):
        self.ensure_one()
        if self.is_stock_sufficient:
            has_ok_qty = any(line.ok_qty > 0 for line in self.line_ids)
            if has_ok_qty:
                return {
                    'name': 'Select Batch & Add Stock',
                    'type': 'ir.actions.act_window',
                    'res_model': 'casting.core.production.batch.wizard',
                    'view_mode': 'form',
                    'views': [[False, 'form']],
                    'target': 'new',
                    'context': {
                        'default_production_id': self.id,
                    }
                }
            return True
        else:
            wizard_vals = {
                'sand_type_id': self.sand_type_id.id if self.sand_type_id else False,
                'approx_sand_consumed': self.approx_sand_consumed,
                'line_ids': [],
            }
            if self.sand_type_id:
                for line in self.sand_type_id.sand_line_ids:
                    qty_on_hand = line.material_id.qty_available if line.material_id else 0.0
                    consumed_stock = self.approx_sand_consumed * (line.usage_per_100_kg / 100.0)
                    rate = line.material_id.standard_price if line.material_id else 0.0
                    wizard_vals['line_ids'].append((0, 0, {
                        'material_id': line.material_id.id,
                        'item_name': line.material_id.name,
                        'item_code': line.material_id.default_code,
                        'ratio': line.usage_per_100_kg,
                        'available_stock': qty_on_hand,
                        'consumed_qty': consumed_stock,
                        'rate': rate,
                        'total_rate': consumed_stock * rate,
                    }))
            wizard = self.env['casting.verify.stock.wizard'].create(wizard_vals)
            return {
                'name': 'Verify Stock',
                'type': 'ir.actions.act_window',
                'res_model': 'casting.verify.stock.wizard',
                'view_mode': 'form',
                'res_id': wizard.id,
                'target': 'new',
                'views': [[False, 'form']],
            }

    def action_sand_wastage(self):
        self.ensure_one()
        ctx = dict(self.env.context,
                   default_production_id=self.id,
                   default_sand_type_id=self.sand_type_id.id if self.sand_type_id else False)
        return {
            'name': 'Sand Wastage',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.sand.wastage.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': ctx,
        }

    def action_verify_stock(self):
        self.ensure_one()
        wizard_vals = {
            'production_id': self.id,
            'sand_type_id': self.sand_type_id.id if self.sand_type_id else False,
            'line_ids': []
        }
        if self.sand_type_id:
            for line in self.sand_type_id.sand_line_ids:
                qty_on_hand = line.material_id.qty_available if line.material_id else 0.0
                consumed_stock = self.approx_sand_consumed * (line.usage_per_100_kg / 100.0)
                rate = line.material_id.standard_price if line.material_id else 0.0
                wizard_vals['line_ids'].append((0, 0, {
                    'material_id': line.material_id.id,
                    'item_name': line.material_id.name,
                    'item_code': line.material_id.default_code,
                    'ratio': line.usage_per_100_kg,
                    'available_stock': qty_on_hand,
                    'consumed_qty': consumed_stock,
                    'rate': rate,
                    'total_rate': consumed_stock * rate,
                }))
        wizard = self.env['casting.verify.stock.wizard'].create(wizard_vals)
        return {
            'name': 'Verify Stock',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.verify.stock.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
            'views': [[False, 'form']],
        }


class CastingCoreProductionLine(models.Model):
    _name = 'casting.core.production.line'
    _description = 'Casting Core Production Line'

    production_id = fields.Many2one('casting.core.production', ondelete='cascade')
    core_line_id = fields.Many2one('casting.core.line', string='Core Line Source')
    
    # Related fields from casting.core.production parent
    date = fields.Date(related='production_id.date', string='Date', store=True, index=True, readonly=True)
    start_time = fields.Selection(selection=_get_time_selection, related='production_id.start_time', string='Start Time', store=True, readonly=True)
    end_time = fields.Selection(selection=_get_time_selection, related='production_id.end_time', string='End Time', store=True, readonly=True)
    core_maker_id = fields.Many2one('hr.employee', related='production_id.core_maker_id', string='Core Maker', store=True, index=True, readonly=True)
    sand_type_id = fields.Many2one('product.template', related='production_id.sand_type_id', string='Sand Type', store=True, index=True, readonly=True)
    core_production_type = fields.Selection(related='production_id.core_production_type', string='Core Production Type', store=True, readonly=True)
    machine_id = fields.Many2one('casting.equipment', related='production_id.machine_id', string='Machine Name', store=True, index=True, readonly=True)
    shift_id = fields.Many2one('casting.shift', related='production_id.shift_id', string='Shift Name', store=True, index=True, readonly=True)
    name = fields.Char(string='Core Name', required=True)
    cavity = fields.Float(string='Cavity', default=0.0)
    per_casting = fields.Float(string='Core/Casting', default=0.0)
    qty = fields.Float(string='Core Qty', default=0.0)
    weight = fields.Float(string='Weight', default=0.0)
    ok_qty = fields.Float(string='OK Qty', default=0.0)
    ok_weight = fields.Float(string='Ok Wt.', default=0.0)
    rej_qty = fields.Float(string='Rej. Qty', default=0.0)
    rej_weight = fields.Float(string='Rej. Wt.', default=0.0)
    apx_weight = fields.Float(string='ApxWt', default=0.0)
    new_sand = fields.Float(string='New Sand', default=0.0)

    @api.onchange('rej_qty')
    def _onchange_rej_qty(self):
        self.ok_qty = max(0.0, self.qty - self.rej_qty)
        self.ok_weight = self.ok_qty * self.weight
        self.rej_weight = self.rej_qty * self.weight
        if self.production_id:
            self.production_id._onchange_shots_or_rejection()



class CastingMoldingProduction(models.Model):
    _name = 'casting.molding.production'
    _description = 'Molding Production Entry'
    _order = 'date desc, id desc'

    name = fields.Char(string='Entry No', required=True, copy=False, readonly=True, index=True, default='New')
    date = fields.Date(string='Date', default=fields.Date.context_today, required=True)
    molder_id = fields.Many2one(
        'hr.employee', string='Molder/Contractor',
        domain="[('department_id.name', '=', 'Molding')]"
    )
    helper_id = fields.Many2one(
        'hr.employee', string='Helper',
        domain="[('department_id.name', '=', 'Molding')]"
    )
    shift_id = fields.Many2one('casting.shift', string='Shift', required=True)
    start_time = fields.Selection(selection=_get_time_selection, string='Start Time')
    end_time = fields.Selection(selection=_get_time_selection, string='End Time')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('registered', 'Registered')
    ], string='Status', default='draft', required=True)
    mold_qty = fields.Float(string='Mold Qty', default=0.0, required=True)
    ok_qty = fields.Float(string='OK Qty', default=0.0, required=True)
    rej_qty = fields.Float(string='Rej Qty', default=0.0)
    rejection_reason = fields.Text(string='Rejection Reason')
    sequence = fields.Integer(string='Sr No', compute='_compute_rejection_sequence')
    sequence_display = fields.Char(string='Sr No', compute='_compute_sequence_display', store=True)
    display_pattern_code = fields.Char(string='Pattern Code', compute='_compute_display_pattern_code')
    total_ok_weight = fields.Float(string='Total OK Weight', compute='_compute_total_ok_weight')

    # Patterns list
    line_ids = fields.One2many('casting.molding.production.line', 'production_id', string='Pattern Details')

    # Sidebar / right-hand fields
    mold_line_id = fields.Many2one('casting.mold.line', string='Mold Line')
    sand_type_id = fields.Many2one('product.template', string='Sand Type', domain="[('sand_ok', '=', True)]")
    moldbox_set_id = fields.Many2one('casting.moldbox.set', string='MoldBox Set')

    # Sand consumption fields
    approx_sand_consumed = fields.Float(string='Approx Consumed Sand (kg.)', compute='_compute_approx_sand_consumed', store=True, readonly=False)
    total_new_sand = fields.Float(string='New Sand (kg.)', compute='_compute_total_new_sand', store=True, readonly=True)
    total_core_consumption = fields.Float(string='Total Core Consumption', compute='_compute_total_core_consumption', store=True, readonly=True)
    is_stock_sufficient = fields.Boolean(string="Is Stock Sufficient", compute="_compute_is_stock_sufficient")
    is_core_stock_sufficient = fields.Boolean(string="Is Core Stock Sufficient", compute="_compute_is_core_stock_sufficient")
    is_boq_stock_sufficient = fields.Boolean(string="Is BOQ Stock Sufficient", compute="_compute_is_boq_stock_sufficient")

    # Dynamic lists
    other_molded_ids = fields.Many2many('casting.molding.production', compute='_compute_other_molded_ids', string='Other Molded')
    assembled_core_ids = fields.Many2many('product.template', compute='_compute_assembled_core_ids', string='Assembled Cores')
    core_consumption_ids = fields.One2many('casting.molding.core.consumption', 'production_id', string='Core Consumption Details')

    # Temporary fields for adding lines
    temp_casting_id = fields.Many2one('product.template', string='Casting Name', domain="[('casting_ok', '=', True)]")
    temp_casting_code_id = fields.Many2one('casting.master.code', string='Casting Code')
    temp_pattern_id = fields.Many2one('product.template', string='Pattern Code', domain="[('pattern_ok', '=', True)]")
    temp_cavity = fields.Integer(string='Cavity')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'New':
                date_val = fields.Date.to_date(vals.get('date')) or fields.Date.context_today(self)
                day_str = date_val.strftime('%d')
                year_str = date_val.strftime('%y')
                month_str = date_val.strftime('%m')
                prefix = f"MP{day_str}{year_str}{month_str}"
                
                self.env.cr.execute("""
                    SELECT name FROM casting_molding_production 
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
                vals['name'] = f"{prefix}{seq_num:03d}"
        records = super(CastingMoldingProduction, self).create(vals_list)
        return records

    def write(self, vals):
        old_lines_map = {}
        old_sand_data = {}
        for rec in self:
            if rec.state == 'registered':
                old_lines_map[rec.id] = [{
                    'product_id': l.product_id,
                    'consumed_qty': l.consumed_qty,
                    'lot_id': l.lot_id.id if l.lot_id else False
                } for l in rec.core_consumption_ids]
                old_sand_data[rec.id] = {
                    'approx_sand_consumed': rec.approx_sand_consumed,
                    'sand_type_id': rec.sand_type_id.id if rec.sand_type_id else False
                }
            
        # Reset state to draft on any user-facing field changes if not explicitly saving state
        reset_fields = {
            'date', 'shift_id', 'molder_id', 'helper_id', 'start_time', 'end_time',
            'mold_qty', 'ok_qty', 'rej_qty', 'line_ids', 'rejection_reason',
            'mold_line_id', 'sand_type_id', 'moldbox_set_id', 'core_consumption_ids'
        }
        if any(f in vals for f in reset_fields) and 'state' not in vals:
            vals['state'] = 'draft'
            
        res = super(CastingMoldingProduction, self).write(vals)
        
        for rec in self:
            old_lines = old_lines_map.get(rec.id)
            if old_lines is not None:
                rec._adjust_core_stock(old_lines_data=old_lines)
            elif rec.state == 'registered':
                rec._adjust_core_stock(old_lines_data=None)
                
            old_sand = old_sand_data.get(rec.id)
            if old_sand is not None:
                rec._adjust_sand_stock(
                    old_approx_sand_consumed=old_sand.get('approx_sand_consumed', 0.0),
                    old_sand_type_id=old_sand.get('sand_type_id', False)
                )
            elif rec.state == 'registered':
                rec._adjust_sand_stock(old_approx_sand_consumed=0.0, old_sand_type_id=False)
        return res

    def unlink(self):
        for rec in self:
            if rec.state == 'registered':
                old_lines = [{
                    'product_id': l.product_id,
                    'consumed_qty': l.consumed_qty,
                    'lot_id': l.lot_id.id if l.lot_id else False
                } for l in rec.core_consumption_ids]
                rec._adjust_core_stock(old_lines_data=old_lines, revert_all=True)
                
                rec._adjust_sand_stock(
                    old_approx_sand_consumed=rec.approx_sand_consumed,
                    old_sand_type_id=rec.sand_type_id.id if rec.sand_type_id else False,
                    revert_all=True
                )
        return super(CastingMoldingProduction, self).unlink()

    def _adjust_core_stock(self, old_lines_data=None, revert_all=False):
        self.ensure_one()
        warehouse = self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id)], limit=1)
        location = warehouse.lot_stock_id
        if not location:
            location = self.env['stock.location'].search([
                ('usage', '=', 'internal'),
                ('company_id', '=', self.env.company.id)
            ], limit=1)
        if not location:
            location = self.env['stock.location'].search([('usage', '=', 'internal')], limit=1)
        if not location:
            return

        # 1. Revert old consumption
        if old_lines_data:
            for old_line in old_lines_data:
                prod = old_line['product_id']
                old_qty = old_line['consumed_qty']
                old_lot_id = old_line['lot_id']
                if prod and old_qty > 0.0:
                    if not prod.is_storable:
                        continue
                    quant = self.env['stock.quant'].search([
                        ('product_id', '=', prod.id),
                        ('location_id', '=', location.id),
                        ('lot_id', '=', old_lot_id)
                    ], limit=1)
                    if quant:
                        quant.write({'quantity': quant.quantity + old_qty})
                    else:
                        self.env['stock.quant'].create({
                            'product_id': prod.id,
                            'location_id': location.id,
                            'lot_id': old_lot_id,
                            'quantity': old_qty
                        })

        # 2. Apply new consumption (unless reverting all)
        if not revert_all and self.state == 'registered':
            for line in self.core_consumption_ids:
                if line.product_id and line.consumed_qty > 0.0:
                    if not line.product_id.is_storable:
                        continue
                    quant = self.env['stock.quant'].search([
                        ('product_id', '=', line.product_id.id),
                        ('location_id', '=', location.id),
                        ('lot_id', '=', line.lot_id.id if line.lot_id else False)
                    ], limit=1)
                    if quant:
                        quant.write({'quantity': quant.quantity - line.consumed_qty})
                    else:
                        self.env['stock.quant'].create({
                            'product_id': line.product_id.id,
                            'location_id': location.id,
                            'lot_id': line.lot_id.id if line.lot_id else False,
                            'quantity': -line.consumed_qty
                        })

    def _adjust_sand_stock(self, old_approx_sand_consumed=0.0, old_sand_type_id=False, revert_all=False):
        self.ensure_one()
        warehouse = self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id)], limit=1)
        location = warehouse.lot_stock_id
        if not location:
            location = self.env['stock.location'].search([
                ('usage', '=', 'internal'),
                ('company_id', '=', self.env.company.id)
            ], limit=1)
        if not location:
            location = self.env['stock.location'].search([('usage', '=', 'internal')], limit=1)
        if not location:
            return

        # 1. Revert previous consumption if any
        if old_sand_type_id and old_approx_sand_consumed > 0.0:
            old_sand_type = self.env['product.template'].browse(old_sand_type_id)
            for line in old_sand_type.sand_line_ids:
                if not line.material_id:
                    continue
                product = self.env['product.product'].search([('product_tmpl_id', '=', line.material_id.id)], limit=1)
                if not product or not product.is_storable:
                    continue
                old_consumed = old_approx_sand_consumed * (line.usage_per_100_kg / 100.0)
                if old_consumed > 0.0:
                    quant = self.env['stock.quant'].search([
                        ('product_id', '=', product.id),
                        ('location_id', '=', location.id)
                    ], limit=1)
                    if quant:
                        quant.write({
                            'quantity': quant.quantity + old_consumed
                        })
                    else:
                        self.env['stock.quant'].create({
                            'product_id': product.id,
                            'location_id': location.id,
                            'quantity': old_consumed,
                        })

        # 2. Apply new consumption if not reverting all and state is registered
        if not revert_all and self.state == 'registered' and self.sand_type_id and self.approx_sand_consumed > 0.0:
            for line in self.sand_type_id.sand_line_ids:
                if not line.material_id:
                    continue
                product = self.env['product.product'].search([('product_tmpl_id', '=', line.material_id.id)], limit=1)
                if not product or not product.is_storable:
                    continue
                new_consumed = self.approx_sand_consumed * (line.usage_per_100_kg / 100.0)
                if new_consumed > 0.0:
                    quant = self.env['stock.quant'].search([
                        ('product_id', '=', product.id),
                        ('location_id', '=', location.id)
                    ], limit=1)
                    if quant:
                        quant.write({
                            'quantity': quant.quantity - new_consumed
                        })
                    else:
                        self.env['stock.quant'].create({
                            'product_id': product.id,
                            'location_id': location.id,
                            'quantity': -new_consumed,
                        })

    @api.onchange('temp_casting_id')
    def _onchange_temp_casting_id(self):
        if self.temp_casting_id:
            self.temp_casting_code_id = self.temp_casting_id.id
            self.temp_pattern_id = self.temp_casting_id.pattern_id
            if self.temp_pattern_id:
                self.temp_cavity = self.temp_pattern_id.cavity_per_mold
                if self.temp_pattern_id.mold_line_id:
                    self.mold_line_id = self.temp_pattern_id.mold_line_id.id
                if self.temp_pattern_id.sand_type_id:
                    self.sand_type_id = self.temp_pattern_id.sand_type_id.id
                if self.temp_pattern_id.moldbox_set_id:
                    self.moldbox_set_id = self.temp_pattern_id.moldbox_set_id.id

    @api.onchange('temp_casting_code_id')
    def _onchange_temp_casting_code_id(self):
        if self.temp_casting_code_id:
            self.temp_casting_id = self.temp_casting_code_id.id
            self.temp_pattern_id = self.temp_casting_id.pattern_id
            if self.temp_pattern_id:
                self.temp_cavity = self.temp_pattern_id.cavity_per_mold
                if self.temp_pattern_id.mold_line_id:
                    self.mold_line_id = self.temp_pattern_id.mold_line_id.id
                if self.temp_pattern_id.sand_type_id:
                    self.sand_type_id = self.temp_pattern_id.sand_type_id.id
                if self.temp_pattern_id.moldbox_set_id:
                    self.moldbox_set_id = self.temp_pattern_id.moldbox_set_id.id

    @api.onchange('temp_pattern_id')
    def _onchange_temp_pattern_id(self):
        if self.temp_pattern_id:
            self.temp_cavity = self.temp_pattern_id.cavity_per_mold
            if self.temp_pattern_id.mold_line_id:
                self.mold_line_id = self.temp_pattern_id.mold_line_id.id
            if self.temp_pattern_id.sand_type_id:
                self.sand_type_id = self.temp_pattern_id.sand_type_id.id
            if self.temp_pattern_id.moldbox_set_id:
                self.moldbox_set_id = self.temp_pattern_id.moldbox_set_id.id

    @api.onchange('shift_id')
    def _onchange_shift_id(self):
        if self.shift_id:
            self.start_time = self.shift_id.start_time
            self.end_time = self.shift_id.end_time

    @api.depends('date', 'name')
    def _compute_sequence_display(self):
        for idx, rec in enumerate(self):
            rec.sequence_display = str(idx + 1)

    @api.depends('ok_qty', 'line_ids.cavity', 'line_ids.casting_id.spec_after_fettling_weight')
    def _compute_total_ok_weight(self):
        for rec in self:
            rec.total_ok_weight = sum(rec.ok_qty * line.cavity * (line.casting_id.spec_after_fettling_weight or 0.0) for line in rec.line_ids)

    @api.depends('mold_qty', 'line_ids.pattern_id')
    def _compute_approx_sand_consumed(self):
        for rec in self:
            sand_weight = 0.0
            if rec.line_ids:
                first_pattern = rec.line_ids[0].pattern_id
                if first_pattern:
                    sand_weight = first_pattern.sand_weight_per_mold
            rec.approx_sand_consumed = rec.mold_qty * sand_weight

    @api.depends('approx_sand_consumed')
    def _compute_total_new_sand(self):
        for rec in self:
            rec.total_new_sand = rec.approx_sand_consumed / 1000.0

    @api.depends('approx_sand_consumed', 'sand_type_id', 'sand_type_id.sand_line_ids', 'sand_type_id.sand_line_ids.material_id.qty_available')
    def _compute_is_stock_sufficient(self):
        for rec in self:
            sufficient = True
            if rec.sand_type_id:
                for line in rec.sand_type_id.sand_line_ids:
                    qty_on_hand = line.material_id.qty_available if line.material_id else 0.0
                    consumed_stock = rec.approx_sand_consumed * (line.usage_per_100_kg / 100.0)
                    if qty_on_hand < consumed_stock:
                        sufficient = False
                        break
            rec.is_stock_sufficient = sufficient

    @api.depends('ok_qty', 'line_ids.pattern_id', 'line_ids.cavity')
    def _compute_is_core_stock_sufficient(self):
        for rec in self:
            sufficient = True
            for line in rec.line_ids:
                if line.pattern_id:
                    cores = self.env['product.template'].search([
                        ('core_ok', '=', True),
                        ('pattern_id', '=', line.pattern_id.id)
                    ])
                    for core in cores:
                        for consumable in core.core_line_ids:
                            product = self.env['product.product'].search([('name', '=', consumable.name)], limit=1)
                            if not product:
                                product = self.env['product.product'].search([
                                    ('core_ok', '=', True),
                                    ('name', 'ilike', '%' + consumable.name + '%')
                                ], limit=1)
                            factor = (consumable.no_of_core_box / consumable.per_casting) if consumable.per_casting else 0.0
                            qty_per_mold = factor * line.cavity
                            consumed_qty = rec.ok_qty * qty_per_mold
                            avail_stock = product.qty_available if product else 0.0
                            if avail_stock < consumed_qty:
                                sufficient = False
                                break
                        if not sufficient:
                            break
                if not sufficient:
                    break
            rec.is_core_stock_sufficient = sufficient

    @api.depends('ok_qty', 'line_ids.pattern_id')
    def _compute_is_boq_stock_sufficient(self):
        for rec in self:
            sufficient = True
            for line in rec.line_ids:
                if line.pattern_id:
                    for consumable in line.pattern_id.consumable_ids:
                        product = self.env['product.product'].search([('name', '=', consumable.item_name)], limit=1)
                        if not product:
                            product = self.env['product.product'].search([
                                ('name', 'ilike', '%' + consumable.item_name + '%')
                            ], limit=1)
                        consumed_qty = rec.ok_qty * consumable.qty
                        avail_stock = product.qty_available if product else 0.0
                        if avail_stock < consumed_qty:
                            sufficient = False
                            break
                if not sufficient:
                    break
            rec.is_boq_stock_sufficient = sufficient

    @api.depends('date')
    def _compute_other_molded_ids(self):
        for rec in self:
            if rec.date:
                rec.other_molded_ids = self.search([
                    ('date', '=', rec.date),
                    ('id', '!=', rec.id or False)
                ])
            else:
                rec.other_molded_ids = self.env['casting.molding.production']

    @api.depends('ok_qty', 'line_ids.cavity', 'line_ids.pattern_id')
    def _compute_total_core_consumption(self):
        for rec in self:
            total = 0.0
            for line in rec.line_ids:
                if line.pattern_id:
                    cores = self.env['product.template'].search([
                        ('core_ok', '=', True),
                        ('pattern_id', '=', line.pattern_id.id)
                    ])
                    for core in cores:
                        for core_line in core.core_line_ids:
                            if core_line.used_for_production:
                                factor = (core_line.no_of_core_box / core_line.per_casting) if core_line.per_casting else 0.0
                                total += (rec.ok_qty * line.cavity) * factor
            rec.total_core_consumption = total

    def action_view_core_details(self):
        self.ensure_one()
        wizard_lines = []
        for line in self.line_ids:
            if line.pattern_id:
                cores = self.env['product.template'].search([
                    ('core_ok', '=', True),
                    ('pattern_id', '=', line.pattern_id.id)
                ])
                for core in cores:
                    for consumable in core.core_line_ids:
                        product = self.env['product.product'].search([('name', '=', consumable.name)], limit=1)
                        if not product:
                            product = self.env['product.product'].search([
                                ('core_ok', '=', True),
                                ('name', 'ilike', '%' + consumable.name + '%')
                            ], limit=1)
                        factor = (consumable.no_of_core_box / consumable.per_casting) if consumable.per_casting else 0.0
                        qty_per_mold = factor * line.cavity
                        consumed_qty = self.ok_qty * qty_per_mold
                        
                        no_of_core_str = f"{int(consumable.no_of_core_box)}" if consumable.no_of_core_box.is_integer() else f"{consumable.no_of_core_box}"
                        per_casting_str = f"{int(consumable.per_casting)}" if consumable.per_casting.is_integer() else f"{consumable.per_casting}"
                        qty_per_mold_str = f"{no_of_core_str}/{per_casting_str}"
                        
                        existing_lot_id = False
                        if self.core_consumption_ids and product:
                            match = self.core_consumption_ids.filtered(lambda c: c.product_id.id == product.id)
                            if match:
                                existing_lot_id = match[0].lot_id.id
                        
                        wizard_lines.append((0, 0, {
                            'product_id': product.id if product else False,
                            'item_name': consumable.name,
                            'item_code': product.default_code if product else '',
                            'qty_per_mold': qty_per_mold_str,
                            'lot_id': existing_lot_id,
                            'avail_stock': product.qty_available if product else 0.0,
                            'consumed_qty': consumed_qty,
                        }))
                             
        wizard = self.env['casting.verify.boq.wizard'].create({
            'production_id': self.id,
            'line_ids': wizard_lines,
        })
        
        return {
            'name': 'Consumption Detail',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.verify.boq.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
            'views': [[False, 'form']],
        }

    def action_verify_boq_stock(self):
        self.ensure_one()
        wizard_lines = []
        for line in self.line_ids:
            if line.pattern_id:
                # Retrieve consumables from the Pattern Master
                for consumable in line.pattern_id.consumable_ids:
                    # Find matching product by name to get code and stock
                    product = self.env['product.product'].search([('name', '=', consumable.item_name)], limit=1)
                    if not product:
                        product = self.env['product.product'].search([
                            ('name', 'ilike', '%' + consumable.item_name + '%')
                        ], limit=1)
                    consumed_qty = self.ok_qty * consumable.qty
                    qty_str = f"{int(consumable.qty)}" if consumable.qty.is_integer() else f"{consumable.qty}"
                    
                    wizard_lines.append((0, 0, {
                        'product_id': product.id if product else False,
                        'item_name': consumable.item_name,
                        'item_code': product.default_code if product else '',
                        'qty_per_mold': qty_str,
                        'avail_stock': product.qty_available if product else 0.0,
                        'consumed_qty': consumed_qty,
                    }))
                        
        wizard = self.env['casting.verify.boq.wizard'].create({
            'production_id': self.id,
            'line_ids': wizard_lines,
        })
        
        return {
            'name': 'Consumption Detail',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.verify.boq.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
            'views': [[False, 'form']],
        }

    @api.depends('line_ids.pattern_id')
    def _compute_assembled_core_ids(self):
        for rec in self:
            patterns = rec.line_ids.mapped('pattern_id')
            if patterns:
                rec.assembled_core_ids = self.env['product.template'].search([
                    ('core_ok', '=', True),
                    ('pattern_id', 'in', patterns.ids)
                ])
            else:
                rec.assembled_core_ids = self.env['product.template']

    def _compute_rejection_sequence(self):
        parent_id = self.env.context.get('active_id') or self.env.context.get('default_entry_id')
        if parent_id:
            parent = self.env['casting.production.entry'].browse(parent_id)
            if parent.exists() and parent.stage == 'molding_rejection_entry':
                molding_ids = parent.molding_production_ids.ids
                for rec in self:
                    try:
                        rec.sequence = molding_ids.index(rec.id) + 1
                    except ValueError:
                        rec.sequence = 1
                return
        for rec in self:
            rec.sequence = 1

    @api.depends('line_ids.pattern_id')
    def _compute_display_pattern_code(self):
        for rec in self:
            if rec.line_ids:
                rec.display_pattern_code = ", ".join(rec.line_ids.mapped('pattern_id.name'))
            else:
                rec.display_pattern_code = ""

    def action_add_pattern(self):
        self.ensure_one()
        if not self.temp_pattern_id:
            return
        line_vals = {
            'production_id': self.id,
            'casting_id': self.temp_casting_id.id if self.temp_casting_id else False,
            'pattern_id': self.temp_pattern_id.id,
            'cavity': self.temp_cavity,
            'gross_wt': self.temp_casting_id.spec_gross_weight if self.temp_casting_id else 0.0,
        }
        self.line_ids = [(0, 0, line_vals)]
        self.temp_casting_id = False
        self.temp_casting_code_id = False
        self.temp_pattern_id = False
        self.temp_cavity = 0

    def action_cancel_pattern(self):
        self.ensure_one()
        self.temp_casting_id = False
        self.temp_casting_code_id = False
        self.temp_pattern_id = False
        self.temp_cavity = 0

    def action_register(self):
        self.ensure_one()
        return True

    def action_update(self):
        self.ensure_one()
        self._compute_approx_sand_consumed()
        self._compute_total_new_sand()
        return True

    def action_close(self):
        return {'type': 'ir.actions.act_window_close'}

    def action_recalculate_sand(self):
        self.ensure_one()
        self._compute_approx_sand_consumed()
        self._compute_total_new_sand()
        
        sand_weight = 0.0
        if self.line_ids:
            first_pattern = self.line_ids[0].pattern_id
            if first_pattern:
                sand_weight = first_pattern.sand_weight_per_mold
                
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Sand Weight Info',
                'message': f"Sand Weight Per Mold: {sand_weight} kg",
                'type': 'success',
                'sticky': False,
            }
        }

    def action_view_rejection_reasons(self):
        self.ensure_one()
        return {
            'name': 'Rejection Reason',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.molding.production',
            'res_id': self.id,
            'view_mode': 'form',
            'view_id': self.env.ref('casting_management.view_casting_molding_production_reason_form').id,
            'target': 'new',
        }

    def action_save_and_verify(self):
        self.ensure_one()
        # Validate that core consumption details are filled and lot numbers are selected
        if self.total_core_consumption > 0.0:
            if not self.core_consumption_ids:
                raise UserError(_("Please verify BOQ stock and select Lot/Batch numbers for cores before saving."))
            if any(not line.lot_id for line in self.core_consumption_ids):
                raise UserError(_("Please select a Lot/Batch number for all consumed cores before saving."))

        if not self.is_stock_sufficient:
            return self.action_verify_stock()
        if not self.is_core_stock_sufficient:
            return self.action_view_core_details()
        if not self.is_boq_stock_sufficient:
            return self.action_verify_boq_stock()
        
        self.write({'state': 'registered'})
        return True

    def action_verify_stock(self):
        self.ensure_one()
        wizard_vals = {
            'molding_production_id': self.id,
            'sand_type_id': self.sand_type_id.id if self.sand_type_id else False,
            'line_ids': []
        }
        if self.sand_type_id:
            for line in self.sand_type_id.sand_line_ids:
                qty_on_hand = line.material_id.qty_available if line.material_id else 0.0
                consumed_stock = self.approx_sand_consumed * (line.usage_per_100_kg / 100.0)
                rate = line.material_id.standard_price if line.material_id else 0.0
                wizard_vals['line_ids'].append((0, 0, {
                    'material_id': line.material_id.id,
                    'item_name': line.material_id.name,
                    'item_code': line.material_id.default_code,
                    'ratio': line.usage_per_100_kg,
                    'available_stock': qty_on_hand,
                    'consumed_qty': consumed_stock,
                    'rate': rate,
                    'total_rate': consumed_stock * rate,
                }))
        wizard = self.env['casting.verify.stock.wizard'].create(wizard_vals)
        return {
            'name': 'Verify Stock',
            'type': 'ir.actions.act_window',
            'res_model': 'casting.verify.stock.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
        }



class CastingMoldingProductionLine(models.Model):
    _name = 'casting.molding.production.line'
    _description = 'Casting Molding Production Line'

    production_id = fields.Many2one('casting.molding.production', ondelete='cascade')
    casting_id = fields.Many2one('product.template', string='Casting', domain="[('casting_ok', '=', True)]")
    pattern_id = fields.Many2one('product.template', string='Pattern', domain="[('pattern_ok', '=', True)]", required=True)
    cavity = fields.Integer(string='Cavity')
    gross_wt = fields.Float(string='Gross Wt')
    total_cavity = fields.Integer(string='Total Cavity', compute='_compute_total_cavity')

    @api.depends('cavity', 'production_id.mold_qty')
    def _compute_total_cavity(self):
        for line in self:
            line.total_cavity = line.cavity * line.production_id.mold_qty

    def action_delete_line(self):
        self.ensure_one()
        self.unlink()

    def action_edit_line(self):
        self.ensure_one()
        prod = self.production_id
        prod.temp_casting_id = self.casting_id.id
        prod.temp_casting_code_id = self.casting_id.id if self.casting_id else False
        prod.temp_pattern_id = self.pattern_id.id
        prod.temp_cavity = self.cavity
        self.unlink()

    def action_show_info(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Pattern Info',
                'message': f"Pattern: {self.pattern_id.name}\nCasting: {self.casting_id.name if self.casting_id else 'N/A'}\nCavity: {self.cavity}\nGross Weight: {self.gross_wt} kg",
                'sticky': False,
            }
        }


class CastingProductionCoreRejectionLine(models.Model):
    _name = 'casting.production.core.rejection.line'
    _description = 'Casting Production Core Rejection Line'

    production_id = fields.Many2one('casting.production.entry', string='Production Entry', ondelete='cascade')
    pattern_id = fields.Many2one('product.template', string='Pattern Code', domain="[('pattern_ok', '=', True)]", required=True)
    corebox_id = fields.Many2one('product.template', string='CoreBox Name', domain="[('core_ok', '=', True)]", required=True)
    stock_qty = fields.Float(string='Stock', compute='_compute_stock_qty', store=True)
    prod_rej_qty = fields.Float(string='Prod Rej Qty', compute='_compute_prod_rej_qty')
    rej_qty = fields.Float(string='RejQty', default=0.0)
    reason = fields.Selection([
        ('blow_hole', 'Blow Hole'),
        ('sand_inclusion', 'Sand Inclusion'),
        ('pin_hole', 'Pin Hole'),
        ('crack', 'Crack'),
        ('shrinkage', 'Shrinkage'),
        ('slag_inclusion', 'Slag Inclusion'),
        ('cold_shut', 'Cold Shut'),
        ('misrun', 'Misrun'),
        ('pour_short', 'Pour Short'),
        ('short_pouring', 'Short Pouring'),
        ('extra_metal', 'Extra Metal'),
        ('cold', 'Cold'),
        ('blow_holes', 'Blow Holes'),
        ('scar', 'Scar'),
        ('mould_shift', 'Mould Shift'),
        ('mould_leakage', 'Mould Leakage'),
        ('fettling_damage', 'Fettling Damage'),
        ('extra_metal_on_core_area', 'Extra Metal On Core Area'),
        ('defect', 'General Defect'),
        ('other', 'Other'),
    ], string='Reason')

    @api.depends('corebox_id')
    def _compute_stock_qty(self):
        for rec in self:
            if rec.corebox_id:
                rec.stock_qty = rec.corebox_id.qty_available
            else:
                rec.stock_qty = 0.0

    @api.depends('pattern_id', 'corebox_id', 'production_id.casting_id', 'production_id.date')
    def _compute_prod_rej_qty(self):
        for rec in self:
            if rec.pattern_id and rec.corebox_id:
                domain = [
                    ('production_id.pattern_id', '=', rec.pattern_id.id),
                    ('production_id.corebox_id', '=', rec.corebox_id.id),
                ]
                if rec.production_id.casting_id:
                    domain.append(('production_id.casting_id', '=', rec.production_id.casting_id.id))
                if rec.production_id.date:
                    domain.append(('production_id.date', '=', rec.production_id.date))
                prod_lines = self.env['casting.core.production.line'].search(domain)
                rec.prod_rej_qty = sum(line.rej_qty for line in prod_lines)
            else:
                rec.prod_rej_qty = 0.0


class CastingReadingLineMixin(models.AbstractModel):
    _name = 'casting.reading.line.mixin'
    _description = 'Casting Reading Line Mixin'

    is_below_min = fields.Boolean(
        string='Below Min',
        compute='_compute_range_status',
        store=True
    )
    is_above_max = fields.Boolean(
        string='Above Max',
        compute='_compute_range_status',
        store=True
    )
    is_out_of_range = fields.Boolean(
        string='Out of Range',
        compute='_compute_range_status',
        store=True
    )
    status_arrow = fields.Char(
        string=' ',
        compute='_compute_range_status',
        store=True
    )

    @api.depends('min_val', 'max_val', 'achieved_val')
    def _compute_range_status(self):
        for rec in self:
            achieved = rec.achieved_val or 0.0
            minimum = rec.min_val or 0.0
            maximum = rec.max_val or 0.0

            if minimum > 0.0 and achieved < minimum:
                rec.is_below_min = True
                rec.is_above_max = False
                rec.is_out_of_range = True
                rec.status_arrow = '↓'
            elif maximum > 0.0 and achieved > maximum:
                rec.is_below_min = False
                rec.is_above_max = True
                rec.is_out_of_range = True
                rec.status_arrow = '↑'
            else:
                rec.is_below_min = False
                rec.is_above_max = False
                rec.is_out_of_range = False
                rec.status_arrow = ''


class CastingProductionChemicalReading1Line(models.Model):
    _name = 'casting.production.chemical.reading.1.line'
    _inherit = ['casting.reading.line.mixin']
    _description = 'Casting Production Chemical Reading 1 Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    element_name = fields.Char(string='Chemical', required=True)
    min_val = fields.Float(string='Min')
    max_val = fields.Float(string='Max')
    achieved_val = fields.Float(string='Achieved')


class CastingProductionChemicalReading2Line(models.Model):
    _name = 'casting.production.chemical.reading.2.line'
    _inherit = ['casting.reading.line.mixin']
    _description = 'Casting Production Chemical Reading 2 Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    element_name = fields.Char(string='Chemical', required=True)
    min_val = fields.Float(string='Min')
    max_val = fields.Float(string='Max')
    achieved_val = fields.Float(string='Achieved')


class CastingProductionChemicalReading3Line(models.Model):
    _name = 'casting.production.chemical.reading.3.line'
    _inherit = ['casting.reading.line.mixin']
    _description = 'Casting Production Chemical Reading 3 Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    element_name = fields.Char(string='Chemical', required=True)
    min_val = fields.Float(string='Min')
    max_val = fields.Float(string='Max')
    achieved_val = fields.Float(string='Achieved')


class CastingProductionMechanicalReading1Line(models.Model):
    _name = 'casting.production.mechanical.reading.1.line'
    _inherit = ['casting.reading.line.mixin']
    _description = 'Casting Production Mechanical Reading 1 Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    element_name = fields.Char(string='Mechanical', required=True)
    min_val = fields.Float(string='Min')
    max_val = fields.Float(string='Max')
    achieved_val = fields.Float(string='Achieved')


class CastingProductionMechanicalReading2Line(models.Model):
    _name = 'casting.production.mechanical.reading.2.line'
    _inherit = ['casting.reading.line.mixin']
    _description = 'Casting Production Mechanical Reading 2 Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    element_name = fields.Char(string='Mechanical', required=True)
    min_val = fields.Float(string='Min')
    max_val = fields.Float(string='Max')
    achieved_val = fields.Float(string='Achieved')


class CastingProductionMechanicalReading3Line(models.Model):
    _name = 'casting.production.mechanical.reading.3.line'
    _inherit = ['casting.reading.line.mixin']
    _description = 'Casting Production Mechanical Reading 3 Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    element_name = fields.Char(string='Mechanical', required=True)
    min_val = fields.Float(string='Min')
    max_val = fields.Float(string='Max')
    achieved_val = fields.Float(string='Achieved')


class CastingProductionMicroReading1Line(models.Model):
    _name = 'casting.production.micro.reading.1.line'
    _inherit = ['casting.reading.line.mixin']
    _description = 'Casting Production Micro Reading 1 Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    element_name = fields.Char(string='Microstructure', required=True)
    min_val = fields.Float(string='Min')
    max_val = fields.Float(string='Max')
    achieved_val = fields.Float(string='Achieved')


class CastingProductionMicroReading2Line(models.Model):
    _name = 'casting.production.micro.reading.2.line'
    _inherit = ['casting.reading.line.mixin']
    _description = 'Casting Production Micro Reading 2 Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    element_name = fields.Char(string='Microstructure', required=True)
    min_val = fields.Float(string='Min')
    max_val = fields.Float(string='Max')
    achieved_val = fields.Float(string='Achieved')


class CastingProductionMicroReading3Line(models.Model):
    _name = 'casting.production.micro.reading.3.line'
    _inherit = ['casting.reading.line.mixin']
    _description = 'Casting Production Micro Reading 3 Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    element_name = fields.Char(string='Microstructure', required=True)
    min_val = fields.Float(string='Min')
    max_val = fields.Float(string='Max')
    achieved_val = fields.Float(string='Achieved')


class CastingProductionCastingRejectionLine(models.Model):
    _name = 'casting.production.casting.rejection.line'
    _description = 'Casting Production Casting Rejection Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    heat_no_id = fields.Many2one('casting.melting.entry', string='Heat No', required=True)
    production_date = fields.Date(string='Production Date', required=True)
    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal')
    stock_qty = fields.Float(string='Stock in this Grade', default=0.0)
    base_stock_qty = fields.Float(string='Base Stock Qty', default=0.0)
    process = fields.Selection([
        ('knockout', 'Knockout'),
        ('fettling', 'Fettling'),
        ('shotblast', 'Shotblast'),
        ('grinder', 'Grinder'),
        ('visual_inspection', 'Visual Inspection'),
        ('painting', 'Painting'),
        ('galvanize', 'Galvanize'),
        ('machining', 'Machining'),
        ('ced_coating', 'Ced Coating'),
        ('oil_deeping', 'Oil Deeping'),
        ('finish_goods', 'Finish Goods'),
    ], string='Process', required=True)
    rej_qty = fields.Float(string='Poss. Rejection Qty', default=0.0)

    @api.onchange('rej_qty')
    def _onchange_rej_qty(self):
        if self.production_id:
            self.production_id._onchange_casting_rejection_line_ids()
    reason = fields.Selection([
        ('blow_hole', 'Blow Hole'),
        ('sand_inclusion', 'Sand Inclusion'),
        ('pin_hole', 'Pin Hole'),
        ('crack', 'Crack'),
        ('shrinkage', 'Shrinkage'),
        ('slag_inclusion', 'Slag Inclusion'),
        ('cold_shut', 'Cold Shut'),
        ('misrun', 'Misrun'),
        ('pour_short', 'Pour Short'),
        ('short_pouring', 'Short Pouring'),
        ('extra_metal', 'Extra Metal'),
        ('cold', 'Cold'),
        ('blow_holes', 'Blow Holes'),
        ('scar', 'Scar'),
        ('mould_shift', 'Mould Shift'),
        ('mould_leakage', 'Mould Leakage'),
        ('fettling_damage', 'Fettling Damage'),
        ('extra_metal_on_core_area', 'Extra Metal On Core Area'),
        ('defect', 'General Defect'),
        ('other', 'Other'),
    ], string='Reason')

    @api.constrains('rej_qty', 'stock_qty')
    def _check_rej_qty(self):
        if self.env.context.get('skip_rejection_constrain') or self.env.context.get('skip_stock_check'):
            return
        for rec in self:
            if rec.rej_qty < 0:
                raise UserError(_("Rejection quantity cannot be negative."))
            if rec.rej_qty > rec.stock_qty:
                raise UserError(_("Rejection quantity (%s) cannot exceed available stock (%s) for Heat %s.") % (rec.rej_qty, rec.stock_qty, rec.heat_no_id.name))


class CastingPowerConsumptionFurnaceLine(models.Model):
    _name = 'casting.power.consumption.furnace.line'
    _description = 'Casting Power Consumption Furnace Line'
    _order = 'date asc, id asc'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    date = fields.Date(string='Date', required=True)
    start_unit_kwh = fields.Float(string='StartUnit(KWH)', default=0.0)
    end_unit_kwh = fields.Float(string='EndUnit(KWH)', default=0.0)
    diff_unit_kwh = fields.Float(string='DiffUnit(KWH)', compute='_compute_diff', store=True)
    starting_kvah = fields.Float(string='Starting KVAH', default=0.0)
    ending_kvah = fields.Float(string='Ending KVAH', default=0.0)
    consumed_kvah = fields.Float(string='Consumed KVAH', compute='_compute_diff', store=True)

    @api.depends('start_unit_kwh', 'end_unit_kwh', 'starting_kvah', 'ending_kvah')
    def _compute_diff(self):
        for rec in self:
            rec.diff_unit_kwh = max(0.0, rec.end_unit_kwh - rec.start_unit_kwh)
            rec.consumed_kvah = max(0.0, rec.ending_kvah - rec.starting_kvah)


class CastingPowerConsumptionAuxillaryLine(models.Model):
    _name = 'casting.power.consumption.auxillary.line'
    _description = 'Casting Power Consumption Auxillary Line'
    _order = 'date asc, id asc'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    date = fields.Date(string='Date', required=True)
    start_unit_kwh = fields.Float(string='StartUnit(KWH)', default=0.0)
    end_unit_kwh = fields.Float(string='EndUnit(KWH)', default=0.0)
    diff_unit_kwh = fields.Float(string='DiffUnit(KWH)', compute='_compute_diff', store=True)
    starting_kvah = fields.Float(string='Starting KVAH', default=0.0)
    ending_kvah = fields.Float(string='Ending KVAH', default=0.0)
    consumed_kvah = fields.Float(string='Consumed KVAH', compute='_compute_diff', store=True)

    @api.depends('start_unit_kwh', 'end_unit_kwh', 'starting_kvah', 'ending_kvah')
    def _compute_diff(self):
        for rec in self:
            rec.diff_unit_kwh = max(0.0, rec.end_unit_kwh - rec.start_unit_kwh)
            rec.consumed_kvah = max(0.0, rec.ending_kvah - rec.starting_kvah)


class CastingPowerConsumptionVf1Line(models.Model):
    _name = 'casting.power.consumption.vf1.line'
    _description = 'Casting Power Consumption VF-1 Line'
    _order = 'date asc, id asc'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    date = fields.Date(string='Date', required=True)
    start_unit_kwh = fields.Float(string='StartUnit(KWH)', default=0.0)
    end_unit_kwh = fields.Float(string='EndUnit(KWH)', default=0.0)
    diff_unit_kwh = fields.Float(string='DiffUnit(KWH)', compute='_compute_diff', store=True)
    starting_kvah = fields.Float(string='Starting KVAH', default=0.0)
    ending_kvah = fields.Float(string='Ending KVAH', default=0.0)
    consumed_kvah = fields.Float(string='Consumed KVAH', compute='_compute_diff', store=True)

    @api.depends('start_unit_kwh', 'end_unit_kwh', 'starting_kvah', 'ending_kvah')
    def _compute_diff(self):
        for rec in self:
            rec.diff_unit_kwh = max(0.0, rec.end_unit_kwh - rec.start_unit_kwh)
            rec.consumed_kvah = max(0.0, rec.ending_kvah - rec.starting_kvah)


class CastingProductionHeatReasonLine(models.Model):
    _name = 'casting.production.heat.reason.line'
    _description = 'Casting Production Heat Reason Line'
    _order = 'date asc, id asc'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    date = fields.Date(string='Production Date', required=True)
    total_heat = fields.Integer(string='Total Heat', default=0)
    reason = fields.Char(string='Reason')


class CastingMoldingCoreConsumption(models.Model):
    _name = 'casting.molding.core.consumption'
    _description = 'Molding Core Consumption'

    production_id = fields.Many2one('casting.molding.production', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Core Box Name', required=True)
    qty_per_mold = fields.Char(string='Qty per casting')
    lot_id = fields.Many2one('stock.lot', string='Lot/Batch')
    consumed_qty = fields.Float(string='Core Consumed Qty')



