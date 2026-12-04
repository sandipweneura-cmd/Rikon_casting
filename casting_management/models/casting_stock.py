# -*- coding: utf-8 -*-
from odoo import fields, models, api

class StockPicking(models.Model):
    _inherit = 'stock.picking'

    internal_commit_date = fields.Date(string='Internal Commit Date')
    sales_against_form = fields.Char(string='Sales Against Form')
    document_through = fields.Char(string='Document Through')
    freight = fields.Char(string='Freight')
    freight_amount = fields.Float(string='Freight Amount')
    goods_dispatch_from = fields.Char(string='Goods Dispatch From')
    goods_dispatch_to = fields.Char(string='Goods Dispatch To')
    motor_registration_no = fields.Char(string='Motor Registration No')
    lr_no_rr_no = fields.Char(string='L.R. No. / R.R. No.')
    packaging_details = fields.Char(string='Packaging Details')
    mode_of_transport = fields.Char(string='Mode of Transport')


class StockMove(models.Model):
    _inherit = 'stock.move'

    sr_no = fields.Integer(string='Sr. No.', compute='_compute_move_sequence')
    order_no = fields.Char(string='Order No', related='picking_id.sale_id.name', readonly=True)
    customer_name = fields.Char(string='Customer Name', related='picking_id.partner_id.name', readonly=True)
    order_date = fields.Datetime(string='Order Date', related='picking_id.sale_id.date_order', readonly=True)
    invoice_no = fields.Char(string='Invoice No', compute='_compute_invoice_no')
    dispatch_date = fields.Datetime(string='Dispatch Date', related='picking_id.date_done', readonly=True)
    casting_code = fields.Char(string='Casting Code', compute='_compute_casting_code', store=True, readonly=False, precompute=True)

    @api.depends('product_id', 'product_id.default_code', 'product_id.product_tmpl_id.default_code', 'product_id.display_name')
    def _compute_casting_code(self):
        import re
        for move in self:
            code = False
            if move.product_id:
                prod = move.product_id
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
            move.casting_code = code or ''
    casting_name = fields.Char(string='Casting Name', related='product_id.name', readonly=True)
    order_qty = fields.Float(string='Order Qty', related='sale_line_id.product_uom_qty', readonly=True)
    dispatch_qty = fields.Float(string='Dispatch Qty', related='quantity', readonly=True)
    total_value_inr = fields.Float(string='Total Value (INR)', compute='_compute_total_value_inr')
    delay = fields.Integer(string='Delay', compute='_compute_delay')
    internal_delay_days = fields.Integer(string='Internal Delay Days', compute='_compute_internal_delay_days')
    metal_name = fields.Char(string='Metal Name', related='product_id.spec_metal_name_id.name', readonly=True)
    delivery_date = fields.Datetime(string='Delivery Date', related='picking_id.date_done', readonly=True)

    # Picking related fields
    internal_commit_date = fields.Date(string='Internal Commit Date', related='picking_id.internal_commit_date', readonly=True)
    sales_against_form = fields.Char(string='Sales Against Form', related='picking_id.sales_against_form', readonly=True)
    document_through = fields.Char(string='Document Through', related='picking_id.document_through', readonly=True)
    freight = fields.Char(string='Freight', related='picking_id.freight', readonly=True)
    freight_amount = fields.Float(string='Freight Amount', related='picking_id.freight_amount', readonly=True)
    goods_dispatch_from = fields.Char(string='Goods Dispatch From', related='picking_id.goods_dispatch_from', readonly=True)
    goods_dispatch_to = fields.Char(string='Goods Dispatch To', related='picking_id.goods_dispatch_to', readonly=True)
    motor_registration_no = fields.Char(string='Motor Registration No', related='picking_id.motor_registration_no', readonly=True)
    lr_no_rr_no = fields.Char(string='L.R. No. / R.R. No.', related='picking_id.lr_no_rr_no', readonly=True)
    packaging_details = fields.Char(string='Packaging Details', related='picking_id.packaging_details', readonly=True)
    mode_of_transport = fields.Char(string='Mode of Transport', related='picking_id.mode_of_transport', readonly=True)
    customer_order_no = fields.Char(string='Customer Order No', related='picking_id.sale_id.client_order_ref', readonly=True)
    current_stock = fields.Float(string='Current Stock', related='product_id.qty_available', readonly=True)
    per_pc_weight = fields.Float(string='Per pc weight', related='product_id.spec_invoice_weight', readonly=True)
    total_weight = fields.Float(string='Total Weight', compute='_compute_delivery_weights', store=True)
    total_gross_weight = fields.Float(string='Total Gross Weight', compute='_compute_delivery_weights', store=True)
    total_available_weight = fields.Float(string='Total Available Weight', compute='_compute_delivery_weights', store=True)
    total_value_cutoff = fields.Float(string='Total Value (cut off)', compute='_compute_delivery_weights', store=True)
    pending_qty_status = fields.Float(string='Pending Qty', compute='_compute_delivery_weights', store=True)
    scheduled_delivery_date = fields.Datetime(string='Scheduled Delivery Date', related='picking_id.scheduled_date', readonly=True)

    @api.depends('picking_id.sale_id.invoice_ids')
    def _compute_invoice_no(self):
        for move in self:
            invoices = move.picking_id.sale_id.invoice_ids.filtered(lambda inv: inv.state == 'posted')
            move.invoice_no = ", ".join(invoices.mapped('name')) if invoices else ""

    @api.depends('quantity', 'sale_line_id.price_unit')
    def _compute_total_value_inr(self):
        for move in self:
            move.total_value_inr = move.quantity * (move.sale_line_id.price_unit or 0.0)

    @api.depends('picking_id.date_done', 'picking_id.scheduled_date')
    def _compute_delay(self):
        for move in self:
            if move.picking_id.date_done and move.picking_id.scheduled_date:
                done_date = fields.Date.to_date(move.picking_id.date_done)
                sched_date = fields.Date.to_date(move.picking_id.scheduled_date)
                move.delay = max(0, (done_date - sched_date).days)
            else:
                move.delay = 0

    @api.depends('picking_id.date_done', 'picking_id.internal_commit_date')
    def _compute_internal_delay_days(self):
        for move in self:
            if move.picking_id.date_done and move.picking_id.internal_commit_date:
                done_date = fields.Date.to_date(move.picking_id.date_done)
                commit_date = fields.Date.to_date(move.picking_id.internal_commit_date)
                move.internal_delay_days = max(0, (done_date - commit_date).days)
            else:
                move.internal_delay_days = 0

    def _compute_move_sequence(self):
        self.env.cr.execute("""
            SELECT sm.id 
            FROM stock_move sm
            JOIN product_product pp ON sm.product_id = pp.id
            JOIN product_template pt ON pp.product_tmpl_id = pt.id
            JOIN stock_picking sp ON sm.picking_id = sp.id
            JOIN stock_picking_type spt ON sp.picking_type_id = spt.id
            WHERE spt.code = 'outgoing' AND pt.casting_ok = TRUE
            ORDER BY sm.id DESC
        """)
        ids = [row[0] for row in self.env.cr.fetchall()]
        for rec in self:
            try:
                rec.sr_no = ids.index(rec.id) + 1
            except ValueError:
                rec.sr_no = 0

    @api.depends('product_uom_qty', 'quantity', 'product_id.qty_available', 'product_id.spec_invoice_weight', 'product_id.spec_gross_weight', 'sale_line_id.price_unit')
    def _compute_delivery_weights(self):
        for move in self:
            w = move.product_id.spec_invoice_weight or 0.0
            g_w = move.product_id.spec_gross_weight or 0.0
            stock = move.product_id.qty_available or 0.0
            move.pending_qty_status = max(0.0, move.product_uom_qty - move.quantity)
            move.total_weight = move.product_uom_qty * w
            move.total_gross_weight = move.product_uom_qty * g_w
            move.total_available_weight = stock * w
            move.total_value_cutoff = move.product_uom_qty * (move.sale_line_id.price_unit or 0.0)
