# -*- coding: utf-8 -*-
from odoo import fields, models

class CastingRawMaterialRateHistory(models.Model):
    _name = 'casting.raw.material.rate.history'
    _description = 'Raw Material Rate History'
    _auto = False
    _order = 'effective_date desc, id'

    sr_no = fields.Integer(string='Sr. No.', readonly=True)
    partner_id = fields.Many2one('res.partner', string='Supplier Name', readonly=True)
    product_tmpl_id = fields.Many2one('product.template', string='Item Name', readonly=True)
    item_code = fields.Char(string='Item Code', readonly=True)
    rate = fields.Float(string='Rate', readonly=True)
    discount = fields.Float(string='Discount (%)', readonly=True)
    effective_date = fields.Date(string='Effective Date', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_raw_material_rate_history;
            CREATE OR REPLACE VIEW casting_raw_material_rate_history AS (
                SELECT
                    psi.id AS id,
                    ROW_NUMBER() OVER (ORDER BY COALESCE(psi.date_start, CAST(psi.create_date AS DATE)) DESC, psi.id) AS sr_no,
                    psi.partner_id AS partner_id,
                    psi.product_tmpl_id AS product_tmpl_id,
                    COALESCE(pt.code, pt.default_code) AS item_code,
                    psi.price AS rate,
                    0.0 AS discount,
                    COALESCE(psi.date_start, CAST(psi.create_date AS DATE)) AS effective_date
                FROM product_supplierinfo psi
                JOIN product_template pt ON psi.product_tmpl_id = pt.id
            );
        """)
