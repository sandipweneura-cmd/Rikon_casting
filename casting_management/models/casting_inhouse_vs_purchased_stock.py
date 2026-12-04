# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingInhouseVsPurchasedStock(models.Model):
    _name = 'casting.inhouse.vs.purchased.stock'
    _description = 'Inhouse Vs Purchased Casting Stock'
    _auto = False
    _order = 'stock_type, heat_no'

    heat_no = fields.Char(string='Heat No.', readonly=True)
    heat_code = fields.Char(string='Heat Code', readonly=True)
    stock = fields.Float(string='Stock', readonly=True)
    stock_type = fields.Selection(
        selection=[('inhouse', 'Production Stock'), ('purchased', 'Purchase Stock')],
        string='Stock Type',
        readonly=True,
    )

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_inhouse_vs_purchased_stock;
            CREATE OR REPLACE VIEW casting_inhouse_vs_purchased_stock AS (
                WITH inhouse AS (
                    SELECT
                        sl.name                         AS heat_no,
                        pt.default_code                 AS heat_code,
                        SUM(COALESCE(sq.quantity, 0.0)) AS stock,
                        'inhouse'::varchar              AS stock_type
                    FROM stock_quant sq
                    JOIN stock_lot        sl  ON sq.lot_id          = sl.id
                    JOIN product_product  pp  ON sq.product_id      = pp.id
                    JOIN product_template pt  ON pp.product_tmpl_id = pt.id
                    JOIN stock_location   loc ON sq.location_id     = loc.id
                    WHERE loc.usage = 'internal'
                      AND sq.quantity > 0
                      AND EXISTS (
                            SELECT 1 FROM casting_melting_entry cme
                            WHERE cme.name = sl.name
                               OR cme.heat_no = sl.name
                      )
                    GROUP BY sl.name, pt.default_code
                ),
                purchased AS (
                    SELECT
                        sl.name                         AS heat_no,
                        pt.default_code                 AS heat_code,
                        SUM(COALESCE(sq.quantity, 0.0)) AS stock,
                        'purchased'::varchar            AS stock_type
                    FROM stock_quant sq
                    JOIN stock_lot        sl  ON sq.lot_id          = sl.id
                    JOIN product_product  pp  ON sq.product_id      = pp.id
                    JOIN product_template pt  ON pp.product_tmpl_id = pt.id
                    JOIN stock_location   loc ON sq.location_id     = loc.id
                    WHERE loc.usage = 'internal'
                      AND sq.quantity > 0
                      AND NOT EXISTS (
                            SELECT 1 FROM casting_melting_entry cme
                            WHERE cme.name = sl.name
                               OR cme.heat_no = sl.name
                      )
                    GROUP BY sl.name, pt.default_code
                ),
                combined AS (
                    SELECT heat_no, heat_code, stock, stock_type FROM inhouse
                    UNION ALL
                    SELECT heat_no, heat_code, stock, stock_type FROM purchased
                )
                SELECT
                    ROW_NUMBER() OVER (ORDER BY stock_type, heat_no) AS id,
                    heat_no,
                    heat_code,
                    stock,
                    stock_type
                FROM combined
            );
        """)

