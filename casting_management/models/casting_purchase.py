# -*- coding: utf-8 -*-
from odoo import fields, models, api

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    po_type = fields.Selection([
        ('purchase', 'Purchase Order'),
        ('pattern', 'Pattern PO'),
        ('jobwork', 'Jobwork PO'),
        ('service', 'Service PO')
    ], string='PO Type', default='purchase')

    # Other Detail fields
    packaging_instruction = fields.Text(string='Packaging Instruction')
    forwarding_instruction = fields.Text(string='Forwarding Instruction')
    delivery_instruction = fields.Text(string='Delivery Instruction')
    mode_of_dispatch = fields.Selection([
        ('by_road', 'By Road'),
        ('by_rail', 'By Rail'),
        ('by_air', 'By Air'),
        ('by_courier', 'By Courier')
    ], string='Mode of Dispatch', default='by_road')
    freight_pay_type = fields.Selection([
        ('paid', 'Paid'),
        ('to_pay', 'To Pay')
    ], string='Freight Payment', default='paid')
    insurance_instruction = fields.Text(string='Insurance')
    inspection_instruction = fields.Text(string='Inspection')
    payment_terms_detail = fields.Text(string='Payment Terms Details')
    remarks_po = fields.Text(string='Remarks')

    # Tax Calculation fields
    tax_template = fields.Selection([
        ('default', 'DEFAULT TEMPLATE'),
    ], string='Tax Template', default='default')
    amount_tax_reverse_charge = fields.Boolean(string='Amount of Tax Subject to Reverse Charge')
    is_sez = fields.Boolean(string='SEZ')

    hundi_discount = fields.Float(string='Hundi: Discount')
    pf_charges = fields.Float(string='P/F')
    freight_charges = fields.Float(string='FREIGHT')

    input_sgst_rate = fields.Float(string='INPUT SGST %')
    input_sgst_amount = fields.Float(string='INPUT SGST Amount', compute='_amount_all', store=True)

    input_cgst_rate = fields.Float(string='INPUT CGST %')
    input_cgst_amount = fields.Float(string='INPUT CGST Amount', compute='_amount_all', store=True)

    input_igst_rate = fields.Float(string='INPUT IGST %')
    input_igst_amount = fields.Float(string='INPUT IGST Amount', compute='_amount_all', store=True)

    sgst_on_apc = fields.Float(string='SGST ON APC')
    cgst_on_apc = fields.Float(string='CGST ON APC')
    igst_on_apc = fields.Float(string='IGST ON APC')
    additional_duty = fields.Float(string='ADD. DUTY')
    tcs_charges = fields.Float(string='TCS')
    tds_charges = fields.Float(string='TDS')
    rounded_value = fields.Float(string='Rounded Value')

    @api.depends('order_line.price_total', 'hundi_discount', 'pf_charges', 'freight_charges',
                 'input_sgst_rate', 'input_cgst_rate', 'input_igst_rate', 'sgst_on_apc',
                 'cgst_on_apc', 'igst_on_apc', 'additional_duty', 'tcs_charges',
                 'tds_charges', 'rounded_value')
    def _amount_all(self):
        super(PurchaseOrder, self)._amount_all()
        for order in self:
            sgst_amt = (order.amount_untaxed * order.input_sgst_rate) / 100.0
            cgst_amt = (order.amount_untaxed * order.input_cgst_rate) / 100.0
            igst_amt = (order.amount_untaxed * order.input_igst_rate) / 100.0

            order.input_sgst_amount = sgst_amt
            order.input_cgst_amount = cgst_amt
            order.input_igst_amount = igst_amt

            order.amount_total = (
                order.amount_untaxed
                - order.hundi_discount
                + order.pf_charges
                + order.freight_charges
                + sgst_amt
                + cgst_amt
                + igst_amt
                + order.sgst_on_apc
                + order.cgst_on_apc
                + order.igst_on_apc
                + order.additional_duty
                + order.tcs_charges
                + order.tds_charges
                + order.rounded_value
            )

    @api.depends('order_line.price_total', 'hundi_discount', 'pf_charges', 'freight_charges',
                 'input_sgst_rate', 'input_cgst_rate', 'input_igst_rate', 'sgst_on_apc',
                 'cgst_on_apc', 'igst_on_apc', 'additional_duty', 'tcs_charges',
                 'tds_charges', 'rounded_value')
    def _compute_tax_totals(self):
        super(PurchaseOrder, self)._compute_tax_totals()
        for order in self:
            if order.tax_totals:
                import copy
                totals = copy.deepcopy(order.tax_totals)

                sgst_amt = (order.amount_untaxed * order.input_sgst_rate) / 100.0
                cgst_amt = (order.amount_untaxed * order.input_cgst_rate) / 100.0
                igst_amt = (order.amount_untaxed * order.input_igst_rate) / 100.0

                custom_total = (
                    order.amount_untaxed
                    - order.hundi_discount
                    + order.pf_charges
                    + order.freight_charges
                    + sgst_amt
                    + cgst_amt
                    + igst_amt
                    + order.sgst_on_apc
                    + order.cgst_on_apc
                    + order.igst_on_apc
                    + order.additional_duty
                    + order.tcs_charges
                    + order.tds_charges
                    + order.rounded_value
                )

                totals['total_amount_currency'] = custom_total
                totals['total_amount'] = custom_total
                order.tax_totals = totals



