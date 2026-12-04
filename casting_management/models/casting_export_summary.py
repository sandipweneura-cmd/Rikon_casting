# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingExportSummary(models.Model):
    _name = 'casting.export.summary'
    _description = 'Export Summary Report'
    _auto = False
    _order = 'export_date desc, id desc'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    invoice_no = fields.Char(string='Invoice No', readonly=True)
    customer_name = fields.Char(string='Customer Name', readonly=True)
    year = fields.Integer(string='Year', readonly=True)
    export_date = fields.Date(string='Export Date', readonly=True)
    currency_amount = fields.Float(string='Currency Amount', readonly=True, digits=(16, 2))
    ex_rate = fields.Float(string='Ex. Rate', readonly=True, digits=(12, 4))
    export_no = fields.Char(string='Export No', readonly=True)
    dispatch_date = fields.Date(string='Dispatch Date', readonly=True)
    qty = fields.Float(string='Qty', readonly=True, digits=(16, 2))
    igst = fields.Float(string='IGST', readonly=True, digits=(16, 2))
    total_amount = fields.Float(string='Total Amount', readonly=True, digits=(16, 2))
    sales_against_form_export = fields.Char(string='Sales Against Form Export', readonly=True)
    country_of_final_destination = fields.Char(string='Country of Final Destination', readonly=True)
    container_no = fields.Char(string='Container No', readonly=True)
    seal_no = fields.Char(string='Seal No', readonly=True)
    net_weight = fields.Float(string='Net Weight', readonly=True, digits=(16, 3))
    gross_weight = fields.Float(string='Gross Weight', readonly=True, digits=(16, 3))
    drawback_duty_per = fields.Float(string='Drawback Duty Per', readonly=True, digits=(16, 2))
    drawback_duty_amount = fields.Float(string='Drawback Duty Amount', readonly=True, digits=(16, 2))
    port_of_loading = fields.Char(string='Port Of Loading', readonly=True)
    self_seal_no = fields.Char(string='Self Seal No', readonly=True)
    size = fields.Char(string='Size', readonly=True)
    place_of_pre_carriage = fields.Char(string='Place Of Pre Carriage', readonly=True)
    waybill_no = fields.Char(string='WAY BILL NO.', readonly=True)
    bank_details = fields.Text(string='BANK DETAILS', readonly=True)
    bank_routing_details = fields.Text(string='BANK ROUTING DETAILS', readonly=True)
    port_of_discharge = fields.Char(string='Port of Discharge', readonly=True)
    inco_terms = fields.Char(string='Inco Terms', readonly=True)

    def init(self):
        # Dynamic check for newly added columns on account_move
        self.env.cr.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name='account_move' AND column_name IN (
                'ex_rate', 'sales_against_form_export', 'country_of_final_destination',
                'container_no', 'seal_no', 'net_weight', 'gross_weight',
                'drawback_duty_per', 'drawback_duty_amount', 'self_seal_no',
                'container_size', 'place_of_pre_carriage', 'waybill_no',
                'bank_details_custom', 'bank_routing_details_custom', 'port_of_discharge'
            );
        """)
        existing_cols = {row[0] for row in self.env.cr.fetchall()}

        ex_rate_s = "am.ex_rate" if "ex_rate" in existing_cols else "0.0"
        sales_against_s = "am.sales_against_form_export" if "sales_against_form_export" in existing_cols else "NULL::varchar"
        dest_country_s = "am.country_of_final_destination" if "country_of_final_destination" in existing_cols else "NULL::integer"
        container_no_s = "am.container_no" if "container_no" in existing_cols else "NULL::varchar"
        seal_no_s = "am.seal_no" if "seal_no" in existing_cols else "NULL::varchar"
        net_weight_s = "am.net_weight" if "net_weight" in existing_cols else "0.0"
        gross_weight_s = "am.gross_weight" if "gross_weight" in existing_cols else "0.0"
        drawback_per_s = "am.drawback_duty_per" if "drawback_duty_per" in existing_cols else "0.0"
        drawback_amt_s = "am.drawback_duty_amount" if "drawback_duty_amount" in existing_cols else "0.0"
        self_seal_s = "am.self_seal_no" if "self_seal_no" in existing_cols else "NULL::varchar"
        size_s = "am.container_size" if "container_size" in existing_cols else "NULL::varchar"
        pre_carriage_s = "am.place_of_pre_carriage" if "place_of_pre_carriage" in existing_cols else "NULL::varchar"
        waybill_s = "am.waybill_no" if "waybill_no" in existing_cols else "NULL::varchar"
        bank_details_s = "am.bank_details_custom" if "bank_details_custom" in existing_cols else "NULL::text"
        bank_routing_s = "am.bank_routing_details_custom" if "bank_routing_details_custom" in existing_cols else "NULL::text"
        discharge_s = "am.port_of_discharge" if "port_of_discharge" in existing_cols else "NULL::varchar"

        self.env.cr.execute(f"""
            DROP VIEW IF EXISTS casting_export_summary;
            CREATE OR REPLACE VIEW casting_export_summary AS (
                SELECT
                    am.id AS id,
                    ROW_NUMBER() OVER (ORDER BY am.invoice_date DESC, am.id) AS sr_no,
                    am.name AS invoice_no,
                    rp.name AS customer_name,
                    EXTRACT(YEAR FROM am.invoice_date)::integer AS year,
                    COALESCE(am.l10n_in_shipping_bill_date, am.invoice_date) AS export_date,
                    am.amount_total AS currency_amount,
                    {ex_rate_s} AS ex_rate,
                    am.l10n_in_shipping_bill_number AS export_no,
                    COALESCE(
                        (
                            SELECT CAST(sp.date_done AS DATE)
                            FROM stock_picking sp
                            JOIN stock_picking_type spt ON sp.picking_type_id = spt.id
                            WHERE sp.sale_id = so.id
                              AND sp.state = 'done'
                              AND spt.code = 'outgoing'
                            ORDER BY sp.date_done DESC
                            LIMIT 1
                        ),
                        am.invoice_date
                    ) AS dispatch_date,
                    (
                        SELECT SUM(aml.quantity)
                        FROM account_move_line aml
                        WHERE aml.move_id = am.id
                          AND aml.display_type = 'product'
                    ) AS qty,
                    COALESCE(
                        (
                            SELECT SUM(aml_tax.credit - aml_tax.debit)
                            FROM account_move_line aml_tax
                            JOIN account_tax tax ON aml_tax.tax_line_id = tax.id
                            WHERE aml_tax.move_id = am.id
                              AND tax.name->>'en_US' ILIKE '%IGST%'
                        ),
                        0.0
                    ) AS igst,
                    am.amount_total_signed AS total_amount,
                    {sales_against_s} AS sales_against_form_export,
                    dest_country.name->>'en_US' AS country_of_final_destination,
                    {container_no_s} AS container_no,
                    {seal_no_s} AS seal_no,
                    {net_weight_s} AS net_weight,
                    {gross_weight_s} AS gross_weight,
                    {drawback_per_s} AS drawback_duty_per,
                    {drawback_amt_s} AS drawback_duty_amount,
                    COALESCE(pc.name, pc.code) AS port_of_loading,
                    {self_seal_s} AS self_seal_no,
                    {size_s} AS size,
                    {pre_carriage_s} AS place_of_pre_carriage,
                    {waybill_s} AS waybill_no,
                    {bank_details_s} AS bank_details,
                    {bank_routing_s} AS bank_routing_details,
                    {discharge_s} AS port_of_discharge,
                    incoterm.code AS inco_terms
                FROM account_move am
                LEFT JOIN res_partner rp ON am.partner_id = rp.id
                LEFT JOIN res_country dest_country ON {dest_country_s} = dest_country.id
                LEFT JOIN l10n_in_port_code pc ON am.l10n_in_shipping_port_code_id = pc.id
                LEFT JOIN account_incoterms incoterm ON am.invoice_incoterm_id = incoterm.id
                LEFT JOIN (
                    SELECT DISTINCT aml.move_id, sol.order_id
                    FROM sale_order_line_invoice_rel rel
                    JOIN sale_order_line sol ON rel.order_line_id = sol.id
                    JOIN account_move_line aml ON rel.invoice_line_id = aml.id
                ) so_link ON am.id = so_link.move_id
                LEFT JOIN sale_order so ON so_link.order_id = so.id
                WHERE am.move_type = 'out_invoice'
            );
        """)
