# -*- coding: utf-8 -*-
from odoo import api, models

MONTH_NAMES = [
    'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
    'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'
]

REJECTION_STAGES = (
    'knockout', 'fettling', 'shotblast', 'grinder',
    'visual_inspection', 'painting', 'galvanize', 'machining',
    'ced_coating', 'oil_deeping', 'first_stage_inspection',
    'second_stage_inspection', 'casting_rejection_entry',
)

PRODUCTION_STAGES = (
    'knockout', 'fettling', 'shotblast', 'grinder',
    'visual_inspection', 'painting', 'galvanize', 'machining',
    'ced_coating', 'oil_deeping', 'finish_goods',
    'first_stage_inspection', 'second_stage_inspection',
)


class CastingCustomerwiseMomReport(models.AbstractModel):
    _name = 'casting.customerwise.mom.report'
    _description = 'Customerwise Comparison MOM Report'

    @api.model
    def get_mom_data(self, year):
        """
        Returns MOM data grouped by month and customer for a given year.
        Result:
            {
              months: ['Jan/2026', 'Feb/2026', ...],
              rows: [
                {
                  month: 'Jan/2026',
                  month_date: '2026-01-01',
                  customer_name: 'Customer A',
                  pro_qty: 100.0,
                  pro_wt: 250.0,
                  rej_qty: 5.0,
                  rej_wt: 12.5,
                  cust_rej_qty: 2.0,
                  cust_rej_wt: 5.0,
                  rej_percent: 7.0,
                },
                ...
              ]
            }
        """
        cr = self.env.cr

        # ── 1. Dispatch (Production to customer) ──────────────────────────────
        cr.execute("""
            SELECT
                rp.id                                                           AS partner_id,
                rp.name                                                         AS customer_name,
                DATE_TRUNC('month', sp.date_done)                               AS month_date,
                SUM(COALESCE(sm.quantity, 0.0))                                 AS pro_qty,
                SUM(COALESCE(sm.quantity, 0.0)
                    * COALESCE(pt.spec_after_fettling_weight, 0.0))             AS pro_wt
            FROM stock_move sm
            JOIN product_product pp ON sm.product_id = pp.id
            JOIN product_template pt ON pp.product_tmpl_id = pt.id
            JOIN stock_location sl_src ON sm.location_id = sl_src.id
            JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
            JOIN stock_picking sp ON sm.picking_id = sp.id
            JOIN res_partner rp ON sp.partner_id = rp.id
            WHERE sm.state = 'done'
              AND sl_src.usage = 'internal'
              AND sl_dest.usage = 'customer'
              AND pt.casting_ok = true
              AND sp.date_done IS NOT NULL
              AND EXTRACT(YEAR FROM sp.date_done)::INT = %(year)s
            GROUP BY rp.id, rp.name, DATE_TRUNC('month', sp.date_done)
            ORDER BY DATE_TRUNC('month', sp.date_done), rp.name
        """, {'year': year})
        dispatch_rows = cr.dictfetchall()

        # ── 2. Inhouse rejection (linked to customer via castings they ordered) ─
        # Join production rejection entries to customers via their sale orders
        cr.execute("""
            SELECT
                so.partner_id                                                   AS partner_id,
                DATE_TRUNC('month', pe.date)                                    AS month_date,
                SUM(COALESCE(pe.qty, 0.0))                                      AS rej_qty,
                SUM(COALESCE(pe.qty, 0.0)
                    * COALESCE(pt.spec_after_fettling_weight, 0.0))             AS rej_wt
            FROM casting_production_entry pe
            JOIN product_template pt ON pt.id = pe.casting_id
            JOIN (
                SELECT DISTINCT sol.order_id, pp.product_tmpl_id
                FROM sale_order_line sol
                JOIN product_product pp ON sol.product_id = pp.id
            ) sol_map ON sol_map.product_tmpl_id = pe.casting_id
            JOIN sale_order so ON so.id = sol_map.order_id
            WHERE pe.stage IN %(rej_stages)s
              AND pt.casting_ok = true
              AND pe.casting_id IS NOT NULL
              AND EXTRACT(YEAR FROM pe.date)::INT = %(year)s
            GROUP BY so.partner_id, DATE_TRUNC('month', pe.date)
        """, {'year': year, 'rej_stages': REJECTION_STAGES})
        rej_rows = cr.dictfetchall()

        # ── 3. Customer Rejection (returns from customer) ─────────────────────
        cr.execute("""
            SELECT
                rp.id                                                           AS partner_id,
                DATE_TRUNC('month', sm.date)                                    AS month_date,
                SUM(COALESCE(sm.quantity, 0.0))                                 AS cust_rej_qty,
                SUM(COALESCE(sm.quantity, 0.0)
                    * COALESCE(pt.spec_after_fettling_weight, 0.0))             AS cust_rej_wt
            FROM stock_move sm
            JOIN product_product pp ON sm.product_id = pp.id
            JOIN product_template pt ON pp.product_tmpl_id = pt.id
            JOIN stock_location sl_src ON sm.location_id = sl_src.id
            JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
            JOIN stock_picking sp ON sm.picking_id = sp.id
            JOIN res_partner rp ON sp.partner_id = rp.id
            WHERE sm.state = 'done'
              AND sl_src.usage = 'customer'
              AND sl_dest.usage = 'internal'
              AND pt.casting_ok = true
              AND EXTRACT(YEAR FROM sm.date)::INT = %(year)s
            GROUP BY rp.id, DATE_TRUNC('month', sm.date)
        """, {'year': year})
        cust_rej_rows = cr.dictfetchall()

        # ── Build lookup maps ─────────────────────────────────────────────────
        rej_map = {}
        for r in rej_rows:
            key = (int(r['partner_id']), r['month_date'])
            rej_map[key] = {
                'rej_qty': float(r['rej_qty'] or 0),
                'rej_wt': float(r['rej_wt'] or 0),
            }

        cust_rej_map = {}
        for r in cust_rej_rows:
            key = (int(r['partner_id']), r['month_date'])
            cust_rej_map[key] = {
                'cust_rej_qty': float(r['cust_rej_qty'] or 0),
                'cust_rej_wt': float(r['cust_rej_wt'] or 0),
            }

        # ── Build final rows ──────────────────────────────────────────────────
        month_set = set()
        rows = []

        for idx, d in enumerate(dispatch_rows):
            partner_id = int(d['partner_id'])
            month_dt = d['month_date']
            m = month_dt.month
            y = month_dt.year
            month_label = f"{MONTH_NAMES[m - 1]}/{y}"
            month_set.add(month_label)

            key = (partner_id, month_dt)
            rej = rej_map.get(key, {'rej_qty': 0.0, 'rej_wt': 0.0})
            crej = cust_rej_map.get(key, {'cust_rej_qty': 0.0, 'cust_rej_wt': 0.0})

            pro_qty = float(d['pro_qty'] or 0)
            rej_qty = rej['rej_qty']
            cust_rej_qty = crej['cust_rej_qty']
            total_rej = rej_qty + cust_rej_qty
            rej_percent = round((total_rej / pro_qty) * 100, 2) if pro_qty > 0 else 0.0

            rows.append({
                'sr_no': idx + 1,
                'month': month_label,
                'month_date': str(month_dt),
                'customer_name': d['customer_name'] or '',
                'pro_qty': round(pro_qty, 2),
                'pro_wt': round(float(d['pro_wt'] or 0), 3),
                'rej_qty': round(rej_qty, 2),
                'rej_wt': round(rej['rej_wt'], 3),
                'cust_rej_qty': round(cust_rej_qty, 2),
                'cust_rej_wt': round(crej['cust_rej_wt'], 3),
                'rej_percent': rej_percent,
            })

        # Sort months chronologically
        def month_sort_key(label):
            parts = label.split('/')
            m = MONTH_NAMES.index(parts[0]) if parts[0] in MONTH_NAMES else 0
            y = int(parts[1]) if len(parts) > 1 else 0
            return (y, m)

        months = sorted(month_set, key=month_sort_key)

        return {'months': months, 'rows': rows}
