# -*- coding: utf-8 -*-
from odoo import fields, models, api

import re

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    port_code = fields.Char(string='Port Code')
    customer_order_date = fields.Date(string='Customer Order Date')
    order_sr_no = fields.Char(string='Order Sr. No.')
    commercial_partner_id = fields.Many2one(related='partner_id.commercial_partner_id', string='Commercial Entity')

    def _get_partner_pan(self, partner):
        if not partner:
            return ''
        pan = getattr(partner, 'l10n_in_pan', False) or getattr(partner, 'pan_no', False)
        if pan:
            return pan
        vat = partner.vat or getattr(partner, 'gst_no', False) or ''
        if len(vat) >= 12:
            return vat[2:12]
        return ''

    def _get_partner_gst(self, partner):
        if not partner:
            return ''
        return partner.vat or getattr(partner, 'gst_no', False) or ''

    def _get_state_code(self, state):
        if not state:
            return ''
        return getattr(state, 'l10n_in_tin', False) or state.code or ''


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    sr_no = fields.Integer(string='Sr. No.', compute='_compute_line_sequence')
    rough_machining_rate = fields.Float(
        string='Rough Machining Rate', 
        compute='_compute_machining_rates', 
        store=True, 
        readonly=False, 
        precompute=True
    )
    fully_machined_rate = fields.Float(
        string='Fully Machined Rate', 
        compute='_compute_machining_rates', 
        store=True, 
        readonly=False, 
        precompute=True
    )
    casting_code = fields.Char(string='Casting Code', compute='_compute_casting_code', store=True, readonly=False, precompute=True)
    part_no = fields.Char(string='Part No.')
    casting_drawing_no = fields.Char(string='Casting Drawing No.')
    machine_drawing_no = fields.Char(string='Machining Drawing No.')
    grade = fields.Char(string='Grade')
    standard = fields.Char(string='Standard')
    casting_price_pc = fields.Float(
        string='Casting Price / PC in RS.',
        compute='_compute_casting_price_pc',
        store=True,
        digits=(16, 2),
    )
    machining_rate_pc = fields.Float(string='Machining Rate / Pc in RS.', digits=(16, 2))
    pf_charges_pc = fields.Float(string='P & F Charges / Pc in RS.', digits=(16, 2))
    total_cost_pc = fields.Float(
        string='Total Cost / Pc in RS.',
        compute='_compute_total_cost_pc',
        store=True,
        digits=(16, 2),
    )
    fixture_cost = fields.Float(string="Fixture Cost in 'RS.'", digits=(16, 2))
    gauge_cost = fields.Float(string='Gauge Cost in RS.', digits=(16, 2))
    pattern_development_cost = fields.Float(string='Pattern Development Cost in RS.', digits=(16, 2))

    @api.depends('product_id', 'product_id.default_code', 'product_id.product_tmpl_id.default_code', 'product_id.display_name')
    def _compute_casting_code(self):
        for line in self:
            code = False
            if line.product_id:
                prod = line.product_id
                tmpl = prod.product_tmpl_id
                code = (
                    prod.default_code or 
                    tmpl.default_code or 
                    getattr(tmpl, 'code', False) or 
                    getattr(tmpl, 'part_no', False) or 
                    getattr(tmpl, 'spec_casting_drawing', False) or 
                    getattr(tmpl, 'part_drawing_no', False)
                )
                if not code and prod.display_name:
                    match = re.match(r'^\[(.*?)\]', prod.display_name.strip())
                    if match:
                        code = match.group(1)
            line.casting_code = code or ''
    metal_name = fields.Char(string='Metal Name', related='product_id.spec_metal_name_id.name', readonly=True)
    effective_date = fields.Datetime(string='Effective Date', related='order_id.date_order', readonly=True)

    # Order Status Report custom fields
    internal_commit_date = fields.Date(string='Internal Commit Date')
    delivery_date = fields.Date(string='Delivery Date')
    short_close_qty = fields.Float(string='Short Close Qty', default=0.0)
    cond_of_supply = fields.Selection([
        ('rough', 'Rough'),
        ('proof', 'Proof Machined'),
        ('machined', 'Fully Machined')
    ], string='Cond. of Supply', compute='_compute_cond_of_supply', store=True, readonly=False, precompute=True)

    # Related fields from product template
    alternate_name = fields.Char(string='Alternate Name', related='product_id.alternate_name', readonly=True)
    priority = fields.Selection(related='product_id.priority', string='Priority', readonly=True)
    std_pkd_qty = fields.Float(string='Std Pkd Qty', related='product_id.std_pkd_qty', readonly=True)
    casting_weight = fields.Float(string='Casting Weight', related='product_id.spec_invoice_weight', readonly=True)

    # Related fields from sale order
    port_code = fields.Char(string='Port Code', related='order_id.port_code', readonly=True)
    customer_order_date = fields.Date(string='Customer Order Date', related='order_id.customer_order_date', readonly=True)
    customer_order_no = fields.Char(string='Customer Order No.', related='order_id.client_order_ref', readonly=True)
    order_status = fields.Selection(related='order_id.state', string='Order Status', readonly=True)
    order_sr_no = fields.Char(string='Order Sr. No.', related='order_id.order_sr_no', readonly=True)

    # Computed fields for Order Status Report
    line_no = fields.Integer(string='Line No', compute='_compute_line_no')
    pending_qty = fields.Float(string='Pending Qty', compute='_compute_qtys_and_weights', store=True)
    total_order_weight = fields.Float(string='Total Order Weight', compute='_compute_qtys_and_weights', store=True)
    total_dispatch_weight = fields.Float(string='Total Dispatch Weight', compute='_compute_qtys_and_weights', store=True)
    total_pending_weight = fields.Float(string='Total Pending Weight', compute='_compute_qtys_and_weights', store=True)
    total_dispatch_value = fields.Float(string='Total Dispatch Value', compute='_compute_qtys_and_weights', store=True)
    total_pending_value = fields.Float(string='Total Pending Value', compute='_compute_qtys_and_weights', store=True)
    ready_qty = fields.Float(string='Ready Qty', compute='_compute_ready_qty_fields', store=True)
    total_ready_weight = fields.Float(string='Total Ready Weight', compute='_compute_ready_qty_fields', store=True)
    schedule_qty = fields.Float(string='Schedule Qty', default=0.0)
    current_stock = fields.Float(string='Current Stock', related='product_id.qty_available', readonly=True)
    total_weight_status = fields.Float(string='Total Weight', compute='_compute_schedule_report_fields', store=True)
    total_gross_weight = fields.Float(string='Total Gross Weight', compute='_compute_schedule_report_fields', store=True)
    total_available_weight = fields.Float(string='Total Available Weight', compute='_compute_schedule_report_fields', store=True)

    @api.depends('product_id')
    def _compute_machining_rates(self):
        for line in self:
            if line.product_id:
                tmpl = line.product_id.product_tmpl_id
                if tmpl.casting_ok:
                    line.rough_machining_rate = tmpl.rough_machining_rate
                    line.fully_machined_rate = tmpl.fully_machined_rate
                else:
                    line.rough_machining_rate = 0.0
                    line.fully_machined_rate = 0.0
            else:
                line.rough_machining_rate = 0.0
                line.fully_machined_rate = 0.0

    def _compute_line_sequence(self):
        self.env.cr.execute("""
            SELECT sol.id 
            FROM sale_order_line sol
            JOIN product_product pp ON sol.product_id = pp.id
            JOIN product_template pt ON pp.product_tmpl_id = pt.id
            WHERE pt.casting_ok = TRUE
            ORDER BY sol.id DESC
        """)
        ids = [row[0] for row in self.env.cr.fetchall()]
        for rec in self:
            try:
                rec.sr_no = ids.index(rec.id) + 1
            except ValueError:
                rec.sr_no = 0

    @api.depends('product_uom_qty', 'price_unit')
    def _compute_casting_price_pc(self):
        for line in self:
            line.casting_price_pc = (line.product_uom_qty or 0.0) * (line.price_unit or 0.0)

    @api.depends('casting_price_pc', 'machining_rate_pc', 'pf_charges_pc')
    def _compute_total_cost_pc(self):
        for line in self:
            line.total_cost_pc = (
                (line.casting_price_pc or 0.0)
                + (line.machining_rate_pc or 0.0)
                + (line.pf_charges_pc or 0.0)
            )

    @api.depends('order_id.order_line', 'order_id.order_line.sequence', 'order_id.order_line.display_type')
    def _compute_line_no(self):
        for order in self.mapped('order_id'):
            product_lines = order.order_line.filtered(lambda l: not l.display_type).sorted(
                key=lambda l: (
                    l.sequence or 0,
                    l.id.origin if hasattr(l.id, 'origin') and l.id.origin else (l.id if isinstance(l.id, int) else 0),
                )
            )
            for line in order.order_line.filtered('display_type'):
                line.line_no = 0
            for idx, line in enumerate(product_lines, start=1):
                line.line_no = idx
        for line in self.filtered(lambda l: not l.order_id):
            line.line_no = 0

    @api.depends('product_uom_qty', 'discount', 'price_unit', 'tax_ids', 'rough_machining_rate', 'fully_machined_rate')
    def _compute_amount(self):
        super()._compute_amount()

    def _prepare_base_line_for_taxes_computation(self, **kwargs):
        res = super()._prepare_base_line_for_taxes_computation(**kwargs)
        effective_price = (self.price_unit or 0.0) + (self.rough_machining_rate or 0.0) + (self.fully_machined_rate or 0.0)
        res['price_unit'] = effective_price
        return res

    @api.depends('product_uom_qty', 'qty_delivered', 'product_id.spec_invoice_weight', 'price_unit', 'short_close_qty', 'rough_machining_rate', 'fully_machined_rate')
    def _compute_qtys_and_weights(self):
        for line in self:
            w = line.product_id.spec_invoice_weight or 0.0
            effective_price = (line.price_unit or 0.0) + (line.rough_machining_rate or 0.0) + (line.fully_machined_rate or 0.0)
            line.pending_qty = max(0.0, line.product_uom_qty - line.qty_delivered - line.short_close_qty)
            line.total_order_weight = line.product_uom_qty * w
            line.total_dispatch_weight = line.qty_delivered * w
            line.total_pending_weight = line.pending_qty * w
            line.total_dispatch_value = line.qty_delivered * effective_price
            line.total_pending_value = line.pending_qty * effective_price

    @api.depends('pending_qty', 'product_id.qty_available', 'casting_weight')
    def _compute_ready_qty_fields(self):
        for line in self:
            if line.product_id:
                qty_avail = line.product_id.qty_available or 0.0
                line.ready_qty = min(line.pending_qty, qty_avail)
                line.total_ready_weight = line.ready_qty * (line.casting_weight or 0.0)
            else:
                 line.ready_qty = 0.0
                 line.total_ready_weight = 0.0

    @api.depends('product_uom_qty', 'product_id.qty_available', 'casting_weight', 'product_id.spec_gross_weight')
    def _compute_schedule_report_fields(self):
        for line in self:
            w = line.casting_weight or 0.0
            g_w = line.product_id.spec_gross_weight or 0.0
            stock = line.product_id.qty_available or 0.0
            line.total_weight_status = line.product_uom_qty * w
            line.total_gross_weight = line.product_uom_qty * g_w
            line.total_available_weight = stock * w

    @api.depends('product_id')
    def _compute_cond_of_supply(self):
        for line in self:
            if line.product_id:
                line.cond_of_supply = line.product_id.cond_of_supply
            else:
                line.cond_of_supply = False

