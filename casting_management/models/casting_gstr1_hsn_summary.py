# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingGstr1HsnSummary(models.Model):
    _name = 'casting.gstr1.hsn.summary'
    _description = 'GSTR-1 HSN/SAC Summary'
    _auto = False
    _order = 'hsn, rate'

    sr_no = fields.Integer(string='Sr No', readonly=True)
    hsn = fields.Char(string='HSN', readonly=True)
    description = fields.Char(string='Description', readonly=True)
    uqc = fields.Char(string='UQC', readonly=True)
    total_quantity = fields.Float(string='Total Quantity', readonly=True, digits=(16, 2))
    total_value = fields.Float(string='Total Value', readonly=True, digits=(16, 2))
    rate = fields.Float(string='Rate', readonly=True, digits=(16, 2))
    taxable_value = fields.Float(string='Taxable Value', readonly=True, digits=(16, 2))
    igst = fields.Float(string='IGST', readonly=True, digits=(16, 2))
    cgst = fields.Float(string='CGST', readonly=True, digits=(16, 2))
    sgst = fields.Float(string='SGST', readonly=True, digits=(16, 2))

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_gstr1_hsn_summary;
            CREATE OR REPLACE VIEW casting_gstr1_hsn_summary AS (
                SELECT
                    ROW_NUMBER() OVER (ORDER BY hsn, rate, uqc) AS id,
                    ROW_NUMBER() OVER (ORDER BY hsn, rate, uqc) AS sr_no,
                    hsn,
                    MIN(description) AS description,
                    uqc,
                    SUM(quantity) AS total_quantity,
                    SUM(taxable_value + igst + cgst + sgst) AS total_value,
                    rate,
                    SUM(taxable_value) AS taxable_value,
                    SUM(igst) AS igst,
                    SUM(cgst) AS cgst,
                    SUM(sgst) AS sgst
                FROM (
                    SELECT
                        COALESCE(aml.l10n_in_hsn_code, pt.l10n_in_hsn_code, '') AS hsn,
                        COALESCE(aml.name, pt.name->>'en_US') AS description,
                        COALESCE(uom.l10n_in_code, uom.name->>'en_US', 'OTH-OTHERS') AS uqc,
                        COALESCE(aml.quantity, 0.0) AS quantity,
                        COALESCE(aml.price_subtotal, 0.0) AS taxable_value,
                        COALESCE(rates.igst_rate, 0.0) + COALESCE(rates.cgst_rate, 0.0) + COALESCE(rates.sgst_rate, 0.0) AS rate,
                        COALESCE(aml.price_subtotal, 0.0) * (COALESCE(rates.igst_rate, 0.0) / 100.0) AS igst,
                        COALESCE(aml.price_subtotal, 0.0) * (COALESCE(rates.cgst_rate, 0.0) / 100.0) AS cgst,
                        COALESCE(aml.price_subtotal, 0.0) * (COALESCE(rates.sgst_rate, 0.0) / 100.0) AS sgst
                    FROM account_move_line aml
                    JOIN account_move am ON aml.move_id = am.id
                    LEFT JOIN product_product pp ON aml.product_id = pp.id
                    LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
                    LEFT JOIN uom_uom uom ON aml.product_uom_id = uom.id
                    LEFT JOIN (
                        SELECT
                            rel.account_move_line_id AS aml_id,
                            SUM(CASE WHEN t.name->>'en_US' ILIKE '%IGST%' THEN t.amount ELSE 0.0 END) AS igst_rate,
                            SUM(CASE WHEN t.name->>'en_US' ILIKE '%CGST%' THEN t.amount ELSE 0.0 END) AS cgst_rate,
                            SUM(CASE WHEN t.name->>'en_US' ILIKE '%SGST%' THEN t.amount ELSE 0.0 END) AS sgst_rate
                        FROM account_move_line_account_tax_rel rel
                        JOIN account_tax t ON rel.account_tax_id = t.id
                        GROUP BY rel.account_move_line_id
                    ) rates ON aml.id = rates.aml_id
                    WHERE am.move_type = 'out_invoice'
                      AND am.state = 'posted'
                      AND aml.display_type = 'product'
                ) line_taxes
                GROUP BY hsn, rate, uqc
            );
        """)
