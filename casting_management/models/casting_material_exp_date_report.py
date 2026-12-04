# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingMaterialExpDateReport(models.Model):
    _name = 'casting.material.exp.date.report'
    _description = 'Material With Expiry Date Report'
    _auto = False
    _order = 'expiry_date, item_name'

    sr_no             = fields.Char(string='Sr No',                  readonly=True)
    batch_no          = fields.Char(string='Batch No',               readonly=True)
    product_tmpl_id   = fields.Many2one('product.template',          string='Item Name',              readonly=True)
    item_name         = fields.Char(string='Item Name',              readonly=True)
    item_code         = fields.Char(string='Item Code',              readonly=True)
    grn_no            = fields.Char(string='GRN No',                 readonly=True)
    grn_date          = fields.Datetime(string='GRN Date',           readonly=True)
    mfg_date          = fields.Date(string='Mfg Date',               readonly=True)
    bal_qty           = fields.Float(string='Bal. Qty',              readonly=True, digits=(16, 3))
    uom_id            = fields.Many2one('uom.uom',                   string='UOM',                    readonly=True)
    shelf_life_days   = fields.Integer(string='Shelf Life (In Days)', readonly=True)
    expiry_date       = fields.Datetime(string='Expiry Date',        readonly=True)
    days_until_expiry = fields.Integer(string='No of Days Until Expiry', readonly=True)

    def init(self):
        # Check if expiration_date column exists in stock_lot table
        self.env.cr.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='stock_lot' AND column_name='expiration_date';
        """)
        expiration_date_col = 'sl.expiration_date' if self.env.cr.fetchone() else 'NULL::timestamp'

        # Check if use_date column exists in stock_lot table
        self.env.cr.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='stock_lot' AND column_name='use_date';
        """)
        use_date_col = 'sl.use_date' if self.env.cr.fetchone() else 'NULL::timestamp'

        self.env.cr.execute(f"""
            DROP VIEW IF EXISTS casting_material_exp_date_report;
            CREATE OR REPLACE VIEW casting_material_exp_date_report AS (
                WITH grn_info AS (
                    -- First receipt per lot (earliest GRN)
                    SELECT DISTINCT ON (sml.lot_id)
                        sml.lot_id,
                        sp.name         AS grn_no,
                        sp.date_done    AS grn_date
                    FROM stock_move_line sml
                    JOIN stock_picking      sp  ON sml.picking_id   = sp.id
                    JOIN stock_picking_type spt ON sp.picking_type_id = spt.id
                    WHERE sml.state = 'done'
                      AND spt.code  = 'incoming'
                    ORDER BY sml.lot_id, sp.date_done
                ),
                stock_info AS (
                    SELECT
                        sq.lot_id,
                        SUM(COALESCE(sq.quantity, 0.0)) AS qty
                    FROM stock_quant sq
                    JOIN stock_location loc ON sq.location_id = loc.id
                    WHERE loc.usage = 'internal'
                    GROUP BY sq.lot_id
                )
                SELECT
                    sl.id                                                       AS id,
                    ROW_NUMBER() OVER (
                        ORDER BY {expiration_date_col}, pt.name->>'en_US'
                    )::TEXT                                                     AS sr_no,
                    sl.name                                                     AS batch_no,
                    pt.id                                                       AS product_tmpl_id,
                    pt.name->>'en_US'                                           AS item_name,
                    pt.default_code                                             AS item_code,
                    gi.grn_no                                                   AS grn_no,
                    gi.grn_date                                                 AS grn_date,
                    ({use_date_col})::date                                      AS mfg_date,
                    COALESCE(si.qty, 0.0)                                       AS bal_qty,
                    pt.uom_id                                                   AS uom_id,
                    COALESCE(pt.use_time, 0)                                    AS shelf_life_days,
                    {expiration_date_col}                                       AS expiry_date,
                    CASE
                        WHEN {expiration_date_col} IS NOT NULL
                        THEN EXTRACT(DAY FROM ({expiration_date_col} - NOW()))::INTEGER
                        ELSE NULL
                    END                                                         AS days_until_expiry
                FROM stock_lot sl
                JOIN product_product  pp ON sl.product_id      = pp.id
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                LEFT JOIN grn_info   gi ON gi.lot_id = sl.id
                LEFT JOIN stock_info si ON si.lot_id = sl.id
                WHERE {expiration_date_col} IS NOT NULL
            );
        """)

