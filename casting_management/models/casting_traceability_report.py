# -*- coding: utf-8 -*-
from odoo import fields, models, api


class CastingProductionEntryTraceabilityConsumption(models.Model):
    _name = 'casting.production.entry.traceability.consumption'
    _description = 'Casting Traceability Consumption Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    batch_no = fields.Char(string='Batch No')
    supplier_name = fields.Char(string='Supplier Name')
    item_name = fields.Char(string='Item Name')
    qty = fields.Float(string='Qty(In Kg)', digits=(16, 2))
    rate = fields.Float(string='Rate', digits=(16, 2))


class CastingProductionEntryTraceabilityInvoice(models.Model):
    _name = 'casting.production.entry.traceability.invoice'
    _description = 'Casting Traceability Invoice Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    customer_name = fields.Char(string='Customer Name')
    invoice_no = fields.Char(string='Invoice No')
    qty = fields.Float(string='Qty', digits=(16, 2))
    invoice_date = fields.Date(string='Invoice Date')
    dispatch_as = fields.Char(string='Dispatch As')


class CastingProductionEntryTraceabilityRejection(models.Model):
    _name = 'casting.production.entry.traceability.rejection'
    _description = 'Casting Traceability Rejection Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    rej_qty = fields.Float(string='Rej Qty', digits=(16, 2))
    reason = fields.Char(string='Reason')
    rejected_date = fields.Date(string='Rejected Date')



class CastingProductionEntryTraceabilityProcess(models.Model):
    _name = 'casting.production.entry.traceability.process'
    _description = 'Casting Traceability Process Line'

    production_id = fields.Many2one('casting.production.entry', ondelete='cascade')
    process_name = fields.Char(string='Process Name')
    process_date = fields.Date(string='Process Date')
    process_qty = fields.Float(string='Process Qty', digits=(16, 2))
    operator = fields.Char(string='Operator')