class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    discount = fields.Float(string='Discount (%)')
    tolerance_type = fields.Selection([
        ('plus_minus', '+/-'),
        ('plus', '+'),
        ('minus', '-')
    ], string='Tolerance Type')
    tolerance_value = fields.Float(string='Tolerance Value')
    tolerance_unit = fields.Selection([
        ('nos', 'Nos'),
        ('percent', '%')
    ], string='Tolerance Unit')
    tc_require = fields.Boolean(string='TC Require')
    sp_requirement = fields.Boolean(string='Special Requirement')
    min_order_qty = fields.Float(string='Min Order Qty', related='product_id.min_order_qty', readonly=True)
    casting_ok = fields.Boolean(string='Is Casting', related='product_id.casting_ok', readonly=True)
    pattern_ok = fields.Boolean(string='Is Pattern', related='product_id.pattern_ok', readonly=True)

    drawing_no = fields.Char(string='Drawing No')
    metal_grade_id = fields.Many2one('casting.metal.grade', string='Metal Grade')
    cond_of_supply = fields.Selection([
        ('rough', 'Rough'),
        ('proof', 'Proof Machined'),
        ('machined', 'Fully Machined')
    ], string='Cond. of Supply')
    casting_weight = fields.Float(string='Casting wt/pc (KG)')
    total_weight = fields.Float(string='Total Weight', compute='_compute_total_weight', store=True)

    # Jobwork Order Line fields
    process_id = fields.Many2one('casting.production.process', string='Process Name')
    return_as_product_id = fields.Many2one('product.product', string='Return As')
    insp_required = fields.Boolean(string='Insp. Required')
    product_code = fields.Char(string='Product Code', related='product_id.default_code', readonly=True)

    # Service PO Line fields
    service_item_type = fields.Selection([
        ('production', 'Production'),
        ('maintenance', 'Maintenance'),
        ('general', 'General'),
        ('other', 'Other')
    ], string='Item Type', default='production')
    hsn_code = fields.Char(string='HSN Code')
    is_service = fields.Boolean(string='Is Service', compute='_compute_is_service', store=True)

    @api.depends('product_id')
    def _compute_is_service(self):
        for line in self:
            line.is_service = line.product_id.type == 'service' if line.product_id else False

    # Pattern Order Line fields
    pattern_type = fields.Selection([
        ('repairing', 'For Repairing'),
        ('new', 'New Pattern')
    ], string='Pattern Type', default='repairing')
    pattern_to_be_mounted = fields.Boolean(string='Pattern To Be Mounted?')
    pattern_core_ids = fields.One2many('purchase.order.pattern.core', 'order_line_id', string='Core Details')

    @api.depends('product_qty', 'casting_weight')
    def _compute_total_weight(self):
        for line in self:
            line.total_weight = line.product_qty * line.casting_weight

    @api.onchange('product_id')
    def _onchange_product_id_casting_fields(self):
        for line in self:
            if line.product_id:
                line.drawing_no = line.product_id.spec_casting_drawing
                line.metal_grade_id = line.product_id.spec_metal_name_id
                line.cond_of_supply = line.product_id.cond_of_supply
                line.casting_weight = line.product_id.spec_invoice_weight
                if hasattr(line.product_id, 'l10n_in_hsn_code') and line.product_id.l10n_in_hsn_code:
                    line.hsn_code = line.product_id.l10n_in_hsn_code


class PurchaseOrderPatternCore(models.Model):
    _name = 'purchase.order.pattern.core'
    _description = 'Purchase Order Pattern Core Details'
    _rec_name = 'core_box_name'

    order_line_id = fields.Many2one('purchase.order.line', string='Purchase Order Line', ondelete='cascade')
    core_box_name = fields.Char(string='CoreBox Name', required=True)
    qty = fields.Float(string='Qty', default=1.0)
    price_unit = fields.Float(string='Purchase Rate')
    uom_id = fields.Many2one('uom.uom', string='UOM')
    date_planned = fields.Date(string='Delivery Date')
    amount = fields.Float(string='Amount', compute='_compute_amount', store=True)
    igst_rate = fields.Float(string='IGST Rate')
    cgst_rate = fields.Float(string='CGST Rate')
    sgst_rate = fields.Float(string='SGST Rate')

    @api.depends('qty', 'price_unit')
    def _compute_amount(self):
        for line in self:
            line.amount = line.qty * line.price_unit
