# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError
from datetime import timedelta
import math
import logging

_logger = logging.getLogger(__name__)

class CastingProductionEstimator(models.TransientModel):
    _name = 'casting.production.estimator'
    _description = 'Casting Production & Delivery Estimator'

    product_id = fields.Many2one(
        'product.template',
        string='Select Casting',
        required=True,
        domain="[('casting_ok', '=', True)]"
    )
    quantity = fields.Float(string='Order Quantity', default=1000.0, required=True)
    start_date = fields.Date(string='Starting Date', default=fields.Date.context_today, required=True)
    expected_scrap_rate = fields.Float(string='Expected Scrap Rate (%)', default=5.0)
    melting_yield = fields.Float(string='Melting Yield (%)', default=65.0)

    # Output fields (computed)
    calculated = fields.Boolean(string='Calculated', default=False)
    gross_weight_per_pc = fields.Float(string='Gross Weight per Pc (kg)', readonly=True)
    total_gross_weight_tons = fields.Float(string='Total Gross Weight (Tons)', readonly=True)
    total_liquid_metal_tons = fields.Float(string='Required Liquid Metal (Tons)', readonly=True)
    
    # Cost Breakdown
    estimated_rm_metal_cost = fields.Float(string='Metal Charge Cost (INR)', readonly=True)
    estimated_rm_molding_sand_cost = fields.Float(string='Molding Sand Cost (INR)', readonly=True)
    estimated_rm_core_sand_cost = fields.Float(string='Core Sand Cost (INR)', readonly=True)
    
    estimated_rm_cost = fields.Float(string='Estimated Total RM Cost (INR)', readonly=True)
    cost_per_piece = fields.Float(string='RM Cost per Piece', readonly=True)
    estimated_days_to_complete = fields.Float(string='Total Days Needed', readonly=True)
    estimated_delivery_date = fields.Date(string='Estimated Delivery Date', readonly=True)
    bottleneck_process_id = fields.Many2one('casting.production.process', string='Bottleneck Process', readonly=True)

    # Material Lines
    line_ids = fields.One2many(
        'casting.production.estimator.line',
        'estimator_id',
        string='Material Stock Details'
    )

    def action_calculate_estimates(self):
        self.ensure_one()
        if self.quantity <= 0.0:
            raise UserError(_("Please enter a quantity greater than zero."))
        if self.melting_yield <= 0.0:
            raise UserError(_("Melting yield must be greater than zero."))

        # 1. Weights
        product = self.product_id
        weight = product.spec_gross_weight or product.spec_invoice_weight or product.spec_after_fettling_weight or 0.0
        if weight <= 0.0:
            weight = 1.0  # Fallback to avoid zero weights

        total_gross_weight_kg = self.quantity * weight
        total_gross_weight_tons = total_gross_weight_kg / 1000.0

        # Adjust for scrap rate & melting yield
        scrap_factor = (100.0 - self.expected_scrap_rate) / 100.0
        if scrap_factor <= 0.0:
            scrap_factor = 0.95
        
        yield_factor = self.melting_yield / 100.0
        
        required_liquid_metal_kg = total_gross_weight_kg / (scrap_factor * yield_factor)
        required_liquid_metal_tons = required_liquid_metal_kg / 1000.0

        # 2. Raw Material Cost Calculations
        # 2a. Metal Charge Cost
        metal_cost_per_kg = 0.0
        route = self.env['casting.route.master'].search([('product_id', '=', product.id)], limit=1)
        metal_grade = route.metal_grade_id if route else product.applicable_grade_ids[:1]
        charge_master = False
        
        if metal_grade:
            charge_master = self.env['casting.charge.master'].search([
                ('metal_grade_id', '=', metal_grade.id),
                ('is_default', '=', True)
            ], limit=1)
            if not charge_master:
                charge_master = self.env['casting.charge.master'].search([
                    ('metal_grade_id', '=', metal_grade.id)
                ], limit=1)
                
            if charge_master:
                for line in charge_master.charging_line_ids:
                    material_cost = line.product_id.standard_price or 0.0
                    metal_cost_per_kg += (line.usage_qty / 100.0) * material_cost
                for line in charge_master.reclaim_line_ids:
                    reclaim_cost = line.foundry_return_id.standard_price or 0.0
                    metal_cost_per_kg += (line.reclaim_percentage / 100.0) * reclaim_cost

        estimated_rm_metal_cost = required_liquid_metal_kg * metal_cost_per_kg

        # 2b. Molding Sand Cost
        estimated_rm_molding_sand_cost = 0.0
        total_molding_sand_needed_kg = 0.0
        pattern = product.pattern_id
        molding_sand = False
        if pattern:
            molding_sand = pattern.sand_type_id
            sand_weight_per_mold = pattern.sand_weight_per_mold or 0.0
            cavity = pattern.cavity_per_mold or 1.0
            if cavity <= 0.0:
                cavity = 1.0
            
            molding_sand_wt_per_pc = sand_weight_per_mold / cavity
            total_molding_sand_needed_kg = molding_sand_wt_per_pc * (self.quantity / scrap_factor)
            
            molding_sand_cost_per_kg = 0.0
            if molding_sand:
                for line in molding_sand.sand_line_ids:
                    molding_sand_cost_per_kg += (line.usage_per_100_kg / 100.0) * (line.material_id.standard_price or 0.0)
                    
            estimated_rm_molding_sand_cost = total_molding_sand_needed_kg * molding_sand_cost_per_kg

        # 2c. Core Sand Cost
        estimated_rm_core_sand_cost = 0.0
        cores = self.env['product.template'].search([
            ('core_ok', '=', True),
            ('casting_id', '=', product.id)
        ])
        for core in cores:
            core_sand = core.sand_type_id
            core_sand_cost_per_kg = 0.0
            if core_sand:
                for line in core_sand.sand_line_ids:
                    core_sand_cost_per_kg += (line.usage_per_100_kg / 100.0) * (line.material_id.standard_price or 0.0)
            
            for line in core.core_line_ids:
                if line.used_for_production:
                    core_wt = line.weight or 0.0
                    per_casting = line.per_casting or 0.0
                    total_cores_needed = per_casting * (self.quantity / scrap_factor)
                    total_core_sand_needed_kg = core_wt * total_cores_needed
                    estimated_rm_core_sand_cost += total_core_sand_needed_kg * core_sand_cost_per_kg

        estimated_rm_cost = estimated_rm_metal_cost + estimated_rm_molding_sand_cost + estimated_rm_core_sand_cost
        cost_per_piece = estimated_rm_cost / self.quantity

        # 3. Timeline / Production Duration calculation
        total_days = 0.0
        max_process_days = 0.0
        bottleneck_proc = False

        if route and route.route_line_ids:
            for line in route.route_line_ids:
                cycle_mins = line.cycle_time_mins or 1.0
                efficiency = line.worker_efficiency or 1.0
                if efficiency <= 0.0:
                    efficiency = 1.0
                    
                pcs_per_hour = (60.0 / cycle_mins) * efficiency
                daily_hours = line.daily_working_hours or 8.0
                if daily_hours <= 0.0:
                    daily_hours = 8.0
                    
                pcs_per_day = pcs_per_hour * daily_hours
                
                # In sequential process, each step takes its time
                process_days = self.quantity / pcs_per_day if pcs_per_day > 0 else 0.0
                total_days += process_days
                
                if process_days > max_process_days:
                    max_process_days = process_days
                    bottleneck_proc = line.process_id

        # Forecast delivery date
        completion_days = math.ceil(total_days)
        estimated_delivery = self.start_date + timedelta(days=completion_days)

        # 4. Generate Material Requirements list (Verify Stock table style)
        line_vals = []
        
        # 4a. Metal Charge Materials
        if metal_grade and charge_master:
            for line in charge_master.charging_line_ids:
                req_qty = (line.usage_qty / 100.0) * required_liquid_metal_kg
                avail = line.product_id.qty_available or 0.0
                line_vals.append((0, 0, {
                    'material_id': line.product_id.id,
                    'material_type': 'metal',
                    'required_qty': req_qty,
                    'available_qty': avail,
                    'is_shortage': avail < req_qty,
                    'to_order_qty': max(0.0, req_qty - avail),
                }))
            for line in charge_master.reclaim_line_ids:
                req_qty = (line.reclaim_percentage / 100.0) * required_liquid_metal_kg
                avail = line.foundry_return_id.qty_available or 0.0
                line_vals.append((0, 0, {
                    'material_id': line.foundry_return_id.id,
                    'material_type': 'metal',
                    'required_qty': req_qty,
                    'available_qty': avail,
                    'is_shortage': avail < req_qty,
                    'to_order_qty': max(0.0, req_qty - avail),
                }))

        # 4b. Molding Sand Materials
        if pattern and molding_sand:
            for line in molding_sand.sand_line_ids:
                req_qty = (line.usage_per_100_kg / 100.0) * total_molding_sand_needed_kg
                avail = line.material_id.qty_available or 0.0
                line_vals.append((0, 0, {
                    'material_id': line.material_id.id,
                    'material_type': 'molding_sand',
                    'required_qty': req_qty,
                    'available_qty': avail,
                    'is_shortage': avail < req_qty,
                    'to_order_qty': max(0.0, req_qty - avail),
                }))

        # 4c. Core Sand Materials
        core_materials = {}
        for core in cores:
            core_sand = core.sand_type_id
            if core_sand:
                for sand_line in core_sand.sand_line_ids:
                    core_prod_wt = 0.0
                    for line in core.core_line_ids:
                        if line.used_for_production:
                            core_prod_wt += (line.weight or 0.0) * (line.per_casting or 0.0) * (self.quantity / scrap_factor)
                    
                    req_qty = (sand_line.usage_per_100_kg / 100.0) * core_prod_wt
                    mat_id = sand_line.material_id.id
                    core_materials[mat_id] = core_materials.get(mat_id, 0.0) + req_qty
                    
        for mat_id, req_qty in core_materials.items():
            product_tmpl = self.env['product.template'].browse(mat_id)
            avail = product_tmpl.qty_available or 0.0
            line_vals.append((0, 0, {
                'material_id': mat_id,
                'material_type': 'core_sand',
                'required_qty': req_qty,
                'available_qty': avail,
                'is_shortage': avail < req_qty,
                'to_order_qty': max(0.0, req_qty - avail),
            }))

        _logger.info("=== ESTIMATOR LINE VALS ===")
        for val in line_vals:
            _logger.info("Material ID: %s, Req: %s, Avail: %s, Shortage: %s",
                         val[2]['material_id'], val[2]['required_qty'], val[2]['available_qty'], val[2]['is_shortage'])

        self.write({
            'calculated': True,
            'gross_weight_per_pc': weight,
            'total_gross_weight_tons': total_gross_weight_tons,
            'total_liquid_metal_tons': required_liquid_metal_tons,
            'estimated_rm_metal_cost': estimated_rm_metal_cost,
            'estimated_rm_molding_sand_cost': estimated_rm_molding_sand_cost,
            'estimated_rm_core_sand_cost': estimated_rm_core_sand_cost,
            'estimated_rm_cost': estimated_rm_cost,
            'cost_per_piece': cost_per_piece,
            'estimated_days_to_complete': total_days,
            'estimated_delivery_date': estimated_delivery,
            'bottleneck_process_id': bottleneck_proc.id if bottleneck_proc else False,
            'line_ids': [(5, 0, 0)] + line_vals
        })
        
        # Re-open wizard to show results
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'casting.production.estimator',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new'
        }


class CastingProductionEstimatorLine(models.TransientModel):
    _name = 'casting.production.estimator.line'
    _description = 'Casting Production Estimator Material Line'

    estimator_id = fields.Many2one('casting.production.estimator', ondelete='cascade')
    material_id = fields.Many2one('product.template', string='Material')
    material_type = fields.Selection([
        ('metal', 'Metal Charge'),
        ('molding_sand', 'Molding Sand'),
        ('core_sand', 'Core Sand')
    ], string='Material Type')
    required_qty = fields.Float(string='Required Qty (kg)', digits=(16, 2))
    available_qty = fields.Float(string='Available Qty (kg)', digits=(16, 2))
    is_shortage = fields.Boolean(string='Shortage', default=False)
    to_order_qty = fields.Float(string='Qty to Order', digits=(16, 2))
