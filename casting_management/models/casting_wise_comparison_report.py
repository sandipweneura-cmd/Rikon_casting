# -*- coding: utf-8 -*-
from odoo import api, models

MONTH_NAMES = [
    'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
    'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'
]

# Rejection stages (inhouse)
REJECTION_STAGES = (
    'knockout', 'fettling', 'shotblast', 'grinder',
    'visual_inspection', 'painting', 'galvanize', 'machining',
    'ced_coating', 'oil_deeping', 'first_stage_inspection',
    'second_stage_inspection', 'casting_rejection_entry',
)

# Production finish stage
PRODUCTION_STAGES = (
    'knockout', 'fettling', 'shotblast', 'grinder',
    'visual_inspection', 'painting', 'galvanize', 'machining',
    'ced_coating', 'oil_deeping', 'finish_goods',
    'first_stage_inspection', 'second_stage_inspection',
)


class CastingWiseComparisonReport(models.AbstractModel):
    _name = 'casting.wise.comparison.report'
    _description = 'Casting Wise Comparison Report'

    @api.model
    def get_comparison_data(self, year):
        """
        Returns pivot data for Casting Wise Comparison Analysis for a given year.
        """
        cr = self.env.cr

        # ── Production data ────────────────────────────────────────────────────
        # Use casting_production_entry records with date field (Process Start Date)
        cr.execute("""
            SELECT
                pe.casting_id                                                   AS casting_id,
                EXTRACT(MONTH FROM pe.date)::INT                                AS month,
                EXTRACT(YEAR FROM pe.date)::INT                                 AS year,
                SUM(COALESCE(pe.qty, 0.0))                                      AS prod_qty,
                SUM(COALESCE(pe.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0))
                                                                                AS prod_wt
            FROM casting_production_entry pe
            JOIN product_template pt ON pt.id = pe.casting_id
            WHERE EXTRACT(YEAR FROM pe.date)::INT = %(year)s
              AND pt.casting_ok = true
              AND pe.casting_id IS NOT NULL
              AND pe.stage IN %(prod_stages)s
            GROUP BY pe.casting_id,
                     EXTRACT(MONTH FROM pe.date),
                     EXTRACT(YEAR FROM pe.date)
        """, {'year': year, 'prod_stages': PRODUCTION_STAGES})
        prod_rows = cr.dictfetchall()

        # ── Inhouse Rejection data ────────────────────────────────────────────
        # Use rejection stages where qty represents rejected quantity
        cr.execute("""
            SELECT
                pe.casting_id                                                   AS casting_id,
                EXTRACT(MONTH FROM pe.date)::INT                                AS month,
                EXTRACT(YEAR FROM pe.date)::INT                                 AS year,
                SUM(COALESCE(pe.qty, 0.0))                                      AS rej_qty,
                SUM(COALESCE(pe.qty, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0))
                                                                                AS rej_wt
            FROM casting_production_entry pe
            JOIN product_template pt ON pt.id = pe.casting_id
            WHERE EXTRACT(YEAR FROM pe.date)::INT = %(year)s
              AND pt.casting_ok = true
              AND pe.casting_id IS NOT NULL
              AND pe.stage IN %(rej_stages)s
            GROUP BY pe.casting_id,
                     EXTRACT(MONTH FROM pe.date),
                     EXTRACT(YEAR FROM pe.date)
        """, {'year': year, 'rej_stages': REJECTION_STAGES})
        rej_rows = cr.dictfetchall()

        # ── Customer Rejection data ────────────────────────────────────────────
        cr.execute("""
            SELECT
                pp.product_tmpl_id                                              AS casting_id,
                EXTRACT(MONTH FROM sm.date)::INT                                AS month,
                EXTRACT(YEAR FROM sm.date)::INT                                 AS year,
                SUM(COALESCE(sm.quantity, 0.0))                                 AS cust_rej_qty,
                SUM(COALESCE(sm.quantity, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0))
                                                                                AS cust_rej_wt
            FROM stock_move sm
            JOIN product_product pp ON sm.product_id = pp.id
            JOIN product_template pt ON pp.product_tmpl_id = pt.id
            JOIN stock_location sl_src ON sm.location_id = sl_src.id
            JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
            WHERE sm.state = 'done'
              AND sl_src.usage = 'customer'
              AND sl_dest.usage = 'internal'
              AND pt.casting_ok = true
              AND EXTRACT(YEAR FROM sm.date)::INT = %(year)s
            GROUP BY pp.product_tmpl_id,
                     EXTRACT(MONTH FROM sm.date),
                     EXTRACT(YEAR FROM sm.date)
        """, {'year': year})
        cust_rej_rows = cr.dictfetchall()

        # ── Dispatch data ─────────────────────────────────────────────────────
        cr.execute("""
            SELECT
                pp.product_tmpl_id                                              AS casting_id,
                EXTRACT(MONTH FROM sp.date_done)::INT                           AS month,
                EXTRACT(YEAR FROM sp.date_done)::INT                            AS year,
                SUM(COALESCE(sm.quantity, 0.0))                                 AS dispatch_qty,
                SUM(COALESCE(sm.quantity, 0.0) * COALESCE(pt.spec_after_fettling_weight, 0.0))
                                                                                AS dispatch_wt,
                SUM(COALESCE(sm.quantity, 0.0) * COALESCE(sol.price_unit, 0.0))
                                                                                AS total_amount
            FROM stock_move sm
            JOIN product_product pp ON sm.product_id = pp.id
            JOIN product_template pt ON pp.product_tmpl_id = pt.id
            JOIN stock_location sl_src ON sm.location_id = sl_src.id
            JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
            JOIN stock_picking sp ON sm.picking_id = sp.id
            LEFT JOIN sale_order_line sol ON sm.sale_line_id = sol.id
            WHERE sm.state = 'done'
              AND sl_src.usage = 'internal'
              AND sl_dest.usage = 'customer'
              AND pt.casting_ok = true
              AND sp.date_done IS NOT NULL
              AND EXTRACT(YEAR FROM sp.date_done)::INT = %(year)s
            GROUP BY pp.product_tmpl_id,
                     EXTRACT(MONTH FROM sp.date_done),
                     EXTRACT(YEAR FROM sp.date_done)
        """, {'year': year})
        dispatch_rows = cr.dictfetchall()

        # ── Gather all casting IDs ─────────────────────────────────────────────
        casting_ids = set()
        for r in prod_rows + rej_rows + cust_rej_rows + dispatch_rows:
            if r['casting_id']:
                casting_ids.add(int(r['casting_id']))

        # Fetch casting names / codes
        casting_info = {}
        if casting_ids:
            cr.execute("""
                SELECT id,
                       COALESCE(name->>'en_US', name::text)    AS name,
                       COALESCE(code, default_code, '')         AS code
                FROM product_template
                WHERE id = ANY(%(ids)s) AND casting_ok = true
                ORDER BY code
            """, {'ids': list(casting_ids)})
            for row in cr.dictfetchall():
                casting_info[row['id']] = {
                    'casting_name': row['name'] or '',
                    'casting_code': row['code'] or '',
                }

        # ── Build month set ────────────────────────────────────────────────────
        month_set = set()
        for r in prod_rows + rej_rows + cust_rej_rows + dispatch_rows:
            if r['month'] and r['year']:
                label = f"{MONTH_NAMES[int(r['month']) - 1]}/{int(r['year'])}"
                month_set.add(label)

        def month_sort_key(label):
            parts = label.split('/')
            m = MONTH_NAMES.index(parts[0]) if parts[0] in MONTH_NAMES else 0
            y = int(parts[1]) if len(parts) > 1 else 0
            return (y, m)

        months = sorted(month_set, key=month_sort_key)

        # ── Build pivot map ────────────────────────────────────────────────────
        pivot = {}

        def _ensure(cid, mlabel):
            pivot.setdefault(cid, {})
            pivot[cid].setdefault(mlabel, {
                'prod_qty': 0.0, 'prod_wt': 0.0,
                'rej_qty': 0.0, 'rej_wt': 0.0,
                'cust_rej_qty': 0.0, 'cust_rej_wt': 0.0,
                'dispatch_qty': 0.0, 'dispatch_wt': 0.0,
                'total_amount': 0.0,
            })

        for r in prod_rows:
            lbl = f"{MONTH_NAMES[int(r['month']) - 1]}/{int(r['year'])}"
            cid = int(r['casting_id'])
            _ensure(cid, lbl)
            pivot[cid][lbl]['prod_qty'] += float(r['prod_qty'] or 0)
            pivot[cid][lbl]['prod_wt'] += float(r['prod_wt'] or 0)

        for r in rej_rows:
            lbl = f"{MONTH_NAMES[int(r['month']) - 1]}/{int(r['year'])}"
            cid = int(r['casting_id'])
            _ensure(cid, lbl)
            pivot[cid][lbl]['rej_qty'] += float(r['rej_qty'] or 0)
            pivot[cid][lbl]['rej_wt'] += float(r['rej_wt'] or 0)

        for r in cust_rej_rows:
            lbl = f"{MONTH_NAMES[int(r['month']) - 1]}/{int(r['year'])}"
            cid = int(r['casting_id'])
            _ensure(cid, lbl)
            pivot[cid][lbl]['cust_rej_qty'] += float(r['cust_rej_qty'] or 0)
            pivot[cid][lbl]['cust_rej_wt'] += float(r['cust_rej_wt'] or 0)

        for r in dispatch_rows:
            lbl = f"{MONTH_NAMES[int(r['month']) - 1]}/{int(r['year'])}"
            cid = int(r['casting_id'])
            _ensure(cid, lbl)
            pivot[cid][lbl]['dispatch_qty'] += float(r['dispatch_qty'] or 0)
            pivot[cid][lbl]['dispatch_wt'] += float(r['dispatch_wt'] or 0)
            pivot[cid][lbl]['total_amount'] += float(r['total_amount'] or 0)

        # ── Build rows sorted by casting_code ──────────────────────────────────
        rows = []
        for idx, cid in enumerate(
            sorted(casting_ids, key=lambda x: casting_info.get(x, {}).get('casting_code', ''))
        ):
            info = casting_info.get(cid, {})
            rows.append({
                'sr_no': idx + 1,
                'casting_id': cid,
                'casting_name': info.get('casting_name', ''),
                'casting_code': info.get('casting_code', ''),
                'months': pivot.get(cid, {}),
            })

        return {'months': months, 'rows': rows}