class CastingProductionEntry(models.Model):
    _inherit = 'casting.production.entry'

    # Bordered production details panel fields
    pattern_code = fields.Char(string='Pattern Code', compute='_compute_pattern_code')
    gross_weight_per_pc = fields.Float(string='Gross Weight per Pc', compute='_compute_gross_weight_per_pc')
    total_weight_computed = fields.Float(string='Total Weight', compute='_compute_total_weight_computed')
    company_name = fields.Char(string='Company Name', compute='_compute_company_name')
    yield_percentage_display = fields.Char(string='Yield', compute='_compute_yield_percentage_display')
    heat_reason_line_ids = fields.One2many(
        'casting.production.heat.reason.line',
        'production_id',
        compute='_compute_heat_reason_line_ids',
        string='Heat Reasons'
    )


    traceability_consumption_ids = fields.One2many(
        'casting.production.entry.traceability.consumption',
        'production_id',
        compute='_compute_traceability_details',
        string='Traceability Consumption'
    )
    traceability_invoice_ids = fields.One2many(
        'casting.production.entry.traceability.invoice',
        'production_id',
        compute='_compute_traceability_details',
        string='Traceability Invoice'
    )
    traceability_rejection_ids = fields.One2many(
        'casting.production.entry.traceability.rejection',
        'production_id',
        compute='_compute_traceability_details',
        string='Traceability Rejections'
    )
    traceability_process_ids = fields.One2many(
        'casting.production.entry.traceability.process',
        'production_id',
        compute='_compute_traceability_details',
        string='Traceability Processes'
    )

    @api.depends('pattern_id', 'casting_id')
    def _compute_pattern_code(self):
        for rec in self:
            pattern = rec.pattern_id or rec.casting_id.pattern_id
            rec.pattern_code = pattern.default_code or pattern.name or ""

    @api.depends('casting_id')
    def _compute_gross_weight_per_pc(self):
        for rec in self:
            rec.gross_weight_per_pc = rec.casting_id.spec_gross_weight or 0.0

    @api.depends('qty', 'per_pc_weight')
    def _compute_total_weight_computed(self):
        for rec in self:
            rec.total_weight_computed = rec.qty * (rec.casting_id.spec_after_fettling_weight or 0.0)

    @api.depends('per_pc_weight', 'gross_weight_per_pc')
    def _compute_yield_percentage_display(self):
        for rec in self:
            p_weight = rec.casting_id.spec_after_fettling_weight or 0.0
            g_weight = rec.casting_id.spec_gross_weight or 0.0
            if g_weight > 0.0:
                yield_val = (p_weight / g_weight) * 100.0
                rec.yield_percentage_display = f"{yield_val:.2f}%"
            else:
                rec.yield_percentage_display = "0.00%"

    def _compute_company_name(self):
        for rec in self:
            rec.company_name = self.env.company.name or "VISHAL FOUNDRY"

    @api.model
    def default_get(self, fields_list):
        res = super(CastingProductionEntry, self).default_get(fields_list)
        if res.get('stage') == 'heat_reason' or self.env.context.get('default_stage') == 'heat_reason':
            today = fields.Date.today()
            res['heat_reason_month'] = str(today.month)
            res['heat_reason_year'] = str(today.year)
        return res

    @api.depends('heat_reason_month', 'heat_reason_year')
    def _compute_heat_reason_line_ids(self):
        for rec in self:
            if rec.stage == 'heat_reason' and rec.heat_reason_month and rec.heat_reason_year:
                lines = self.env['casting.production.heat.reason.line'].search([])
                matching_lines = lines.filtered(
                    lambda l: str(l.date.month) == rec.heat_reason_month and str(l.date.year) == rec.heat_reason_year
                )
                rec.heat_reason_line_ids = matching_lines
            else:
                rec.heat_reason_line_ids = self.env['casting.production.heat.reason.line']

    @api.depends('heat_line_ids.heat_no_id', 'casting_id')


    def _compute_traceability_details(self):
        for rec in self:
            heats = rec.heat_line_ids.mapped('heat_no_id')
            
            # Recalculate and correct database quantity/state inconsistencies for the heats in this report
            if rec.casting_id and heats:
                for heat in heats:
                    pouring_lines = self.env['casting.pouring.entry.line'].search([
                        ('casting_id', '=', rec.casting_id.id),
                        ('pouring_id.heat_no_id', '=', heat.id),
                        ('pouring_id.state', '=', 'registered')
                    ])
                    total_poured = sum(line.qty for line in pouring_lines)
                    if total_poured <= 0.0:
                        continue
                        
                    stages_order = [
                        'knockout', 'fettling', 'shotblast', 'grinder', 'visual_inspection',
                        'painting', 'galvanize', 'machining', 'ced_coating', 'oil_deeping',
                        'first_stage_inspection', 'second_stage_inspection', 'finish_goods'
                    ]
                    prod_helper = self.env['casting.production.entry']
                    route = self.env['casting.route.master'].search([
                        ('product_id', '=', rec.casting_id.id)
                    ], limit=1)
                    if route:
                        route_stages = []
                        for r_line in route.route_line_ids.sorted('sequence'):
                            stg = prod_helper._process_to_stage(r_line.process_id.name)
                            if stg:
                                route_stages.append(stg)
                        stages_order = route_stages + [s for s in stages_order if s not in route_stages]
                        
                    rejections = self.env['casting.production.casting.rejection.line'].search([
                        ('production_id.casting_id', '=', rec.casting_id.id),
                        ('heat_no_id', '=', heat.id),
                        ('production_id.state', '=', 'registered')
                    ])
                    stage_rejections = {}
                    for rej in rejections:
                        stage_rejections[rej.process] = stage_rejections.get(rej.process, 0.0) + rej.rej_qty
                        
                    current_qty = total_poured
                    for stage in stages_order:
                        entries = self.env['casting.production.entry'].with_context(skip_rejection_constrain=True, skip_stock_check=True).search([
                            ('casting_id', '=', rec.casting_id.id),
                            ('stage', '=', stage),
                            ('heat_line_ids.heat_no_id', '=', heat.id)
                        ])
                        if not entries:
                            continue
                            
                        for entry in entries:
                            if entry.state != 'registered':
                                entry.with_context(skip_rejection_constrain=True, skip_stock_check=True).write({'state': 'registered'})
                                
                        rej_qty = stage_rejections.get(stage, 0.0)
                        stage_qty = current_qty
                        
                        for entry in entries:
                            entry.with_context(skip_rejection_constrain=True, skip_stock_check=True).write({
                                'qty': stage_qty,
                                'rej_qty': rej_qty,
                                'state': 'registered'
                            })
                            if entry.heat_line_ids:
                                for hl in entry.heat_line_ids:
                                    if hl.heat_no_id.id == heat.id:
                                        hl.with_context(skip_rejection_constrain=True, skip_stock_check=True).write({'qty': stage_qty})
                        current_qty = max(0.0, current_qty - rej_qty)

            consumption_vals = []
            invoice_vals = []
            rejection_vals = []
            process_vals = []

            heats = rec.heat_line_ids.mapped('heat_no_id')
            heat_nos = heats.mapped('heat_no')

            lot_cache = {}

            # 1. Populate Consumption Detail lines
            for heat in heats:
                for cons_line in heat.consumption_line_ids:
                    lot = cons_line.lot_id
                    supplier_name = ""
                    rate = 0.0

                    if lot:
                        if lot.id in lot_cache:
                            supplier_name, rate = lot_cache[lot.id]
                        else:
                            sml = self.env['stock.move.line'].search([
                                ('lot_id', '=', lot.id),
                                ('state', '=', 'done'),
                                ('picking_id.picking_type_id.code', '=', 'incoming')
                            ], limit=1)
                            if sml:
                                supplier_name = sml.picking_id.partner_id.name or ""
                                if sml.move_id and sml.move_id.purchase_line_id:
                                    rate = sml.move_id.purchase_line_id.price_unit
                                else:
                                    rate = cons_line.raw_material_id.standard_price or 0.0
                            else:
                                rate = cons_line.raw_material_id.standard_price or 0.0
                            lot_cache[lot.id] = (supplier_name, rate)
                    else:
                        rate = cons_line.raw_material_id.standard_price or 0.0

                    consumption_vals.append({
                        'batch_no': lot.name if lot else "",
                        'supplier_name': supplier_name,
                        'item_name': cons_line.raw_material_id.name,
                        'qty': cons_line.consumption_qty,
                        'rate': rate
                    })

            # 2. Populate Rejection Detail lines
            if rec.casting_id and heats:
                rejections = self.env['casting.production.casting.rejection.line'].search([
                    ('production_id.casting_id', '=', rec.casting_id.id),
                    ('heat_no_id', 'in', heats.ids)
                ])
                reason_selection = self.env['casting.production.casting.rejection.line']._fields['reason'].selection
                reason_map = dict(reason_selection or [])
                for rej in rejections:
                    if rej.rej_qty <= 0.0:
                        continue
                    reason_key = rej.reason or ""
                    reason_label = reason_map.get(reason_key, reason_key.upper().replace("_", " "))
                    rejection_vals.append({
                        'rej_qty': rej.rej_qty,
                        'reason': reason_label,
                        'rejected_date': rej.production_id.date
                    })


            # 3. Populate Production Process Detail lines
            if rec.casting_id and heats:
                other_entries = self.env['casting.production.entry'].search([
                    ('casting_id', '=', rec.casting_id.id),
                    ('heat_line_ids.heat_no_id', 'in', heats.ids)
                ], order='date asc, id asc')
                
                has_fg_entry = False
                latest_date = fields.Date.today()
                
                for entry in other_entries:
                    if entry.stage in ['melting_entry', 'pouring_entry', 'core_production', 'mold_production']:
                        continue

                    if entry.stage == 'finish_goods':
                        has_fg_entry = True

                    process_name = entry._stage_to_process_name(entry.stage) or entry.stage.upper()
                    emp = entry.employee_id
                    operator = f"{emp.name} ({emp.employee_code})" if emp and emp.employee_code else (emp.name if emp else "")
                    latest_date = entry.date or latest_date

                    process_vals.append({
                        'process_name': process_name,
                        'process_date': entry.date,
                        'process_qty': entry.qty,
                        'operator': operator
                    })

                if not has_fg_entry:
                    process_vals.append({
                        'process_name': 'FINISH GOODS',
                        'process_date': latest_date,
                        'process_qty': current_qty,
                        'operator': ''
                    })

            # 4. Populate Invoice Detail lines
            if rec.casting_id and heat_nos:
                product_ids = rec.casting_id.product_variant_ids.ids
                smls = self.env['stock.move.line'].search([
                    ('product_id', 'in', product_ids),
                    ('state', '=', 'done'),
                    ('location_id.usage', '=', 'internal'),
                    ('location_dest_id.usage', '=', 'customer'),
                    ('lot_id.name', 'in', heat_nos)
                ])

                for sml in smls:
                    sm = sml.move_id
                    so = sm.picking_id.sale_id if sm.picking_id else False
                    invoice_no = ""
                    invoice_date = False

                    if so:
                        invoices = so.invoice_ids.filtered(lambda inv: inv.move_type == 'out_invoice' and inv.state != 'cancel')
                        if invoices:
                            invoice_no = invoices[0].name or ""
                            invoice_date = invoices[0].invoice_date

                    dispatch_as = sml.product_id.default_code or sml.product_id.name

                    invoice_vals.append({
                        'customer_name': sml.picking_id.partner_id.name if sml.picking_id else "",
                        'invoice_no': invoice_no,
                        'qty': sml.quantity,
                        'invoice_date': invoice_date,
                        'dispatch_as': dispatch_as
                    })

            # Save real records in the database if the ID is real (integer database ID)
            real_id = isinstance(rec.id, int)
            if real_id:
                # 1. Consumption Details (using raw SQL to bypass ORM cache invalidation)
                self.env.cr.execute("DELETE FROM casting_production_entry_traceability_consumption WHERE production_id = %s", [rec.id])
                inserted_cons_ids = []
                for val in consumption_vals:
                    self.env.cr.execute("""
                        INSERT INTO casting_production_entry_traceability_consumption (production_id, batch_no, supplier_name, item_name, qty, rate)
                        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
                    """, [rec.id, val['batch_no'], val['supplier_name'], val['item_name'], val['qty'], val['rate']])
                    inserted_cons_ids.append(self.env.cr.fetchone()[0])
                rec.traceability_consumption_ids = self.env['casting.production.entry.traceability.consumption'].browse(inserted_cons_ids)

                # 2. Rejection Details (using raw SQL)
                self.env.cr.execute("DELETE FROM casting_production_entry_traceability_rejection WHERE production_id = %s", [rec.id])
                inserted_rej_ids = []
                for val in rejection_vals:
                    self.env.cr.execute("""
                        INSERT INTO casting_production_entry_traceability_rejection (production_id, rej_qty, reason, rejected_date)
                        VALUES (%s, %s, %s, %s) RETURNING id
                    """, [rec.id, val['rej_qty'], val['reason'], val['rejected_date'] or None])
                    inserted_rej_ids.append(self.env.cr.fetchone()[0])
                rec.traceability_rejection_ids = self.env['casting.production.entry.traceability.rejection'].browse(inserted_rej_ids)

                # 3. Process Details (using raw SQL)
                self.env.cr.execute("DELETE FROM casting_production_entry_traceability_process WHERE production_id = %s", [rec.id])
                inserted_proc_ids = []
                for val in process_vals:
                    self.env.cr.execute("""
                        INSERT INTO casting_production_entry_traceability_process (production_id, process_name, process_date, process_qty, operator)
                        VALUES (%s, %s, %s, %s, %s) RETURNING id
                    """, [rec.id, val['process_name'], val['process_date'] or None, val['process_qty'], val['operator']])
                    inserted_proc_ids.append(self.env.cr.fetchone()[0])
                rec.traceability_process_ids = self.env['casting.production.entry.traceability.process'].browse(inserted_proc_ids)

                # 4. Invoice Details (using raw SQL)
                self.env.cr.execute("DELETE FROM casting_production_entry_traceability_invoice WHERE production_id = %s", [rec.id])
                inserted_inv_ids = []
                for val in invoice_vals:
                    self.env.cr.execute("""
                        INSERT INTO casting_production_entry_traceability_invoice (production_id, customer_name, invoice_no, qty, invoice_date, dispatch_as)
                        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
                    """, [rec.id, val['customer_name'], val['invoice_no'], val['qty'], val['invoice_date'] or None, val['dispatch_as']])
                    inserted_inv_ids.append(self.env.cr.fetchone()[0])
                rec.traceability_invoice_ids = self.env['casting.production.entry.traceability.invoice'].browse(inserted_inv_ids)
            else:
                # Fallback to virtual records during creation/draft edit mode
                consumption_lines = self.env['casting.production.entry.traceability.consumption']
                for val in consumption_vals:
                    consumption_lines |= self.env['casting.production.entry.traceability.consumption'].new(val)
                rec.traceability_consumption_ids = consumption_lines

                rejection_lines = self.env['casting.production.entry.traceability.rejection']
                for val in rejection_vals:
                    rejection_lines |= self.env['casting.production.entry.traceability.rejection'].new(val)
                rec.traceability_rejection_ids = rejection_lines

                process_lines = self.env['casting.production.entry.traceability.process']
                for val in process_vals:
                    process_lines |= self.env['casting.production.entry.traceability.process'].new(val)
                rec.traceability_process_ids = process_lines

                invoice_lines = self.env['casting.production.entry.traceability.invoice']
                for val in invoice_vals:
                    invoice_lines |= self.env['casting.production.entry.traceability.invoice'].new(val)
                rec.traceability_invoice_ids = invoice_lines
